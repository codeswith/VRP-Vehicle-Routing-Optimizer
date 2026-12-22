"""Neo4j supply-chain graph.

Model
  (:Dataset)-[:HAS]->(:Location:Supplier|Depot|Customer)
  (:Supplier)-[:SUPPLIES {km}]->(:Depot)
  (:Route {run_id, scenario})-[:STARTS_AT]->(:Depot)
  (:Route)-[:STOPS_AT {seq, arrival_min, late}]->(:Customer)
Scenarios are "before" (legacy baseline) and "after" (optimised) per run, so the same graph answers
"who serves this customer today vs. after optimisation?" with plain Cypher.
"""
from __future__ import annotations

import logging
from typing import Any

from neo4j import Driver, GraphDatabase
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from ..config import get_settings
from .geo import haversine_matrix
import numpy as np

log = logging.getLogger("vrp.graph")
_driver: Driver | None = None


def driver() -> Driver:
    global _driver
    if _driver is None:
        s = get_settings()
        _driver = GraphDatabase.driver(s.neo4j_uri, auth=(s.neo4j_user, s.neo4j_password),
                                       connection_timeout=4, max_connection_lifetime=600,
                                       liveness_check_timeout=2)
    return _driver


def available() -> bool:
    try:
        driver().verify_connectivity()
        return True
    except Exception:  # noqa: BLE001
        return False


def init_schema() -> None:
    with driver().session() as s:
        s.run("CREATE CONSTRAINT loc_key IF NOT EXISTS FOR (l:Location) REQUIRE l.key IS UNIQUE")
        s.run("CREATE CONSTRAINT route_key IF NOT EXISTS FOR (r:Route) REQUIRE r.key IS UNIQUE")
        s.run("CREATE CONSTRAINT ds_id IF NOT EXISTS FOR (d:Dataset) REQUIRE d.id IS UNIQUE")
        s.run("CREATE INDEX route_run IF NOT EXISTS FOR (r:Route) ON (r.run_id, r.scenario)")


