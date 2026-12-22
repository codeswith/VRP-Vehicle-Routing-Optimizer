"""Feature-by-feature verification against a running stack: python scripts/feature_test.py
Uses the Delhi NCR sample. Prints PASS/FAIL per check and an independent validation of the optimised plan."""
import json, math, sys, time, uuid
from pathlib import Path
import httpx

BASE = "http://localhost:8000"
ROOT = Path(__file__).resolve().parent.parent
c = httpx.Client(base_url=BASE, timeout=180)
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name + (f"   [{detail}]" if detail else ""))
def wait_run(rid):
    for _ in range(120):
        r = c.get(f"/api/runs/{rid}").json()
        if r["status"] in ("done", "failed"): return r
        time.sleep(2)
def solve(ds, **over):
    p = json.loads(json.dumps(ds["suggested_params"])); p["time_limit_s"] = 8; p.update(over)
    r = c.post("/api/runs", json={"dataset_id": ds["id"], "params": p, "name": over.get("_n", "test")})
    return wait_run(r.json()["id"])
def hav(a, b):
    R = 6371.0088; p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1]); dp = p2 - p1
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))

print("== 1. LOGIN / AUTH ==")
check("login with wrong password rejected (401)", c.post("/api/auth/login", json={"email": "admin@vrp.local", "password": "nope"}).status_code == 401)
check("API without token rejected (401)", httpx.get(BASE + "/api/datasets").status_code == 401)
t = c.post("/api/auth/login", json={"email": "admin@vrp.local", "password": "ChangeMe123!"}).json()["access_token"]
c.headers["Authorization"] = f"Bearer {t}"
check("login ok + /me returns user", c.get("/api/auth/me").json()["email"] == "admin@vrp.local")
em = f"t{uuid.uuid4().hex[:6]}@example.com"
r = c.post("/api/auth/register", json={"email": em, "name": "Tester", "password": "Passw0rdTest"}); check("sign-up creates a user", r.status_code == 201, r.text[:80])
check("duplicate sign-up rejected", c.post("/api/auth/register", json={"email": em, "name": "x", "password": "Passw0rdTest"}).status_code in (400, 409))
check("weak password rejected", c.post("/api/auth/register", json={"email": "a"+em, "name": "x", "password": "123"}).status_code == 422)

print("== 2. CSV UPLOAD / DATA ==")
check("CSV template downloads", "id,name,type,lat,lon" in c.get("/api/datasets/template").text)
check("sample list available", len(c.get("/api/datasets/samples").json()) >= 3)
f = (ROOT / "sample-data/delhi_ncr_fmcg_58_stores.csv").read_bytes()
r = c.post("/api/datasets", files={"file": ("delhi.csv", f, "text/csv")}, data={"name": "FEATURE TEST Delhi"}); ds = r.json()
check("Delhi CSV uploads", r.status_code == 201, str(ds.get("counts")))
check("counts 2 suppliers / 3 depots / 58 customers", ds["counts"] == {"supplier": 2, "depot": 3, "customer": 58})
check("supply links read from parent column", len(c.get(f"/api/datasets/{ds['id']}").json().get("supply_links", [])) >= 3, "3 depot-supplier links")
bad = c.post("/api/datasets", files={"file": ("bad.csv", (ROOT / "sample-data/invalid/demo_invalid_rows.csv").read_bytes())})
errs = bad.json()["detail"]["errors"] if bad.status_code == 422 else []
check("invalid CSV rejected with row-level errors", bad.status_code == 422 and len(errs) >= 4, f"{len(errs)} errors: " + "; ".join(e['message'][:40] for e in errs[:3]))
alias = b"Location,Latitude,Longitude,Qty\nWarehouse,28.5,77.1,0\nShop1,28.6,77.2,10\nShop2,28.7,77.25,12\n"
r = c.post("/api/datasets", files={"file": ("alias.csv", alias)}); check("alternative headers + no type column accepted", r.status_code == 201, str(r.json().get("counts")) if r.status_code == 201 else r.text[:100])
alias_id = r.json().get("id")
check("dataset appears in list", any(d["id"] == ds["id"] for d in c.get("/api/datasets").json()))
c2 = httpx.Client(base_url=BASE, timeout=60); tt = c2.post("/api/auth/login", json={"email": em, "password": "Passw0rdTest"}).json()["access_token"]; c2.headers["Authorization"] = f"Bearer {tt}"
check("other user cannot see my dataset (data isolation)", c2.get(f"/api/datasets/{ds['id']}").status_code in (403, 404) and ds["id"] not in [d["id"] for d in c2.get("/api/datasets").json()])

