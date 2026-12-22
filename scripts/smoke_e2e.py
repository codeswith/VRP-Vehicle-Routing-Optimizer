"""End-to-end smoke test against a running API: python scripts/smoke_e2e.py [base_url]"""
import json, sys, time
import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
c = httpx.Client(base_url=BASE, timeout=60)

def ok(r, what):
    assert r.status_code < 300, f"{what}: {r.status_code} {r.text[:400]}"
    return r.json() if r.content else None

t = ok(c.post("/api/auth/login", json={"email": "admin@vrp.local", "password": "ChangeMe123!"}), "login")["access_token"]
c.headers["Authorization"] = f"Bearer {t}"
assert c.post("/api/auth/login", json={"email": "admin@vrp.local", "password": "wrong"}).status_code == 401
assert httpx.get(BASE + "/api/datasets").status_code == 401

ds = ok(c.post("/api/datasets/sample/chicago_distribution_40"), "sample")
print("dataset", ds["id"], ds["counts"], "suggested", ds["suggested_params"]["vehicle_types"])
bad = c.post("/api/datasets", files={"file": ("x.csv", b"id,lat,lon\nA,95,1\n")})
assert bad.status_code == 422, bad.text
print("bad csv ->", bad.json()["detail"]["errors"][0])

params = ds["suggested_params"]; params["time_limit_s"] = 10
run = ok(c.post("/api/runs", json={"dataset_id": ds["id"], "params": params}), "run")
for _ in range(60):
    r = ok(c.get(f"/api/runs/{run['id']}"), "poll")
    if r["status"] in ("done", "failed"): break
    time.sleep(2)
print("run", r["status"], r.get("error"))
assert r["status"] == "done", r
print(json.dumps(r["summary"]["comparison"], indent=1))
print("graph_synced", r["summary"]["graph_synced"])

g = ok(c.get(f"/api/runs/{run['id']}/graph"), "graph")
print("graph source", g["source"], "before routes", len(g["before"]["routes"]), "after routes", len(g["after"]["routes"]),
      "links", g["supply_links"], "depots", g["after"]["depots"])
print("neo4j", ok(c.get("/api/graph/status"), "gs"))

sj = ok(c.post(f"/api/runs/{run['id']}/sensitivity", json={"levels_pct": [-20, 20], "time_limit_s": 3,
        "parameters": ["capacity", "demand", "fleet_size", "speed", "tw_width"]}), "sens")
for _ in range(120):
    j = ok(c.get(f"/api/sensitivity/{sj['id']}"), "sp")
    if j["status"] in ("done", "failed"): break
    time.sleep(2)
print("sensitivity", j["status"], j.get("error"), round(j["progress"], 2))
assert j["status"] == "done"
for i in j["results"]["insights"]: print(" -", i)

def chat(q):
    out = []
    with c.stream("POST", "/api/studio/chat", json={"message": q, "run_id": run["id"], "dataset_id": ds["id"]}) as s:
        for line in s.iter_lines():
            if line.startswith("data:"): out.append(json.loads(line[5:]))
    return out
ev = chat("How much did we save versus the baseline, and what about customer C001?")
print("chat sources:", [x["title"] for x in ev[0]["sources"]][:6], "mode", ev[0]["mode"])
print("chat text:", "".join(e.get("text", "") for e in ev)[:500])
print("ALL OK")
