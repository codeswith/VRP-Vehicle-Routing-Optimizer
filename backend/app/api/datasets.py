from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import Dataset, Location, Run, User
from ..security import current_user
from ..services import graph_store, rag
from ..services.csvio import TEMPLATE, parse_csv
from ..services.pipeline import suggested_params

router = APIRouter(prefix="/api/datasets", tags=["datasets"])
SAMPLES = Path(__file__).resolve().parents[3] / "sample-data"


def loc_out(l: Location) -> dict:
    return {"id": l.ext_id, "name": l.name, "type": l.type, "lat": l.lat, "lon": l.lon, "demand": l.demand,
            "tw_start": l.tw_start, "tw_end": l.tw_end, "service_min": l.service_min, "parent": l.parent}


def ds_out(db: Session, d: Dataset, detail: bool = False) -> dict:
    rows = list(d.locations) if detail else None
    counts = dict(db.execute(select(Location.type, func.count()).where(Location.dataset_id == d.id)
                             .group_by(Location.type)).all())
    dem = db.scalar(select(func.coalesce(func.sum(Location.demand), 0)).where(Location.dataset_id == d.id,
                                                                                Location.type == "customer"))
    out = {"id": d.id, "name": d.name, "description": d.description, "created_at": d.created_at,
           "counts": {"supplier": counts.get("supplier", 0), "depot": counts.get("depot", 0),
                      "customer": counts.get("customer", 0)}, "total_demand": int(dem or 0),
           "runs": db.scalar(select(func.count()).select_from(Run).where(Run.dataset_id == d.id))}
    if detail:
        out["locations"] = [loc_out(l) for l in rows]
        out["suggested_params"] = suggested_params(rows)
    return out


def _create(db: Session, user: User, name: str, raw: bytes, description: str = "") -> Dataset:
    res = parse_csv(raw, get_settings().max_locations)
    if res.errors:
        raise HTTPException(422, {"message": "The file has problems", "errors": res.errors[:50],
                                  "total_errors": len(res.errors)})
    ds = Dataset(user_id=user.id, name=name.strip()[:200] or "Untitled dataset", description=description)
    db.add(ds)
    db.flush()
    for r in res.rows:
        db.add(Location(dataset_id=ds.id, ext_id=r.ext_id, name=r.name, type=r.type, lat=r.lat, lon=r.lon,
                        demand=r.demand, tw_start=r.tw_start, tw_end=r.tw_end, service_min=r.service_min,
                        parent=r.parent))
    db.commit()
    db.refresh(ds)
    rows = list(ds.locations)
    try:
        graph_store.sync_dataset(ds.id, ds.name, [loc_out(l) | {"ext_id": l.ext_id} for l in rows])
    except Exception as e:  # noqa: BLE001
        ds.description = (ds.description + " [graph sync pending]").strip()
        db.commit()
    rag.ingest_dataset(db, ds, rows)
    ds._warnings = res.warnings  # type: ignore[attr-defined]
    return ds


@router.get("")
def list_datasets(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(Dataset).where(Dataset.user_id == user.id).order_by(Dataset.id.desc())).all()
    return [ds_out(db, d) for d in rows]


@router.get("/template", response_class=PlainTextResponse)
def template():
    return PlainTextResponse(TEMPLATE, headers={"Content-Disposition": 'attachment; filename="locations_template.csv"'})


@router.get("/samples")
def samples(_: User = Depends(current_user)):
    out = []
    for f in sorted(SAMPLES.glob("*.csv")):
        n = max(0, sum(1 for _ in f.open(encoding="utf-8")) - 1)
        out.append({"key": f.stem, "file": f.name, "rows": n})
    return out


@router.post("/sample/{key}", status_code=201)
def load_sample(key: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = SAMPLES / f"{Path(key).name}.csv"
    if not f.exists():
        raise HTTPException(404, "Unknown sample")
    ds = _create(db, user, f.stem.replace("_", " ").title(), f.read_bytes(), "Sample data")
    return ds_out(db, ds, True)


@router.post("", status_code=201)
async def upload(file: UploadFile = File(...), name: str = Form(""), description: str = Form(""),
                 db: Session = Depends(get_db), user: User = Depends(current_user)):
    raw = await file.read()
    if len(raw) > 5_000_000:
        raise HTTPException(413, "File too large (5 MB max)")
    ds = _create(db, user, name or Path(file.filename or "dataset").stem, raw, description)
    out = ds_out(db, ds, True)
    out["warnings"] = getattr(ds, "_warnings", [])
    return out


def _own(db: Session, user: User, ds_id: int) -> Dataset:
    d = db.get(Dataset, ds_id)
    if not d or d.user_id != user.id:
        raise HTTPException(404, "Dataset not found")
    return d


@router.get("/{ds_id}")
def get_dataset(ds_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    d = _own(db, user, ds_id)
    out = ds_out(db, d, True)
    try:
        out["supply_links"] = graph_store.supply_chain(ds_id)["links"]
        out["graph_source"] = "neo4j"
    except Exception:  # noqa: BLE001
        out["supply_links"] = graph_store.supply_links([loc_out(l) | {"ext_id": l.ext_id} for l in d.locations])
        out["supply_links"] = [{"source": x["from"], "target": x["to"], "km": x["km"]} for x in out["supply_links"]]
        out["graph_source"] = "postgres-fallback"
    return out


@router.delete("/{ds_id}", status_code=204)
def delete_dataset(ds_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    d = _own(db, user, ds_id)
    rag.delete_for_dataset(db, ds_id)
    db.delete(d)
    db.commit()
    try:
        graph_store.delete_dataset(ds_id)
    except Exception:  # noqa: BLE001
        pass