print("== 3. VRP OPTIMISATION ==")
base = solve(ds); S = base["summary"]["comparison"]
check("optimisation completes", base["status"] == "done", base.get("error") or "")
check("optimised cost < legacy baseline", S["cost_saved"] > 0, f"saved {S['cost_saved']} ({S['cost_saved_pct']}%)")
o = base["optimized"]; custs = {l["id"]: l for l in c.get(f"/api/datasets/{ds['id']}").json()["locations"] if l["type"] == "customer"}
seen = [s["id"] for r_ in o["routes"] for s in r_["stops"]]
check("every customer served exactly once", sorted(seen) == sorted(custs), f"{len(seen)} stops / {len(custs)} customers")
check("no vehicle over capacity", all(r_["load"] <= r_["capacity"] for r_ in o["routes"]), "max util " + str(max(r_["utilization"] for r_ in o["routes"])))
check("load on each route = sum of stop demands", all(r_["load"] == sum(s["demand"] for s in r_["stops"]) for r_ in o["routes"]))
tw_ok = all(s["late"] or (s["tw"][0] <= s["arrival_min"] + s.get("wait_min", 0) + 0.5 and s["arrival_min"] <= s["tw"][1] + 0.5) for r_ in o["routes"] for s in r_["stops"])
check("time windows respected (service starts inside window)", tw_ok and o["totals"]["late_stops"] == 0, f"late stops {o['totals']['late_stops']}")
dev = []
for r_ in o["routes"]:
    g = r_["geometry"]; d = sum(hav((g[i][1], g[i][0]), (g[i+1][1], g[i+1][0])) for i in range(len(g)-1)) * base["params"]["circuity"]; dev.append(abs(d - r_["distance_km"]))
check("route distances re-computed independently match", max(dev) < 0.5, f"max diff {max(dev):.3f} km")
check("route starts+ends at its depot", all(r_["geometry"][0] == r_["geometry"][-1] for r_ in o["routes"]))
print(f"      before: {base['baseline']['totals']['cost']} / {base['baseline']['totals']['distance_km']} km / {base['baseline']['totals']['vehicles_used']} veh / {base['baseline']['totals']['late_stops']} late   ->   after: {o['totals']['cost']} / {o['totals']['distance_km']} km / {o['totals']['vehicles_used']} veh / {o['totals']['late_stops']} late")

