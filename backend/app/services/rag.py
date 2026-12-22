"""Retrieval for AI Studio.

Corpus  : shared knowledge-base docs + per-user dataset / run / sensitivity summaries (Postgres full-text index)
Graph   : entity questions ("why is C012 on that route?") are enriched with live Neo4j neighbourhoods (GraphRAG)
Ranking : ts_rank_cd over an OR query, then pinned context for the selected run/sensitivity job.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from ..models import Dataset, KnowledgeChunk, Location, Run, SensitivityJob
from . import graph_store

KB_DIR = Path(__file__).resolve().parents[1] / "knowledge"
STOP = set("a an the and or of to in on for is are was were be been what which who whom how why when where do does did "
           "can could should would will it its this that these those with from by as at about me my our we you your "
           "i show tell give list please vs versus than then there their them".split())


def _tokens(q: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", q.lower()) if t not in STOP and len(t) > 1]


def tsquery(q: str) -> str | None:
    toks = list(dict.fromkeys(_tokens(q)))[:24]
    return " | ".join(f"{t}:*" if len(t) > 3 else t for t in toks) or None


def _replace(db: Session, scope: str, ref: str, user_id: int | None, dataset_id: int | None, run_id: int | None,
             chunks: list[tuple[str, str]]) -> None:
    db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.scope == scope, KnowledgeChunk.ref.like(f"{ref}%")))
    for i, (title, content) in enumerate(chunks):
        db.add(KnowledgeChunk(scope=scope, ref=f"{ref}#{i}", user_id=user_id, dataset_id=dataset_id, run_id=run_id,
                              title=title[:300], content=content))
    db.commit()


# ------------------------------------------------------------------ ingestion
def ingest_kb(db: Session) -> int:
    n = 0
    db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.scope == "kb"))
    for f in sorted(KB_DIR.glob("*.md")):
        doc_title, section, buf = f.stem.replace("_", " ").title(), None, []

        def flush() -> None:
            nonlocal n
            body = "\n".join(buf).strip()
            if section and body:
                db.add(KnowledgeChunk(scope="kb", ref=f"kb:{f.stem}:{n}", title=f"{doc_title}: {section}", content=body))
                n += 1

        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                flush()
                section, buf = line[3:].strip(), []
            elif not line.startswith("# "):
                buf.append(line)
        flush()
    db.commit()
    return n


def ingest_dataset(db: Session, ds: Dataset, rows: list[Location]) -> None:
    by = {t: [r for r in rows if r.type == t] for t in ("supplier", "depot", "customer")}
    dem = sum(r.demand for r in by["customer"])
    tw = [r for r in by["customer"] if r.tw_start is not None]
    summary = (f"Dataset '{ds.name}' (id {ds.id}) has {len(by['supplier'])} suppliers, {len(by['depot'])} depots/warehouses "
               f"and {len(by['customer'])} customers. Total customer demand is {dem} units "
               f"(average {dem / max(1, len(by['customer'])):.1f}, max {max((r.demand for r in by['customer']), default=0)}). "
               f"{len(tw)} customers have delivery time windows.")
    names = "Depots: " + "; ".join(f"{r.ext_id} {r.name}" for r in by["depot"]) + ". Suppliers: " + \
            "; ".join(f"{r.ext_id} {r.name}" for r in by["supplier"]) + "."
    chunks = [("Dataset overview", summary), ("Network nodes", names)]
    top = sorted(by["customer"], key=lambda r: -r.demand)[:10]
    chunks.append(("Largest customers by demand", "; ".join(f"{r.ext_id} {r.name} demand {r.demand}" for r in top)))
    _replace(db, "dataset", f"ds:{ds.id}", ds.user_id, ds.id, None, chunks)


def _fmt_t(m: float) -> str:
    return f"{int(m // 60) % 24:02d}:{int(m % 60):02d}"


def ingest_run(db: Session, run: Run, rows: list[Location]) -> None:
    if not run.summary:
        return
    s, b, a, c = run.summary, run.summary["before"], run.summary["after"], run.summary["comparison"]
    p = run.params
    chunks: list[tuple[str, str]] = []
    chunks.append((f"Run {run.id} summary - before vs after optimisation", (
        f"Optimisation run {run.id} '{run.name}' on dataset {run.dataset_id}. BEFORE (legacy {p['baseline_strategy']} plan): "
        f"{b['vehicles_used']} vehicles, {b['distance_km']} km, {b['duration_h']} h, cost {b['cost']}, {b['late_stops']} late stops, "
        f"average utilisation {b['avg_utilization']:.0%}. AFTER (OR-Tools optimised): {a['vehicles_used']} vehicles, "
        f"{a['distance_km']} km, {a['duration_h']} h, cost {a['cost']}, {a['late_stops']} late stops, average utilisation "
        f"{a['avg_utilization']:.0%}. Savings: cost {c['cost_saved']} ({c['cost_saved_pct']}%), distance {c['distance_saved_km']} km "
        f"({c['distance_saved_pct']}%), {c['vehicles_saved']} fewer vehicles, {c['duration_saved_h']} fewer hours. "
        f"Unserved customers after optimisation: {len(a['unserved'])}.")))
    fleet = ", ".join("%dx %s cap %s (fixed %s, %s/km)" % (v["count"], v["name"], v["capacity"], v["fixed_cost"],
                                                          v["cost_per_km"]) for v in p["vehicle_types"])
    chunks.append((f"Run {run.id} parameters", (
        f"Parameters used in run {run.id}: fleet per depot {fleet}; "
        f"speed {p['speed_kmh']} km/h; road circuity {p['circuity']}; departure {_fmt_t(p['depart_min'])}; max route duration "
        f"{p['max_route_duration_min']} min; driver cost {p['cost_per_hour']}/h; time windows {'on' if p['use_time_windows'] else 'off'}; "
        f"default service {p['default_service_min']} min; objective {p['objective']}; allow unserved {p['allow_unserved']}; "
        f"solver {p['metaheuristic']} with {p['first_solution']} for {p['time_limit_s']} s.")))
    for scen, plan in (("Optimised", run.optimized), ("Baseline", run.baseline)):
        for r in plan["routes"]:
            stops = ", ".join(f"{x['id']} ({x['name']}, {_fmt_t(x['arrival_min'])}{', LATE' if x['late'] else ''})" for x in r["stops"])
            chunks.append((f"{scen} route {r['id']} from {r['depot_name']}", (
                f"{scen} route {r['id']} ({r['vehicle_type']}) starts at depot {r['depot_id']} {r['depot_name']} "
                f"{_fmt_t(r['start_min'])} and ends {_fmt_t(r['end_min'])}. {r['n_stops']} stops in order: {stops}. "
                f"Distance {r['distance_km']} km, duration {r['duration_min']} min (driving {r['travel_min']}, service "
                f"{r['service_min']}, waiting {r['wait_min']}), load {r['load']}/{r['capacity']} ({r['utilization']:.0%}), "
                f"cost {r['cost']}, late stops {r['late_stops']}.")))
    # per-depot graph facts
    for scen, plan in (("before", run.baseline), ("after", run.optimized)):
        agg: dict[str, dict[str, float]] = {}
        for r in plan["routes"]:
            d = agg.setdefault(r["depot_name"], {"routes": 0, "customers": 0, "demand": 0, "km": 0.0})
            d["routes"] += 1; d["customers"] += r["n_stops"]; d["demand"] += r["load"]; d["km"] += r["distance_km"]
        chunks.append((f"Supply chain network - depot workload ({scen})", (
            f"Supply chain graph, {scen} optimisation, run {run.id}: " + "; ".join(
                f"{k} serves {int(v['customers'])} customers with {int(v['routes'])} routes, {int(v['demand'])} units, "
                f"{v['km']:.1f} km" for k, v in agg.items()) + ".")))
    if a["unserved"]:
        chunks.append((f"Run {run.id} unserved customers",
                       "Customers not served after optimisation: " + ", ".join(f"{u['id']} {u['name']}" for u in a["unserved"])))
    _replace(db, "run", f"run:{run.id}", run.user_id, run.dataset_id, run.id, chunks)


def ingest_sensitivity(db: Session, job: SensitivityJob, run: Run) -> None:
    r = job.results or {}
    base = r.get("baseline", {})
    chunks: list[tuple[str, str]] = [(f"Sensitivity analysis for run {run.id} - findings",
                                      " ".join(r.get("insights", [])) or "No insights.")]
    for p in r.get("parameters", []):
        pts = "; ".join(f"{x['pct']:+g}% (value {x['value']}): effective cost {x.get('effective_cost', 'n/a')}, "
                        f"{x.get('vehicles', 'n/a')} vehicles, {x.get('unserved', 'n/a')} unserved, "
                        f"{x.get('distance_km', 'n/a')} km" for x in p["points"])
        chunks.append((f"Sensitivity of run {run.id} to {p['label']}", (
            f"Changing {p['label']} (base {p['base_value']} {p['unit']}) for run {run.id}: baseline effective cost "
            f"{base.get('effective_cost')}. {pts}. Total cost swing {p['swing']} ({p['swing_pct']}%), elasticity {p['elasticity']}.")))
    _replace(db, "sens", f"sens:{job.id}", job.user_id, run.dataset_id, run.id, chunks)


def delete_for_run(db: Session, run_id: int) -> None:
    db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.run_id == run_id))
    db.commit()


def delete_for_dataset(db: Session, ds_id: int) -> None:
    db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.dataset_id == ds_id))
    db.commit()


# ------------------------------------------------------------------ retrieval
def retrieve(db: Session, user_id: int, question: str, dataset_id: int | None, run_id: int | None,
             k: int = 8) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[int] = set()

    def add(row: Any, kind: str) -> None:
        if row.id in seen:
            return
        seen.add(row.id)
        out.append({"id": row.id, "scope": row.scope, "title": row.title, "content": row.content, "kind": kind})

    if run_id:  # pinned: the selected run's headline numbers + latest sensitivity findings
        for ref in (f"run:{run_id}#0", f"run:{run_id}#1"):
            ch = db.scalar(select(KnowledgeChunk).where(KnowledgeChunk.ref == ref, KnowledgeChunk.user_id == user_id))
            if ch:
                add(ch, "pinned")
        sens = db.scalar(select(KnowledgeChunk).where(KnowledgeChunk.scope == "sens", KnowledgeChunk.run_id == run_id,
                                                      KnowledgeChunk.user_id == user_id, KnowledgeChunk.ref.like("%#0"))
                         .order_by(KnowledgeChunk.id.desc()))
        if sens:
            add(sens, "pinned")

    if run_id and any(w in question.lower() for w in ("depot", "workload", "warehouse", "network", "hub", " dc")):
        for ch in db.scalars(select(KnowledgeChunk).where(KnowledgeChunk.run_id == run_id, KnowledgeChunk.user_id == user_id,
                                                          KnowledgeChunk.title.like("Supply chain network - depot workload%"))):
            add(ch, "pinned")

    q = tsquery(question)
    if q:
        rows = db.execute(text("""
            SELECT id, scope, title, content, ts_rank_cd(tsv, to_tsquery('english', :q)) AS rank
            FROM knowledge_chunks
            WHERE tsv @@ to_tsquery('english', :q)
              AND (scope = 'kb' OR (user_id = :uid AND (CAST(:ds AS int) IS NULL OR dataset_id = CAST(:ds AS int))
                   AND (CAST(:run AS int) IS NULL OR run_id IS NULL OR run_id = CAST(:run AS int))))
            ORDER BY rank DESC LIMIT :k"""), {"q": q, "uid": user_id, "ds": dataset_id, "run": run_id, "k": k * 2}).all()
        for r in rows:
            add(r, "match")
    if not any(o["kind"] == "match" for o in out):
        for ch in db.scalars(select(KnowledgeChunk).where(KnowledgeChunk.ref.like("kb:app_guide%")).limit(2)):
            add(ch, "match")

    # GraphRAG: customer mentioned by id/name -> Neo4j neighbourhood in both scenarios
    if run_id and dataset_id:
        low = question.lower()
        locs = db.scalars(select(Location).where(Location.dataset_id == dataset_id, Location.type == "customer")).all()
        toks = set(re.findall(r"[a-z0-9]+", low))
        hits = [l for l in locs if l.ext_id.lower() in toks or (len(l.name) > 4 and l.name.lower() in low)][:3]
        for l in hits:
            try:
                ctx = graph_store.entity_context(run_id, dataset_id, l.ext_id)
            except Exception:  # noqa: BLE001
                ctx = None
            if ctx:
                out.insert(0, {"id": -l.id, "scope": "graph", "title": f"Neo4j graph: customer {l.ext_id}",
                               "content": ctx, "kind": "graph"})
    return out[: k + 3]
