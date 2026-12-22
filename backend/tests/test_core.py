import csv
import io

from app.services.csvio import parse_csv, parse_time
from app.services.sensitivity import SensitivityConfig, run_sensitivity
from app.services.vrp import Infeasible, Loc, RunParams, VehicleType, baseline_plan, build_context, compare, solve
import pytest


def locs(n=14):
    out = [Loc("D1", "Depot", "depot", 41.90, -87.65)]
    for i in range(n):
        out.append(Loc(f"C{i}", f"Cust {i}", "customer", 41.80 + (i % 5) * 0.04, -87.80 + (i // 5) * 0.06,
                       demand=10 + i % 4, tw_start=480, tw_end=960, service_min=8))
    return out


def params(**kw):
    return RunParams(vehicle_types=[VehicleType(count=4, capacity=50)], time_limit_s=2, **kw)


def test_parse_time():
    assert parse_time("08:30") == 510 and parse_time("5pm") == 1020 and parse_time("12am") == 0
    assert parse_time("") is None and parse_time("90") == 90


def test_csv_ok_and_errors():
    good = b"id,name,type,lat,lon,demand\nD1,DC,depot,1,1,0\nC1,A,customer,1.1,1.1,5\n"
    r = parse_csv(good)
    assert not r.errors and len(r.rows) == 2
    bad = b"id,type,lat,lon,demand\nD1,depot,1,1,0\nC1,customer,999,1,5\nC1,customer,1,1,x\n"
    r = parse_csv(bad)
    assert len(r.errors) == 2
    assert parse_csv(b"id,name\nA,B\n").errors[0]["message"].startswith("Missing required")


def test_solver_beats_baseline_and_respects_constraints():
    ctx = build_context(locs(), params())
    before, after = baseline_plan(ctx), solve(ctx)
    assert after["totals"]["customers_served"] == 14 and not after["totals"]["unserved"]
    assert after["totals"]["late_stops"] == 0 and after["totals"]["overloaded_routes"] == 0
    assert after["totals"]["cost"] <= before["totals"]["cost"]
    assert compare(before, after)["cost_saved"] >= 0
    seen = [s["id"] for r in after["routes"] for s in r["stops"]]
    assert len(seen) == len(set(seen)) == 14


def test_infeasible_messages():
    with pytest.raises(Infeasible):
        solve(build_context(locs(), RunParams(vehicle_types=[VehicleType(count=1, capacity=20)], time_limit_s=1)))
    with pytest.raises(Infeasible):
        build_context([l for l in locs() if l.type != "depot"], params())


def test_unserved_allowed():
    p = RunParams(vehicle_types=[VehicleType(count=1, capacity=40)], time_limit_s=2, allow_unserved=True,
                  unserved_penalty=10)
    after = solve(build_context(locs(), p))
    assert len(after["totals"]["unserved"]) > 0


def test_sensitivity_smoke():
    cfg = SensitivityConfig(parameters=["capacity", "demand"], levels_pct=[-20, 20], time_limit_s=1)
    res = run_sensitivity(locs(), params(), cfg, workers=2)
    assert res["baseline"]["status"] == "ok" and len(res["parameters"]) == 2 and res["insights"]