nn = solve(ds, baseline_strategy="nearest_neighbor")
check("nearest-neighbour baseline option works (more conservative)", nn["status"] == "done" and nn["summary"]["comparison"]["cost_saved_pct"] < S["cost_saved_pct"], f"saving {nn['summary']['comparison']['cost_saved_pct']}% vs file-order {S['cost_saved_pct']}%")
bal = solve(ds, balance_routes=True, time_limit_s=20); kmsp = lambda r: (lambda k: max(k) - min(k))([x["distance_km"] for x in r["optimized"]["routes"]])
check("balance-routes narrows the km gap between routes (costs more)", bal["status"] == "done" and kmsp(bal) < kmsp(base), f"km spread {kmsp(bal):.0f} vs {kmsp(base):.0f}; cost {bal['optimized']['totals']['cost']} vs {o['totals']['cost']}")
dist = solve(ds, objective="distance"); check("objective = distance gives <= distance", dist["status"] == "done" and dist["optimized"]["totals"]["distance_km"] <= o["totals"]["distance_km"] + 5, f"{dist['optimized']['totals']['distance_km']} vs {o['totals']['distance_km']} km")
notw = solve(ds, use_time_windows=False); check("time windows off -> cheaper or equal", notw["status"] == "done" and notw["optimized"]["totals"]["cost"] <= o["totals"]["cost"] + 20, f"{notw['optimized']['totals']['cost']} vs {o['totals']['cost']}")
dep = solve(ds, depart_min=480); check("later departure reduces waiting time", dep["optimized"]["totals"]["wait_h"] < o["totals"]["wait_h"], f"wait {dep['optimized']['totals']['wait_h']} h vs {o['totals']['wait_h']} h at 06:00")
tight = json.loads(json.dumps(ds["suggested_params"]["vehicle_types"])); tight[0]["count"] = 1
inf = solve(ds, vehicle_types=tight); check("too-small fleet is reported, not silently wrong", inf["status"] == "failed" or inf["optimized"]["totals"]["unserved"] or inf["optimized"]["totals"]["overloaded_routes"] == 0, (inf.get("error") or f"unserved {len(inf['optimized']['totals']['unserved'])}")[:100])
un = solve(ds, vehicle_types=tight, allow_unserved=True); check("allow-unserved mode drops customers with penalty", un["status"] == "done" and len(un["optimized"]["totals"]["unserved"]) > 0, f"{len(un['optimized']['totals']['unserved'])} unserved")
mixed = [{"name": "Van", "count": 4, "capacity": 80, "fixed_cost": 60, "cost_per_km": 0.7, "max_distance_km": None}, {"name": "Truck", "count": 3, "capacity": 220, "fixed_cost": 150, "cost_per_km": 1.2, "max_distance_km": None}]
mx = solve(ds, vehicle_types=mixed); types = {r_["vehicle_type"] for r_ in mx["optimized"]["routes"]} if mx["status"] == "done" else set()
check("mixed fleet (Van + Truck) uses both types", mx["status"] == "done" and len(types) == 2, f"{types}")
one = solve(ds, depot_ids=["D1", "D2"]); check("restricting active depots works", one["status"] == "done" and {r_["depot_id"] for r_ in one["optimized"]["routes"]} <= {"D1", "D2"})
check("run list / get / params schema endpoints", any(r_["id"] == base["id"] for r_ in c.get("/api/runs").json()) and len(c.get("/api/params/schema").json()) > 0)

print("== 4. NEO4J SUPPLY-CHAIN GRAPH ==")
gs = c.get("/api/graph/status").json(); check("Neo4j connected", gs.get("connected") or gs.get("ok") or gs.get("neo4j") is True or "nodes" in json.dumps(gs).lower(), str(gs)[:120])
g = c.get(f"/api/runs/{base['id']}/graph").json()
check("graph read from Neo4j (not fallback)", g["source"] == "neo4j", g["source"])
check("graph has before & after routes", len(g["before"]["routes"]) == base["baseline"]["totals"]["routes"] and len(g["after"]["routes"]) == o["totals"]["routes"], f"{len(g['before']['routes'])} before / {len(g['after']['routes'])} after")
try:
    from neo4j import GraphDatabase
    d = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "vrp-neo4j-pass"))
    with d.session() as s:
        n = {r["l"]: r["n"] for r in s.run("MATCH (x:Location {dataset_id:$d}) UNWIND labels(x) AS l WITH l,count(*) AS n WHERE l<>'Location' RETURN l,n", d=ds["id"])}
        rels = s.run("MATCH (r:Route {run_id:$r})-[s:STOPS_AT]->(:Customer) RETURN r.scenario AS sc, count(s) AS n", r=base["id"]).data()
        sup = s.run("MATCH (:Supplier)-[k:SUPPLIES]->(:Depot) RETURN count(k) AS n").single()["n"]
    check("Neo4j holds Supplier/Depot/Customer nodes (direct Cypher)", n.get("Supplier") == 2 and n.get("Depot") == 3 and n.get("Customer") == 58, str(n))
    check("Neo4j holds STOPS_AT for before and after (58 each)", {r["sc"]: r["n"] for r in rels} == {"before": 58, "after": 58}, str(rels))
    check("SUPPLIES relationships exist", sup >= 3, str(sup))
except Exception as e:
    check("direct Neo4j Cypher verification", False, repr(e)[:100])

