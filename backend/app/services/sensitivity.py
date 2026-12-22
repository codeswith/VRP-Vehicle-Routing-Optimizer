"""One-factor-at-a-time sensitivity analysis around an optimised run.

Every scenario is a full re-solve with one input scaled by +/-x%. Scenarios run concurrently, share a short
solver budget, and always allow unserved customers (penalised) so that a stressed scenario reports *how* it
breaks instead of just failing.
"""
from __future__ import annotations

import copy
import math
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable

from pydantic import BaseModel, Field

from .vrp import Infeasible, Loc, RunParams, build_context, solve

PARAM_META: dict[str, dict[str, str]] = {
    "capacity": {"label": "Vehicle capacity", "unit": "units"},
    "demand": {"label": "Customer demand", "unit": "units"},
    "fleet_size": {"label": "Fleet size per depot", "unit": "vehicles"},
    "speed": {"label": "Average speed", "unit": "km/h"},
    "cost_per_km": {"label": "Cost per km", "unit": "$/km"},
    "fixed_cost": {"label": "Fixed cost per vehicle", "unit": "$"},
    "service_time": {"label": "Service time", "unit": "min"},
    "tw_width": {"label": "Time-window width", "unit": "min"},
    "max_duration": {"label": "Max route duration", "unit": "min"},
}


class SensitivityConfig(BaseModel):
    parameters: list[str] = Field(default_factory=lambda: list(PARAM_META))
    levels_pct: list[float] = Field(default_factory=lambda: [-20, -10, 10, 20])
    time_limit_s: int = Field(5, ge=1, le=60)
    unserved_penalty: float = Field(5000.0, ge=0)


def _apply(key: str, pct: float, locs: list[Loc], p: RunParams) -> tuple[list[Loc], RunParams, float | None, float | None]:
    """Return (locs, params, base_value, new_value) after scaling `key` by pct%."""
    f = 1 + pct / 100
    locs = copy.deepcopy(locs)
    p = p.model_copy(deep=True)
    base = new = None
    if key == "capacity":
        base = p.vehicle_types[0].capacity
        for vt in p.vehicle_types:
            vt.capacity = max(1, int(round(vt.capacity * f)))
        new = p.vehicle_types[0].capacity
    elif key == "demand":
        dem = [l.demand for l in locs if l.type == "customer"]
        base = sum(dem)
        for l in locs:
            if l.type == "customer" and l.demand > 0:
                l.demand = max(1, int(math.ceil(l.demand * f)))
        new = sum(l.demand for l in locs if l.type == "customer")
    elif key == "fleet_size":
        base = p.vehicle_types[0].count
        for vt in p.vehicle_types:
            vt.count = max(1, int(round(vt.count * f)))
        new = p.vehicle_types[0].count
    elif key == "speed":
        base = p.speed_kmh
        p.speed_kmh = round(min(120, max(5, p.speed_kmh * f)), 2)
        new = p.speed_kmh
    elif key == "cost_per_km":
        base = p.vehicle_types[0].cost_per_km
        for vt in p.vehicle_types:
            vt.cost_per_km = round(vt.cost_per_km * f, 4)
        new = p.vehicle_types[0].cost_per_km
    elif key == "fixed_cost":
        base = p.vehicle_types[0].fixed_cost
        for vt in p.vehicle_types:
            vt.fixed_cost = round(vt.fixed_cost * f, 2)
        new = p.vehicle_types[0].fixed_cost
    elif key == "service_time":
        base = p.default_service_min
        p.default_service_min = p.default_service_min * f
        for l in locs:
            if l.service_min is not None:
                l.service_min *= f
        new = round(p.default_service_min, 2)
    elif key == "tw_width":
        widths = [l.tw_end - l.tw_start for l in locs if l.type == "customer" and l.tw_start is not None and l.tw_end is not None]
        base = round(sum(widths) / len(widths), 1) if widths else None
        for l in locs:
            if l.type == "customer" and l.tw_start is not None and l.tw_end is not None:
                mid, half = (l.tw_start + l.tw_end) / 2, (l.tw_end - l.tw_start) / 2 * f
                l.tw_start, l.tw_end = int(round(mid - half)), int(round(mid + half))
        new = round(base * f, 1) if base else None
    elif key == "max_duration":
        base = p.max_route_duration_min
        if base:
            p.max_route_duration_min = max(30, int(round(base * f)))
            new = p.max_route_duration_min
    return locs, p, base, new


def _metrics(plan: dict[str, Any], penalty: float) -> dict[str, Any]:
    t = plan["totals"]
    unserved = len(t["unserved"])
    return {"cost": t["cost"], "effective_cost": round(t["cost"] + unserved * penalty, 2),
            "distance_km": t["distance_km"], "vehicles": t["vehicles_used"], "unserved": unserved,
            "late_stops": t["late_stops"], "duration_h": t["duration_h"], "utilization": t["avg_utilization"]}


def _solve_one(locs: list[Loc], p: RunParams, cfg: SensitivityConfig) -> dict[str, Any]:
    p = p.model_copy(update={"allow_unserved": True, "unserved_penalty": cfg.unserved_penalty})
    try:
        ctx = build_context(locs, p)
        return {"status": "ok", **_metrics(solve(ctx, cfg.time_limit_s), cfg.unserved_penalty)}
    except Infeasible as e:
        return {"status": "infeasible", "error": str(e)}


