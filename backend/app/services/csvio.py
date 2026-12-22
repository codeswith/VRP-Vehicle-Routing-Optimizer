"""Forgiving CSV importer for supply-chain locations with row-level validation."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

ALIASES = {
    "id": {"id", "loc_id", "location_id", "code", "site_id", "node_id"},
    "name": {"name", "location", "site", "label", "title"},
    "type": {"type", "role", "kind", "node_type", "tier"},
    "lat": {"lat", "latitude", "y"},
    "lon": {"lon", "lng", "long", "longitude", "x"},
    "demand": {"demand", "qty", "quantity", "load", "weight", "units", "volume"},
    "tw_start": {"tw_start", "ready", "ready_time", "window_start", "time_window_start", "earliest", "open"},
    "tw_end": {"tw_end", "due", "due_time", "window_end", "time_window_end", "latest", "close"},
    "service_min": {"service_min", "service_time", "service", "service_minutes", "dwell"},
    "parent": {"parent", "source", "supplier", "supplied_by", "assigned_depot", "upstream"},
}
TYPE_MAP = {
    "depot": "depot", "warehouse": "depot", "dc": "depot", "hub": "depot", "plant": "depot",
    "origin": "depot", "distribution_center": "depot", "distribution center": "depot", "cross-dock": "depot",
    "supplier": "supplier", "vendor": "supplier", "factory": "supplier", "manufacturer": "supplier",
    "customer": "customer", "client": "customer", "store": "customer", "retailer": "customer",
    "delivery": "customer", "stop": "customer", "shop": "customer", "dealer": "customer",
}
TEMPLATE = (
    "id,name,type,lat,lon,demand,tw_start,tw_end,service_min,parent\n"
    "S1,Central Plant,supplier,41.60,-87.60,0,,,,\n"
    "D1,North DC,depot,41.95,-87.75,0,06:00,20:00,,S1\n"
    "C1,Store 001,customer,41.88,-87.63,18,08:00,12:00,12,\n"
    "C2,Store 002,customer,41.79,-87.70,25,09:00,15:00,15,\n"
)


@dataclass
class ParsedLocation:
    ext_id: str
    name: str
    type: str
    lat: float
    lon: float
    demand: int = 0
    tw_start: int | None = None
    tw_end: int | None = None
    service_min: float | None = None
    parent: str | None = None


@dataclass
class ParseResult:
    rows: list[ParsedLocation] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _norm(h: str) -> str:
    return re.sub(r"[^a-z0-9_ ]", "", h.strip().lower().lstrip("\ufeff")).replace(" ", "_")


def parse_time(v: str) -> int | None:
    v = (v or "").strip()
    if not v:
        return None
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(?::\d{2})?\s*([ap]m)?", v.lower())
    if m and (m.group(2) is not None or m.group(3)):
        h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if ap == "pm" and h < 12:
            h += 12
        if ap == "am" and h == 12:
            h = 0
        if h > 47 or mi > 59:
            raise ValueError(f"bad time '{v}'")
        return h * 60 + mi
    try:
        n = float(v)
    except ValueError:
        raise ValueError(f"bad time '{v}' (use HH:MM or minutes after midnight)")
    if n < 0:
        raise ValueError(f"bad time '{v}'")
    return int(round(n))


def parse_csv(raw: bytes, max_rows: int = 500) -> ParseResult:
    res = ParseResult()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    try:
        header = next(reader)
    except StopIteration:
        res.errors.append({"row": 1, "message": "File is empty"})
        return res

    col: dict[str, int] = {}
    for i, h in enumerate(header):
        n = _norm(h)
        for key, names in ALIASES.items():
            if n in names and key not in col:
                col[key] = i
    missing = [k for k in ("lat", "lon") if k not in col]
    if missing:
        res.errors.append({"row": 1, "message": f"Missing required column(s): {', '.join(missing)} "
                                                f"(accepted names: lat/latitude, lon/lng/longitude)"})
        return res
    has_type = "type" in col

    def cell(r: list[str], k: str) -> str:
        i = col.get(k)
        return r[i].strip() if i is not None and i < len(r) else ""

    seen: set[str] = set()
    n_data = 0
    for ln, r in enumerate(reader, start=2):
        if not any(c.strip() for c in r):
            continue
        n_data += 1
        if n_data > max_rows:
            res.errors.append({"row": ln, "message": f"Too many rows (limit {max_rows})"})
            break
        errs: list[str] = []
        try:
            lat, lon = float(cell(r, "lat")), float(cell(r, "lon"))
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                errs.append("lat/lon out of range")
        except ValueError:
            errs.append("lat/lon must be numbers")
            lat = lon = 0.0
        ext = cell(r, "id") or f"L{n_data}"
        if ext in seen:
            errs.append(f"duplicate id '{ext}'")
        seen.add(ext)
        if has_type:
            t = TYPE_MAP.get(cell(r, "type").lower())
            if t is None:
                errs.append(f"unknown type '{cell(r, 'type')}' (use supplier / depot / customer)")
                t = "customer"
        else:
            t = "depot" if n_data == 1 else "customer"
        try:
            dem = float(cell(r, "demand") or 0)
            if dem < 0:
                errs.append("demand must be >= 0")
        except ValueError:
            errs.append("demand must be a number")
            dem = 0
        try:
            tws, twe = parse_time(cell(r, "tw_start")), parse_time(cell(r, "tw_end"))
            if tws is not None and twe is not None and twe < tws:
                errs.append("time window end is before start")
        except ValueError as e:
            errs.append(str(e))
            tws = twe = None
        try:
            sv = float(cell(r, "service_min")) if cell(r, "service_min") else None
            if sv is not None and sv < 0:
                errs.append("service time must be >= 0")
        except ValueError:
            errs.append("service time must be a number")
            sv = None
        if errs:
            res.errors.append({"row": ln, "message": "; ".join(errs)})
            continue
        res.rows.append(ParsedLocation(
            ext_id=ext, name=cell(r, "name") or ext, type=t, lat=lat, lon=lon,
            demand=int(round(dem)), tw_start=tws, tw_end=twe, service_min=sv,
            parent=cell(r, "parent") or None,
        ))

    if not res.errors:
        if not any(x.type == "depot" for x in res.rows):
            res.errors.append({"row": 0, "message": "At least one depot/warehouse row is required"})
        if not any(x.type == "customer" for x in res.rows):
            res.errors.append({"row": 0, "message": "At least one customer row is required"})
    if not has_type:
        res.warnings.append("No 'type' column: the first row was treated as the depot, all others as customers.")
    return res