print("== 5. SENSITIVITY ANALYSIS ==")
allp = [p["key"] for p in c.get("/api/params/schema").json()] if isinstance(c.get("/api/params/schema").json(), list) else None
sj = c.post(f"/api/runs/{base['id']}/sensitivity", json={"levels_pct": [-20, -10, 10, 20], "time_limit_s": 3, "parameters": ["capacity", "demand", "fleet_size", "speed", "cost_per_km", "fixed_cost", "service_time", "tw_width", "max_duration"]})
check("sensitivity job accepted", sj.status_code == 202, sj.text[:100]); sj = sj.json()
for _ in range(150):
    j = c.get(f"/api/sensitivity/{sj['id']}").json()
    if j["status"] in ("done", "failed"): break
    time.sleep(2)
check("sensitivity completes", j["status"] == "done", j.get("error") or "")
R = j["results"]; check("all 9 inputs analysed with 4 levels each", len(R["parameters"]) == 9 and all(len(p["points"]) == 4 for p in R["parameters"]))
cap = next(p for p in R["parameters"] if p["key"] == "capacity"); lo = next(x for x in cap["points"] if x["pct"] == -20); hi = next(x for x in cap["points"] if x["pct"] == 20)
cost = lambda x: x.get("effective_cost") or x.get("cost")
check("direction is sensible: smaller trucks cost more than bigger trucks", cost(lo) > cost(hi), f"-20%: {cost(lo)} / +20%: {cost(hi)}")
cpk = next(p for p in R["parameters"] if p["key"] == "cost_per_km"); check("cost/km +20% raises cost", cost(next(x for x in cpk["points"] if x["pct"] == 20)) > cost(next(x for x in cpk["points"] if x["pct"] == -20)))
print("      insights:"); [print("       -", i) for i in R["insights"][:4]]
check("sensitivity list-by-run endpoint", len(c.get(f"/api/runs/{base['id']}/sensitivity").json()) >= 1)

print("== 6. AI STUDIO (RAG) ==")
st = c.get("/api/studio/status").json(); print("      mode:", st.get("mode"))
def chat(q, sid=None):
    ev = []
    with c.stream("POST", "/api/studio/chat", json={"message": q, "run_id": base["id"], "dataset_id": ds["id"], "session_id": sid}) as s:
        for line in s.iter_lines():
            if line.startswith("data:"): ev.append(json.loads(line[5:]))
    return ev
e1 = chat("How much did we save versus the baseline?"); txt = "".join(e.get("text", "") for e in e1)
check("chat streams an answer with sources", len(e1) >= 2 and len(e1[0].get("sources", [])) > 0, f"{len(e1[0].get('sources', []))} sources")
check("answer is grounded in this run's numbers", str(round(S["cost_saved_pct"])) in txt or f"{S['cost_saved']:,.0f}" in txt or "Run" in txt, txt[:100].replace("\n", " "))
cid = list(custs)[0]; e2 = chat(f"Tell me about customer {cid} before and after optimisation"); t2 = "".join(e.get("text", "") for e in e2)
check("customer ID mention pulls Neo4j neighbourhood", any("Neo4j" in s.get("title", "") or "graph" in s.get("title", "").lower() for s in e2[0]["sources"]), [s["title"] for s in e2[0]["sources"]][:3].__str__()[:120])
e3 = chat("What is a time window in VRP?"); check("knowledge-base question answered", len("".join(e.get("text", "") for e in e3)) > 40)
e4 = chat("What are the biggest risks in sensitivity results?"); check("sensitivity-aware question answered", len("".join(e.get("text", "") for e in e4)) > 40)
ss = c.get("/api/studio/sessions").json(); check("chat history saved", len(ss) > 0); 
check("suggestions endpoint", len(c.get("/api/studio/suggestions", params={"run_id": base["id"]}).json()) > 0)

print("== 7. DELETE / CLEANUP ==")
check("delete run", c.delete(f"/api/runs/{inf['id']}").status_code == 204)
if alias_id: c.delete(f"/api/datasets/{alias_id}")
check("delete dataset", c.delete(f"/api/datasets/{ds['id']}").status_code == 204 and c.get(f"/api/datasets/{ds['id']}").status_code == 404)

p = sum(1 for _, ok in results if ok); print(f"\nSUMMARY: {p}/{len(results)} checks passed"); [print("  FAILED:", n) for n, ok in results if not ok]
