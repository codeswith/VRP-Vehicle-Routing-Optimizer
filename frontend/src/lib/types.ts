export type LocType = 'supplier' | 'depot' | 'customer';

export interface Loc {
  id: string; name: string; type: LocType; lat: number; lon: number; demand: number;
  tw_start: number | null; tw_end: number | null; service_min: number | null; parent: string | null;
}
export interface SupplyLink { source: string; target: string; km: number }
export interface Dataset {
  id: number; name: string; description: string; created_at: string;
  counts: { supplier: number; depot: number; customer: number }; total_demand: number; runs: number;
  locations?: Loc[]; suggested_params?: RunParams; supply_links?: SupplyLink[]; graph_source?: string; warnings?: string[];
}
export interface VehicleType {
  name: string; count: number; capacity: number; fixed_cost: number; cost_per_km: number; max_distance_km: number | null;
}
export interface RunParams {
  vehicle_types: VehicleType[]; depot_ids: string[] | null; speed_kmh: number; circuity: number; depart_min: number;
  max_route_duration_min: number | null; cost_per_hour: number; use_time_windows: boolean; default_service_min: number;
  max_wait_min: number; allow_unserved: boolean; unserved_penalty: number; objective: 'cost' | 'distance';
  balance_routes: boolean; baseline_strategy: 'sequential' | 'nearest_neighbor';
  first_solution: string; metaheuristic: string; time_limit_s: number;
}
export interface Stop {
  id: string; name: string; lat: number; lon: number; demand: number; arrival_min: number; wait_min?: number;
  departure_min?: number; late: boolean; tw?: [number | null, number | null];
}
export interface Route {
  id: string; index: number; depot_id: string; depot_name: string; vehicle_type: string; capacity: number;
  stops: Stop[]; geometry: [number, number][]; n_stops: number; distance_km: number; travel_min: number;
  service_min: number; wait_min: number; duration_min: number; start_min: number; end_min: number; load: number;
  utilization: number; late_stops: number; late_min: number; cost: number; overload: boolean;
}
export interface Totals {
  routes: number; vehicles_used: number; distance_km: number; travel_h: number; duration_h: number; wait_h: number;
  cost: number; late_stops: number; late_min: number; customers_served: number; customers_total: number;
  unserved: { id: string; name: string }[]; avg_utilization: number; overloaded_routes: number; longest_route_h: number;
}
export interface Plan { label: string; totals: Totals; routes: Route[] }
export interface Comparison {
  cost_saved: number; cost_saved_pct: number | null; distance_saved_km: number; distance_saved_pct: number | null;
  vehicles_saved: number; duration_saved_h: number; late_stops_before: number; late_stops_after: number;
  utilization_before: number; utilization_after: number;
}
export interface Run {
  id: number; dataset_id: number; name: string; status: 'queued' | 'running' | 'done' | 'failed'; error: string | null;
  created_at: string; finished_at: string | null; params: RunParams;
  summary: { comparison: Comparison; before: Totals; after: Totals; solver?: { time_limit_s: number }; graph_synced: boolean } | null;
  baseline?: Plan | null; optimized?: Plan | null;
}
export interface GraphStop { id: string; name: string; lat: number; lon: number; demand: number; seq: number; arrival_min: number; late: boolean }
export interface GraphRoute {
  idx: number; label: string; vehicle: string; distance_km: number; duration_min: number; load: number; capacity: number;
  cost: number; late_stops: number; depot_id: string; depot_name: string; stops: GraphStop[];
}
export interface DepotStat { depot_id: string; depot: string; routes: number; customers: number; demand: number; distance_km: number }
export interface RunGraph {
  run_id: number; source: 'neo4j' | 'postgres-fallback';
  before: { routes: GraphRoute[]; depots: DepotStat[] }; after: { routes: GraphRoute[]; depots: DepotStat[] };
  supply_links: SupplyLink[];
}
export interface SensPoint {
  pct: number; value: number | null; status: string; cost?: number; effective_cost?: number; distance_km?: number;
  vehicles?: number; unserved?: number; late_stops?: number; duration_h?: number; utilization?: number; error?: string;
}
export interface SensParam {
  key: string; label: string; unit: string; base_value: number | null; points: SensPoint[]; swing: number;
  swing_pct: number | null; elasticity: number | null;
}
export interface SensJob {
  id: number; run_id: number; status: string; progress: number; error: string | null;
  config: { parameters: string[]; levels_pct: number[]; time_limit_s: number };
  results: null | {
    baseline: SensPoint & { status: string }; levels_pct: number[]; parameters: SensParam[]; insights: string[];
    solves: number; note: string;
  };
}
export interface ChatSource { n: number; title: string; scope: string; excerpt: string }
