"""Core VRP engine: parameters, problem context, route evaluation, baseline plan and OR-Tools solver.

Supports capacitated routing (CVRP) with heterogeneous fleets, multiple depots, time windows,
service times, max route distance/duration, optional dropped visits with penalties and route
balancing. One evaluator scores every plan (legacy baseline and optimised) so comparisons are
like-for-like.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
from pydantic import BaseModel, Field, model_validator

from .geo import haversine_matrix


# ----------------------------------------------------------------------------- parameters
class VehicleType(BaseModel):
    name: str = "Truck"
    count: int = Field(5, ge=1, le=200, description="vehicles of this type available per depot")
    capacity: int = Field(120, ge=1)
    fixed_cost: float = Field(150.0, ge=0, description="cost per vehicle used")
    cost_per_km: float = Field(1.2, ge=0)
    max_distance_km: float | None = Field(None, gt=0)


class RunParams(BaseModel):
    vehicle_types: list[VehicleType] = Field(default_factory=lambda: [VehicleType()], min_length=1, max_length=4)
    depot_ids: list[str] | None = None  # None = all depots in the dataset
    speed_kmh: float = Field(40.0, ge=5, le=120)
    circuity: float = Field(1.3, ge=1.0, le=2.5, description="road distance / straight-line distance")
    depart_min: int = Field(360, ge=0, le=1439, description="earliest departure, minutes after midnight")
    max_route_duration_min: int | None = Field(600, ge=30)
    cost_per_hour: float = Field(25.0, ge=0, description="driver / time cost")
    use_time_windows: bool = True
    default_service_min: float = Field(10.0, ge=0)
    max_wait_min: int = Field(180, ge=0, le=720)
    allow_unserved: bool = False
    unserved_penalty: float = Field(2500.0, ge=0)
    objective: Literal["cost", "distance"] = "cost"
    balance_routes: bool = False
    baseline_strategy: Literal["sequential", "nearest_neighbor"] = "sequential"
    first_solution: Literal["path_cheapest_arc", "savings", "parallel_cheapest_insertion",
                            "local_cheapest_insertion", "automatic"] = "path_cheapest_arc"
    metaheuristic: Literal["guided_local_search", "tabu_search", "simulated_annealing", "automatic"] = (
        "guided_local_search")
    time_limit_s: int = Field(15, ge=1, le=300)

    @model_validator(mode="after")
    def _check(self) -> "RunParams":
        return self


# ----------------------------------------------------------------------------- problem context
@dataclass
class Loc:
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


class Infeasible(Exception):
    pass


@dataclass
class Context:
    nodes: list[Loc]          # depots first, then customers
    n_depots: int
    dist_m: list[list[int]]
    time_s: list[list[int]]
    service_s: list[int]
    demand: list[int]
    tw_s: list[int | None]    # seconds after midnight
    tw_e: list[int | None]
    params: RunParams

    @property
    def customers(self) -> range:
        return range(self.n_depots, len(self.nodes))


def build_context(locs: list[Loc], p: RunParams) -> Context:
    depots = [l for l in locs if l.type == "depot" and (p.depot_ids is None or l.ext_id in p.depot_ids)]
    customers = [l for l in locs if l.type == "customer"]
    if not depots:
        raise Infeasible("No depot selected")
    if not customers:
        raise Infeasible("No customers in the dataset")
    nodes = depots + customers
    lat = np.array([n.lat for n in nodes])
    lon = np.array([n.lon for n in nodes])
    km = haversine_matrix(lat, lon) * p.circuity
    dist_m = np.rint(km * 1000).astype(np.int64)
    time_s = np.rint(km / p.speed_kmh * 3600).astype(np.int64)
    n_dep = len(depots)
    service = [0 if i < n_dep else int(round((n.service_min if n.service_min is not None
                                               else p.default_service_min) * 60)) for i, n in enumerate(nodes)]
    use_tw = p.use_time_windows
    tws = [None if (i < n_dep or not use_tw or n.tw_start is None) else n.tw_start * 60 for i, n in enumerate(nodes)]
    twe = [None if (i < n_dep or not use_tw or n.tw_end is None) else n.tw_end * 60 for i, n in enumerate(nodes)]
    return Context(nodes, n_dep, dist_m.tolist(), time_s.tolist(), service,
                   [0 if i < n_dep else n.demand for i, n in enumerate(nodes)], tws, twe, p)


def fleet_vehicles(ctx: Context) -> list[tuple[int, int]]:
    """(depot node index, vehicle type index) for every vehicle in the fleet."""
    out: list[tuple[int, int]] = []
    for d in range(ctx.n_depots):
        for t, vt in enumerate(ctx.params.vehicle_types):
            out.extend((d, t) for _ in range(vt.count))
    return out


# ----------------------------------------------------------------------------- evaluation
def eval_route(ctx: Context, depot: int, seq: list[int], vt_idx: int, start_s: int) -> dict[str, Any]:
    vt = ctx.params.vehicle_types[vt_idx]
    t, prev = start_s, depot
    dist = travel = wait = service = 0
    late = 0
    late_min = 0.0
    load = 0
    stops: list[dict[str, Any]] = []
    for n in seq:
        d, tt = ctx.dist_m[prev][n], ctx.time_s[prev][n]
        dist += d
        travel += tt
        t += tt
        arrival = t
        ws, we = ctx.tw_s[n], ctx.tw_e[n]
        w = 0
        if ws is not None and t < ws:
            w = ws - t
            t = ws
        wait += w
        is_late = we is not None and arrival > we
        if is_late:
            late += 1
            late_min += (arrival - we) / 60
        sv = ctx.service_s[n]
        service += sv
        load += ctx.demand[n]
        loc = ctx.nodes[n]
        stops.append({"id": loc.ext_id, "name": loc.name, "lat": loc.lat, "lon": loc.lon, "demand": ctx.demand[n],
                      "arrival_min": round(arrival / 60, 1), "wait_min": round(w / 60, 1),
                      "departure_min": round((t + sv) / 60, 1), "late": is_late,
                      "tw": [None if ws is None else ws // 60, None if we is None else we // 60]})
        t += sv
        prev = n
    dist += ctx.dist_m[prev][depot]
    back = ctx.time_s[prev][depot]
    travel += back
    t += back
    duration = t - start_s
    km = dist / 1000
    cost = vt.fixed_cost + km * vt.cost_per_km + duration / 3600 * ctx.params.cost_per_hour
    dep = ctx.nodes[depot]
    geometry = [[dep.lon, dep.lat]] + [[s["lon"], s["lat"]] for s in stops] + [[dep.lon, dep.lat]]
    return {
        "depot_id": dep.ext_id, "depot_name": dep.name, "vehicle_type": vt.name, "capacity": vt.capacity,
        "stops": stops, "geometry": geometry, "n_stops": len(stops),
        "distance_km": round(km, 2), "travel_min": round(travel / 60, 1), "service_min": round(service / 60, 1),
        "wait_min": round(wait / 60, 1), "duration_min": round(duration / 60, 1),
        "start_min": round(start_s / 60, 1), "end_min": round((start_s + duration) / 60, 1),
        "load": load, "utilization": round(load / vt.capacity, 3) if vt.capacity else 0,
        "late_stops": late, "late_min": round(late_min, 1), "cost": round(cost, 2),
        "overload": load > vt.capacity,
    }


def finalize_plan(ctx: Context, routes: list[dict[str, Any]], unserved: list[int], label: str) -> dict[str, Any]:
    for i, r in enumerate(routes, start=1):
        r["id"] = f"{label}-{i}"
        r["index"] = i
    used = len(routes)
    totals = {
        "routes": used,
        "vehicles_used": used,
        "distance_km": round(sum(r["distance_km"] for r in routes), 2),
        "travel_h": round(sum(r["travel_min"] for r in routes) / 60, 2),
        "duration_h": round(sum(r["duration_min"] for r in routes) / 60, 2),
        "wait_h": round(sum(r["wait_min"] for r in routes) / 60, 2),
        "cost": round(sum(r["cost"] for r in routes), 2),
        "late_stops": sum(r["late_stops"] for r in routes),
        "late_min": round(sum(r["late_min"] for r in routes), 1),
        "customers_served": sum(r["n_stops"] for r in routes),
        "customers_total": len(ctx.customers),
        "unserved": [{"id": ctx.nodes[n].ext_id, "name": ctx.nodes[n].name} for n in unserved],
        "avg_utilization": round(float(np.mean([r["utilization"] for r in routes])), 3) if routes else 0.0,
        "overloaded_routes": sum(1 for r in routes if r["overload"]),
        "longest_route_h": round(max((r["duration_min"] for r in routes), default=0) / 60, 2),
    }
    return {"label": label, "totals": totals, "routes": routes}


# ----------------------------------------------------------------------------- baseline ("before")
def baseline_plan(ctx: Context) -> dict[str, Any]:
    """Legacy planning proxy: each customer goes to its preferred/nearest depot, then routes are filled
    one after another without sequencing optimisation ("sequential") or by greedy nearest neighbour.
    The legacy plan may use more vehicles than the fleet allows - that is part of what is being compared."""
    p = ctx.params
    vt_idx = 0
    cap = p.vehicle_types[vt_idx].capacity
    by_depot: dict[int, list[int]] = {d: [] for d in range(ctx.n_depots)}
    dep_index = {ctx.nodes[d].ext_id: d for d in range(ctx.n_depots)}
    for c in ctx.customers:
        pref = dep_index.get(ctx.nodes[c].parent or "")
        d = pref if pref is not None else min(range(ctx.n_depots), key=lambda d: ctx.dist_m[d][c])
        by_depot[d].append(c)
    routes: list[dict[str, Any]] = []
    for d, custs in by_depot.items():
        seqs: list[list[int]] = []
        if p.baseline_strategy == "sequential":
            cur: list[int] = []
            load = 0
            for c in custs:  # dispatch (file) order
                if cur and load + ctx.demand[c] > cap:
                    seqs.append(cur)
                    cur, load = [], 0
                cur.append(c)
                load += ctx.demand[c]
            if cur:
                seqs.append(cur)
        else:
            remaining = list(custs)
            while remaining:
                cur, load, pos = [], 0, d
                while True:
                    cand = [c for c in remaining if load + ctx.demand[c] <= cap]
                    if not cand:
                        break
                    nxt = min(cand, key=lambda c: ctx.dist_m[pos][c])
                    cur.append(nxt)
                    remaining.remove(nxt)
                    load += ctx.demand[nxt]
                    pos = nxt
                if not cur:  # single customer larger than capacity
                    cur = [remaining.pop(0)]
                seqs.append(cur)
        for s in seqs:
            routes.append(eval_route(ctx, d, s, vt_idx, p.depart_min * 60))
    return finalize_plan(ctx, routes, [], "before")


# ----------------------------------------------------------------------------- optimiser ("after")
_FIRST = {
    "path_cheapest_arc": routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC,
    "savings": routing_enums_pb2.FirstSolutionStrategy.SAVINGS,
    "parallel_cheapest_insertion": routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION,
    "local_cheapest_insertion": routing_enums_pb2.FirstSolutionStrategy.LOCAL_CHEAPEST_INSERTION,
    "automatic": routing_enums_pb2.FirstSolutionStrategy.AUTOMATIC,
}
_META = {
    "guided_local_search": routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH,
    "tabu_search": routing_enums_pb2.LocalSearchMetaheuristic.TABU_SEARCH,
    "simulated_annealing": routing_enums_pb2.LocalSearchMetaheuristic.SIMULATED_ANNEALING,
    "automatic": routing_enums_pb2.LocalSearchMetaheuristic.AUTOMATIC,
}


def precheck(ctx: Context) -> None:
    p = ctx.params
    fleet = fleet_vehicles(ctx)
    total_cap = sum(p.vehicle_types[t].capacity for _, t in fleet)
    total_dem = sum(ctx.demand)
    max_cap = max(vt.capacity for vt in p.vehicle_types)
    if not p.allow_unserved:
        too_big = [ctx.nodes[c].ext_id for c in ctx.customers if ctx.demand[c] > max_cap]
        if too_big:
            raise Infeasible(f"Customer(s) {', '.join(too_big[:5])} have demand above the largest vehicle capacity "
                             f"({max_cap}). Increase capacity or allow unserved customers.")
        if total_dem > total_cap:
            raise Infeasible(f"Total demand {total_dem} exceeds total fleet capacity {total_cap}. "
                             f"Add vehicles/capacity or allow unserved customers.")


def solve(ctx: Context, time_limit_s: int | None = None) -> dict[str, Any]:
    p = ctx.params
    precheck(ctx)
    fleet = fleet_vehicles(ctx)
    n_nodes, n_veh = len(ctx.nodes), len(fleet)
    manager = pywrapcp.RoutingIndexManager(n_nodes, n_veh, [d for d, _ in fleet], [d for d, _ in fleet])
    routing = pywrapcp.RoutingModel(manager)

    # --- arc costs (per vehicle type)
    cost_cb: dict[int, int] = {}
    for t, vt in enumerate(p.vehicle_types):
        if p.objective == "cost":
            mat = [[int(round(ctx.dist_m[i][j] / 1000 * vt.cost_per_km * 100 +
                              ctx.time_s[i][j] / 3600 * p.cost_per_hour * 100)) for j in range(n_nodes)]
                   for i in range(n_nodes)]
        else:
            mat = ctx.dist_m
        cost_cb[t] = routing.RegisterTransitCallback(
            lambda a, b, m=mat: m[manager.IndexToNode(a)][manager.IndexToNode(b)])
    for v, (_, t) in enumerate(fleet):
        routing.SetArcCostEvaluatorOfVehicle(cost_cb[t], v)
        routing.SetFixedCostOfVehicle(int(round(p.vehicle_types[t].fixed_cost * 100)) if p.objective == "cost" else 0, v)

    # --- capacity
    demand_cb = routing.RegisterUnaryTransitCallback(lambda a: ctx.demand[manager.IndexToNode(a)])
    routing.AddDimensionWithVehicleCapacity(demand_cb, 0, [p.vehicle_types[t].capacity for _, t in fleet],
                                            True, "Load")

    # --- distance
    dist_cb = routing.RegisterTransitCallback(
        lambda a, b: ctx.dist_m[manager.IndexToNode(a)][manager.IndexToNode(b)])
    big = 10 ** 9
    dist_caps = [int(p.vehicle_types[t].max_distance_km * 1000) if p.vehicle_types[t].max_distance_km else big
                 for _, t in fleet]
    routing.AddDimensionWithVehicleCapacity(dist_cb, 0, dist_caps, True, "Distance")
    if p.balance_routes:
        routing.GetDimensionOrDie("Distance").SetGlobalSpanCostCoefficient(100 if p.objective == "cost" else 1)

    # --- time (travel + service, windows, waiting)
    time_cb = routing.RegisterTransitCallback(
        lambda a, b: ctx.time_s[manager.IndexToNode(a)][manager.IndexToNode(b)]
        + ctx.service_s[manager.IndexToNode(a)])
    horizon = 3 * 86400
    routing.AddDimension(time_cb, p.max_wait_min * 60, horizon, False, "Time")
    time_dim = routing.GetDimensionOrDie("Time")
    start_s = p.depart_min * 60
    for c in ctx.customers:
        ws, we = ctx.tw_s[c], ctx.tw_e[c]
        if ws is not None or we is not None:
            time_dim.CumulVar(manager.NodeToIndex(c)).SetRange(ws if ws is not None else 0,
                                                              we if we is not None else horizon)
    for v in range(n_veh):
        time_dim.CumulVar(routing.Start(v)).SetRange(start_s, start_s + 8 * 3600)
        if p.max_route_duration_min:
            time_dim.SetSpanUpperBoundForVehicle(p.max_route_duration_min * 60, v)
        routing.AddVariableMinimizedByFinalizer(time_dim.CumulVar(routing.Start(v)))
        routing.AddVariableMinimizedByFinalizer(time_dim.CumulVar(routing.End(v)))

    # --- optional dropped visits
    if p.allow_unserved:
        for c in ctx.customers:
            routing.AddDisjunction([manager.NodeToIndex(c)], int(round(p.unserved_penalty * 100)))

    sp = pywrapcp.DefaultRoutingSearchParameters()
    sp.first_solution_strategy = _FIRST[p.first_solution]
    sp.local_search_metaheuristic = _META[p.metaheuristic]
    sp.time_limit.FromSeconds(int(time_limit_s or p.time_limit_s))
    sol = routing.SolveWithParameters(sp)
    if sol is None:
        raise Infeasible("No feasible plan found. Relax time windows, extend max route duration/distance, add "
                         "vehicles, or allow unserved customers.")

    routes: list[dict[str, Any]] = []
    for v, (depot, t) in enumerate(fleet):
        idx = routing.Start(v)
        seq: list[int] = []
        while not routing.IsEnd(idx):
            idx = sol.Value(routing.NextVar(idx))
            if not routing.IsEnd(idx):
                seq.append(manager.IndexToNode(idx))
        if seq:
            st = sol.Min(time_dim.CumulVar(routing.Start(v)))
            routes.append(eval_route(ctx, depot, seq, t, st))
    dropped = []
    for c in ctx.customers:
        i = manager.NodeToIndex(c)
        if sol.Value(routing.NextVar(i)) == i:
            dropped.append(c)
    plan = finalize_plan(ctx, routes, dropped, "after")
    plan["solver"] = {"objective_value": sol.ObjectiveValue() / (100 if p.objective == "cost" else 1),
                      "vehicles_in_fleet": n_veh, "time_limit_s": int(time_limit_s or p.time_limit_s)}
    return plan


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    b, a = before["totals"], after["totals"]

    def pct(x: float, y: float) -> float | None:
        return None if not x else round((x - y) / x * 100, 1)

    return {
        "cost_saved": round(b["cost"] - a["cost"], 2), "cost_saved_pct": pct(b["cost"], a["cost"]),
        "distance_saved_km": round(b["distance_km"] - a["distance_km"], 2),
        "distance_saved_pct": pct(b["distance_km"], a["distance_km"]),
        "vehicles_saved": b["vehicles_used"] - a["vehicles_used"],
        "duration_saved_h": round(b["duration_h"] - a["duration_h"], 2),
        "late_stops_before": b["late_stops"], "late_stops_after": a["late_stops"],
        "utilization_before": b["avg_utilization"], "utilization_after": a["avg_utilization"],
    }