def supply_links(locs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Supplier -> depot links: explicit `parent` where given, else the nearest depot."""
    depots = [l for l in locs if l["type"] == "depot"]
    out: list[dict[str, Any]] = []
    if not depots:
        return out
    dlat = np.array([d["lat"] for d in depots]); dlon = np.array([d["lon"] for d in depots])
    by_id = {d["ext_id"]: d for d in depots}
    for l in locs:
        if l["type"] == "supplier":
            tgt = by_id.get(l.get("parent") or "")
            targets = [tgt] if tgt else None
            # a depot may also name a supplier as parent
            fed = [d for d in depots if d.get("parent") == l["ext_id"]]
            if fed:
                targets = fed
            if targets is None:
                m = haversine_matrix(np.append(dlat, l["lat"]), np.append(dlon, l["lon"]))[-1, :-1]
                targets = [depots[int(m.argmin())]]
            for d in targets:
                km = float(haversine_matrix(np.array([l["lat"], d["lat"]]), np.array([l["lon"], d["lon"]]))[0, 1])
                out.append({"from": l["ext_id"], "to": d["ext_id"], "km": round(km * 1.3, 1)})
    # depots with a supplier parent that wasn't already linked
    seen = {(x["from"], x["to"]) for x in out}
    sup = {l["ext_id"]: l for l in locs if l["type"] == "supplier"}
    for d in depots:
        p = d.get("parent")
        if p in sup and (p, d["ext_id"]) not in seen:
            s = sup[p]
            km = float(haversine_matrix(np.array([s["lat"], d["lat"]]), np.array([s["lon"], d["lon"]]))[0, 1])
            out.append({"from": p, "to": d["ext_id"], "km": round(km * 1.3, 1)})
    return out


def sync_dataset(ds_id: int, name: str, locs: list[dict[str, Any]]) -> None:
    rows = [{**l, "key": f"d{ds_id}:{l['ext_id']}"} for l in locs]
    links = [{"a": f"d{ds_id}:{x['from']}", "b": f"d{ds_id}:{x['to']}", "km": x["km"]} for x in supply_links(locs)]
    with driver().session() as s:
        s.run("MERGE (d:Dataset {id:$id}) SET d.name=$name", id=ds_id, name=name)
        for label, t in (("Supplier", "supplier"), ("Depot", "depot"), ("Customer", "customer")):
            s.run(
                f"""UNWIND $rows AS r
                    MATCH (d:Dataset {{id:$id}})
                    MERGE (l:Location {{key:r.key}})
                    SET l:{label}, l.ext_id=r.ext_id, l.name=r.name, l.type=r.type, l.lat=r.lat, l.lon=r.lon,
                        l.demand=r.demand, l.dataset_id=$id, l.tw_start=r.tw_start, l.tw_end=r.tw_end
                    MERGE (d)-[:HAS]->(l)""",
                rows=[r for r in rows if r["type"] == t], id=ds_id)
        s.run("""UNWIND $links AS k MATCH (a:Supplier {key:k.a}), (b:Depot {key:k.b})
                 MERGE (a)-[r:SUPPLIES]->(b) SET r.km=k.km""", links=links)


def delete_dataset(ds_id: int) -> None:
    with driver().session() as s:
        s.run("MATCH (r:Route {dataset_id:$id}) DETACH DELETE r", id=ds_id)
        s.run("MATCH (l:Location {dataset_id:$id}) DETACH DELETE l", id=ds_id)
        s.run("MATCH (d:Dataset {id:$id}) DETACH DELETE d", id=ds_id)


def delete_run(run_id: int) -> None:
    with driver().session() as s:
        s.run("MATCH (r:Route {run_id:$id}) DETACH DELETE r", id=run_id)


def sync_run(ds_id: int, run_id: int, plans: dict[str, dict[str, Any]]) -> None:
    """plans: {"before": plan, "after": plan} as produced by vrp.finalize_plan."""
    delete_run(run_id)
    rows = []
    for scenario, plan in plans.items():
        for r in plan["routes"]:
            rows.append({
                "key": f"r{run_id}:{scenario}:{r['index']}", "scenario": scenario, "idx": r["index"],
                "label": r["id"], "depot": f"d{ds_id}:{r['depot_id']}", "vehicle": r["vehicle_type"],
                "distance_km": r["distance_km"], "duration_min": r["duration_min"], "load": r["load"],
                "capacity": r["capacity"], "cost": r["cost"], "late": r["late_stops"],
                "stops": [{"key": f"d{ds_id}:{s['id']}", "seq": i, "arr": s["arrival_min"], "late": s["late"]}
                          for i, s in enumerate(r["stops"], start=1)],
            })
    with driver().session() as s:
        s.run("""UNWIND $rows AS r
                 MATCH (dep:Depot {key:r.depot})
                 CREATE (x:Route {key:r.key, run_id:$run, dataset_id:$ds, scenario:r.scenario, idx:r.idx,
                                  label:r.label, vehicle:r.vehicle, distance_km:r.distance_km,
                                  duration_min:r.duration_min, load:r.load, capacity:r.capacity,
                                  cost:r.cost, late_stops:r.late})
                 CREATE (x)-[:STARTS_AT]->(dep)""", rows=rows, run=run_id, ds=ds_id)
        s.run("""UNWIND $rows AS r
                 MATCH (x:Route {key:r.key})
                 UNWIND r.stops AS st
                 MATCH (c:Customer {key:st.key})
                 CREATE (x)-[:STOPS_AT {seq:st.seq, arrival_min:st.arr, late:st.late}]->(c)""", rows=rows)


def supply_chain(ds_id: int) -> dict[str, Any]:
    with driver().session() as s:
        links = s.run("""MATCH (a:Supplier {dataset_id:$id})-[r:SUPPLIES]->(b:Depot)
                         RETURN a.ext_id AS source, b.ext_id AS target, r.km AS km""", id=ds_id).data()
    return {"links": links}


def scenario_graph(run_id: int, scenario: str) -> dict[str, Any]:
    """Routes with ordered stops, read back from Neo4j."""
    with driver().session() as s:
        recs = s.run(
            """MATCH (r:Route {run_id:$run, scenario:$sc})-[:STARTS_AT]->(d:Depot)
               OPTIONAL MATCH (r)-[st:STOPS_AT]->(c:Customer)
               WITH r, d, st, c ORDER BY st.seq
               RETURN r.idx AS idx, r.label AS label, r.vehicle AS vehicle, r.distance_km AS distance_km,
                      r.duration_min AS duration_min, r.load AS load, r.capacity AS capacity, r.cost AS cost,
                      r.late_stops AS late_stops, d.ext_id AS depot_id, d.name AS depot_name,
                      collect({id:c.ext_id, name:c.name, lat:c.lat, lon:c.lon, demand:c.demand,
                               seq:st.seq, arrival_min:st.arrival_min, late:st.late}) AS stops
               ORDER BY idx""", run=run_id, sc=scenario).data()
    return {"routes": recs}


def depot_stats(run_id: int, scenario: str) -> list[dict[str, Any]]:
    with driver().session() as s:
        return s.run(
            """MATCH (r:Route {run_id:$run, scenario:$sc})-[:STARTS_AT]->(d:Depot)
               MATCH (r)-[:STOPS_AT]->(c:Customer)
               RETURN d.ext_id AS depot_id, d.name AS depot, count(DISTINCT r) AS routes, count(c) AS customers,
                      sum(c.demand) AS demand, round(sum(DISTINCT r.distance_km), 1) AS distance_km
               ORDER BY depot""", run=run_id, sc=scenario).data()


def entity_context(run_id: int, ds_id: int, ext_id: str) -> str | None:
    """Natural-language neighbourhood of one customer in both scenarios (GraphRAG)."""
    parts: list[str] = []
    with driver().session() as s:
        for sc in ("before", "after"):
            rec = s.run(
                """MATCH (c:Customer {key:$key})<-[me:STOPS_AT]-(r:Route {run_id:$run, scenario:$sc})
                         -[:STARTS_AT]->(d:Depot)
                   MATCH (r)-[all:STOPS_AT]->(x:Customer)
                   WITH c, me, r, d, all, x ORDER BY all.seq
                   RETURN c.name AS name, r.label AS route, d.name AS depot, me.seq AS seq, me.arrival_min AS arr,
                          count(x) AS n, collect({id:x.ext_id, seq:all.seq}) AS chain""",
                key=f"d{ds_id}:{ext_id}", run=run_id, sc=sc).single()
            if not rec:
                continue
            chain = {x["seq"]: x["id"] for x in rec["chain"]}
            prev_id, next_id = chain.get(rec["seq"] - 1, "depot"), chain.get(rec["seq"] + 1, "depot")
            arr = rec["arr"]
            parts.append(f"{sc.upper()}: customer {ext_id} ({rec['name']}) is stop {rec['seq']} of {rec['n']} on route "
                         f"{rec['route']} from {rec['depot']}; previous stop {prev_id}, next stop {next_id}; "
                         f"arrival {int(arr // 60):02d}:{int(arr % 60):02d}.")
    return " ".join(parts) or None


def counts() -> dict[str, int]:
    with driver().session() as s:
        r = s.run("""MATCH (n) WITH labels(n)[0] AS l, count(*) AS c RETURN collect({l:l, c:c}) AS x""").single()
    return {i["l"]: i["c"] for i in (r["x"] if r else [])}
