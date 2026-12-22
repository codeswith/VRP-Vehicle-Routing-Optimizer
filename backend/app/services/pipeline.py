"""Background execution of optimisation runs and sensitivity jobs."""
from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import SessionLocal
from ..models import Dataset, Location, Run, SensitivityJob
from . import graph_store, rag
from .sensitivity import SensitivityConfig, run_sensitivity
from .vrp import Infeasible, Loc, RunParams, baseline_plan, build_context, compare, solve

log = logging.getLogger("vrp.pipeline")
_executor = ThreadPoolExecutor(max_workers=max(1, get_settings().solver_workers), thread_name_prefix="job")


def to_locs(rows: list[Location]) -> list[Loc]:
    return [Loc(r.ext_id, r.name, r.type, r.lat, r.lon, r.demand, r.tw_start, r.tw_end, r.service_min, r.parent)
            for r in rows]


def submit(fn, *args) -> None:
    _executor.submit(fn, *args)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def execute_run(run_id: int) -> None:
    db: Session = SessionLocal()
    run = db.get(Run, run_id)
    if run is None:
        db.close()
        return
    try:
        run.status = "running"
        db.commit()
        rows = list(db.scalars(select(Location).where(Location.dataset_id == run.dataset_id).order_by(Location.id)))
        params = RunParams.model_validate(run.params)
        ctx = build_context(to_locs(rows), params)
        before = baseline_plan(ctx)
        after = solve(ctx)
        cmp = compare(before, after)
        run.baseline, run.optimized = before, after
        run.summary = {"comparison": cmp, "before": before["totals"], "after": after["totals"],
                       "solver": after.get("solver"), "graph_synced": False}
        run.status, run.error, run.finished_at = "done", None, _now()
        db.commit()
        try:
            graph_store.sync_run(run.dataset_id, run.id, {"before": before, "after": after})
            run.summary = {**run.summary, "graph_synced": True}
            db.commit()
        except Exception as e:  # noqa: BLE001 - graph is an enrichment; the run result is already saved
            log.warning("Neo4j sync failed for run %s: %s", run.id, e)
        try:
            rag.ingest_run(db, run, rows)
        except Exception as e:  # noqa: BLE001
            log.warning("RAG ingest failed for run %s: %s", run.id, e)
    except Infeasible as e:
        db.rollback()
        run = db.get(Run, run_id)
        run.status, run.error, run.finished_at = "failed", str(e), _now()
        db.commit()
    except Exception as e:  # noqa: BLE001
        log.exception("run %s failed", run_id)
        db.rollback()
        run = db.get(Run, run_id)
        run.status, run.error, run.finished_at = "failed", f"Unexpected error: {e}", _now()
        db.commit()
    finally:
        db.close()


def execute_sensitivity(job_id: int) -> None:
    db: Session = SessionLocal()
    job = db.get(SensitivityJob, job_id)
    if job is None:
        db.close()
        return
    try:
        job.status = "running"
        db.commit()
        run = db.get(Run, job.run_id)
        rows = list(db.scalars(select(Location).where(Location.dataset_id == run.dataset_id).order_by(Location.id)))
        cfg = SensitivityConfig.model_validate(job.config)
        last = {"t": 0.0}

        def progress(x: float) -> None:
            # throttle commits
            if x - last["t"] >= 0.04 or x >= 1:
                last["t"] = x
                j = db.get(SensitivityJob, job_id)
                j.progress = round(x, 3)
                db.commit()

        workers = max(1, min(4, (os.cpu_count() or 2) - 1))
        res = run_sensitivity(to_locs(rows), RunParams.model_validate(run.params), cfg, progress, workers)
        job = db.get(SensitivityJob, job_id)
        job.results, job.status, job.progress, job.finished_at = res, "done", 1.0, _now()
        db.commit()
        try:
            rag.ingest_sensitivity(db, job, run)
        except Exception as e:  # noqa: BLE001
            log.warning("RAG ingest failed for sensitivity %s: %s", job_id, e)
    except Exception as e:  # noqa: BLE001
        log.exception("sensitivity %s failed", job_id)
        db.rollback()
        job = db.get(SensitivityJob, job_id)
        job.status, job.error, job.finished_at = "failed", str(e), _now()
        db.commit()
    finally:
        db.close()


def suggested_params(rows: list[Location]) -> dict[str, Any]:
    depots = [r for r in rows if r.type == "depot"]
    cust = [r for r in rows if r.type == "customer"]
    total = sum(c.demand for c in cust)
    biggest = max((c.demand for c in cust), default=10)
    cap = max(50, int(round(max(biggest * 4, total / max(1, len(depots)) / 5) / 10.0)) * 10)
    count = max(2, int(-(-1.6 * total // (cap * max(1, len(depots))))))
    return RunParams(vehicle_types=[{"name": "Truck", "count": count, "capacity": cap}]).model_dump()