def run_sensitivity(locs: list[Loc], p: RunParams, cfg: SensitivityConfig,
                    progress: Callable[[float], None] | None = None, workers: int = 3) -> dict[str, Any]:
    keys = [k for k in cfg.parameters if k in PARAM_META]
    levels = sorted({float(x) for x in cfg.levels_pct if x != 0})
    tasks: list[tuple[str | None, float]] = [(None, 0.0)] + [(k, l) for k in keys for l in levels]
    done = 0
    results: dict[tuple[str | None, float], tuple[dict[str, Any], float | None, float | None]] = {}

    def work(t: tuple[str | None, float]):
        k, l = t
        if k is None:
            return t, (_solve_one(locs, p, cfg), None, None)
        l2, p2, base, new = _apply(k, l, locs, p)
        if base is None or new is None:
            return t, ({"status": "skipped"}, base, new)
        return t, (_solve_one(l2, p2, cfg), base, new)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        futs = [ex.submit(work, t) for t in tasks]
        for f in as_completed(futs):
            t, r = f.result()
            results[t] = r
            done += 1
            if progress:
                progress(done / len(tasks))

    base_m = results[(None, 0.0)][0]
    out_params: list[dict[str, Any]] = []
    for k in keys:
        pts, base_val = [], None
        for l in levels:
            m, bv, nv = results[(k, l)]
            base_val = bv if bv is not None else base_val
            if m["status"] == "skipped":
                continue
            pts.append({"pct": l, "value": nv, **m})
        if not pts or base_m.get("status") != "ok":
            continue
        ok = [x for x in pts if x["status"] == "ok"]
        costs = [x["effective_cost"] for x in ok] + [base_m["effective_cost"]]
        swing = max(costs) - min(costs)
        elast = None
        pos = [x for x in ok if x["pct"] > 0]
        neg = [x for x in ok if x["pct"] < 0]
        if pos and neg and base_m["effective_cost"]:
            hi, lo = max(pos, key=lambda x: x["pct"]), min(neg, key=lambda x: x["pct"])
            dpar = (hi["pct"] - lo["pct"]) / 100
            elast = round(((hi["effective_cost"] - lo["effective_cost"]) / base_m["effective_cost"]) / dpar, 3)
        out_params.append({"key": k, **PARAM_META[k], "base_value": base_val, "points": pts,
                           "swing": round(swing, 2), "swing_pct": round(swing / base_m["effective_cost"] * 100, 1)
                           if base_m["effective_cost"] else None, "elasticity": elast})
    out_params.sort(key=lambda x: -x["swing"])
    return {"baseline": base_m, "levels_pct": levels, "parameters": out_params,
            "insights": _insights(base_m, out_params), "solves": len(tasks),
            "note": "effective_cost = routing cost + penalty x unserved customers. One-factor-at-a-time: "
                    "other inputs stay at the run's values."}


def _insights(base: dict[str, Any], params: list[dict[str, Any]]) -> list[str]:
    out: list[str] = []
    if base.get("status") != "ok":
        return ["The baseline scenario could not be solved, so no comparison is available."]
    if params:
        top = params[0]
        ok = [x for x in top["points"] if x["status"] == "ok"]
        lo = min(ok, key=lambda x: x["effective_cost"]); hi = max(ok, key=lambda x: x["effective_cost"])
        out.append(f"Most influential input: {top['label']} - across the tested range total cost moves between "
                   f"{lo['effective_cost']:,.0f} ({lo['pct']:+g}%) and {hi['effective_cost']:,.0f} ({hi['pct']:+g}%) "
                   f"versus {base['effective_cost']:,.0f} today (a {top['swing_pct']}% swing).")
        if len(params) > 1:
            out.append("Ranking by cost swing: " + " > ".join(f"{p['label']} ({p['swing_pct']}%)" for p in params[:5]) + ".")
    for p in params:
        broke = [x for x in p["points"] if x["status"] == "ok" and x["unserved"] > base["unserved"]]
        if broke:
            w = min(broke, key=lambda x: abs(x["pct"]))
            out.append(f"Breaking point - {p['label']} at {w['pct']:+g}% leaves {w['unserved']} customer(s) unserved "
                       f"(value {w['value']}). Keep headroom above this.")
        veh = [x for x in p["points"] if x["status"] == "ok" and x["vehicles"] != base["vehicles"]]
        if veh:
            w = min(veh, key=lambda x: abs(x["pct"]))
            out.append(f"{p['label']} at {w['pct']:+g}% changes vehicles needed from {base['vehicles']} to {w['vehicles']}.")
        if p.get("elasticity") is not None and abs(p["elasticity"]) >= 0.5:
            out.append(f"Elasticity of cost to {p['label']} is {p['elasticity']:+.2f}: a 10% change moves cost about "
                       f"{abs(p['elasticity']) * 10:.1f}%.")
    flat = [p["label"] for p in params if p["swing_pct"] is not None and p["swing_pct"] < 1.5]
    if flat:
        out.append("Low-risk inputs (under 1.5% swing): " + ", ".join(flat) + ".")
    return out
