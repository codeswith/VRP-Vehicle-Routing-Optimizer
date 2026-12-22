from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Dataset, Run, SensitivityJob, User
from ..security import current_user
from ..services import graph_store, rag
from ..services.pipeline import execute_run, execute_sensitivity, submit
from ..services.sensitivity import PARAM_META, SensitivityConfig
from ..services.vrp import RunParams

router = APIRouter(prefix="/api", tags=["runs"])


class RunCreate(BaseModel):
    dataset_id: int
    name: str = Field("", max_length=200)
    params: RunParams = Field(default_factory=RunParams)


def run_out(r: Run, full: bool = False) -> dict[str, Any]:
    out = {"id": r.id, "dataset_id": r.dataset_id, "name": r.name, "status": r.status, "error": r.error,
           "created_at": r.created_at, "finished_at": r.finished_at, "summary": r.summary, "params": r.params}
    if full:
        out["baseline"], out["optimized"] = r.baseline, r.optimized
    return out


def _own_run(db: Session, user: User, run_id: int) -> Run:
    r = db.get(Run, run_id)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Run not found")
    return r


@router.get("/params/schema")
def params_schema(_: User = Depends(current_user)):
    return {"defaults": RunParams().model_dump(), "sensitivity_parameters": PARAM_META}


@router.post("/runs", status_code=202)
def create_run(body: RunCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    ds = db.get(Dataset, body.dataset_id)
    if not ds or ds.user_id != user.id:
        raise HTTPException(404, "Dataset not found")
    n = len(db.scalars(select(Run.id).where(Run.dataset_id == ds.id)).all()) + 1
    run = Run(user_id=user.id, dataset_id=ds.id, name=body.name.strip() or f"Run {n}", status="queued",
              params=body.params.model_dump())
    db.add(run)
    db.commit()
    submit(execute_run, run.id)
    return run_out(run)


@router.get("/runs")
def list_runs(dataset_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    q = select(Run).where(Run.user_id == user.id).order_by(Run.id.desc())
    if dataset_id:
        q = q.where(Run.dataset_id == dataset_id)
    return [run_out(r) for r in db.scalars(q.limit(100))]


@router.get("/runs/{run_id}")
def get_run(run_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return run_out(_own_run(db, user, run_id), full=True)


@router.delete("/runs/{run_id}", status_code=204)
def delete_run(run_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    r = _own_run(db, user, run_id)
    rag.delete_for_run(db, run_id)
    db.delete(r)
    db.commit()
    try:
        graph_store.delete_run(run_id)
    except Exception:  # noqa: BLE001
        pass


# ---- graph (Neo4j) --------------------------------------------------------------------------
@router.get("/runs/{run_id}/graph")
def run_graph(run_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Both scenarios read back from Neo4j; falls back to the stored run JSON if the graph is unreachable."""
    r = _own_run(db, user, run_id)
    if r.status != "done":
        raise HTTPException(409, "Run is not finished")
    out: dict[str, Any] = {"run_id": run_id}
    try:
        out["source"] = "neo4j"
        for sc in ("before", "after"):
            g = graph_store.scenario_graph(run_id, sc)
            if not g["routes"]:
                raise RuntimeError("graph empty")
            out[sc] = {**g, "depots": graph_store.depot_stats(run_id, sc)}
        out["supply_links"] = graph_store.supply_chain(r.dataset_id)["links"]
    except Exception:  # noqa: BLE001
        out = {"run_id": run_id, "source": "postgres-fallback"}
        for sc, plan in (("before", r.baseline), ("after", r.optimized)):
            out[sc] = {"routes": [{"idx": x["index"], "label": x["id"], "vehicle": x["vehicle_type"],
                                   "distance_km": x["distance_km"], "duration_min": x["duration_min"], "load": x["load"],
                                   "capacity": x["capacity"], "cost": x["cost"], "late_stops": x["late_stops"],
                                   "depot_id": x["depot_id"], "depot_name": x["depot_name"],
                                   "stops": [{"id": s["id"], "name": s["name"], "lat": s["lat"], "lon": s["lon"],
                                              "demand": s["demand"], "seq": i, "arrival_min": s["arrival_min"],
                                              "late": s["late"]} for i, s in enumerate(x["stops"], 1)]}
                                  for x in plan["routes"]], "depots": []}
        from .datasets import loc_out
        out["supply_links"] = [{"source": x["from"], "target": x["to"], "km": x["km"]} for x in graph_store.supply_links(
            [loc_out(l) | {"ext_id": l.ext_id} for l in db.get(Dataset, r.dataset_id).locations])]
    return out


@router.get("/graph/status")
def graph_status(_: User = Depends(current_user)):
    if not graph_store.available():
        return {"connected": False}
    try:
        return {"connected": True, "counts": graph_store.counts()}
    except Exception as e:  # noqa: BLE001
        return {"connected": False, "error": str(e)}


# ---- sensitivity ----------------------------------------------------------------------------
@router.post("/runs/{run_id}/sensitivity", status_code=202)
def start_sensitivity(run_id: int, cfg: SensitivityConfig, db: Session = Depends(get_db),
                      user: User = Depends(current_user)):
    r = _own_run(db, user, run_id)
    if r.status != "done":
        raise HTTPException(409, "Run the optimisation first")
    if not cfg.parameters or not cfg.levels_pct:
        raise HTTPException(422, "Choose at least one parameter and one level")
    if len(cfg.parameters) * len(cfg.levels_pct) > 80:
        raise HTTPException(422, "Too many scenarios (max 80)")
    job = SensitivityJob(run_id=run_id, user_id=user.id, config=cfg.model_dump(), status="queued")
    db.add(job)
    db.commit()
    submit(execute_sensitivity, job.id)
    return job_out(job)


def job_out(j: SensitivityJob) -> dict[str, Any]:
    return {"id": j.id, "run_id": j.run_id, "status": j.status, "progress": j.progress, "config": j.config,
            "results": j.results, "error": j.error, "created_at": j.created_at, "finished_at": j.finished_at}


@router.get("/runs/{run_id}/sensitivity")
def list_sensitivity(run_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _own_run(db, user, run_id)
    jobs = db.scalars(select(SensitivityJob).where(SensitivityJob.run_id == run_id).order_by(SensitivityJob.id.desc()))
    return [job_out(j) for j in jobs]


@router.get("/sensitivity/{job_id}")
def get_sensitivity(job_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    j = db.get(SensitivityJob, job_id)
    if not j or j.user_id != user.id:
        raise HTTPException(404, "Job not found")
    return job_out(j)
