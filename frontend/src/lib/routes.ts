import type { MapRoute } from '@/components/RouteMap';
import type { GraphRoute, Loc, Route } from './types';
import { routeColor } from './palette';

const dash = (i: number) => i >= 8; // beyond the 8 distinct hues, repeats are drawn dashed

export function planToMapRoutes(routes: Route[], cat: string[]): MapRoute[] {
  return routes.map((r, i) => ({
    id: r.id, label: r.id.replace(/^(before|after)-/, 'R'), color: routeColor(cat, i), dash: dash(i), coords: r.geometry,
    stops: r.stops.map((s) => ({ id: s.id, name: s.name, lat: s.lat, lon: s.lon, demand: s.demand, arrival_min: s.arrival_min, late: s.late })),
  }));
}

export function graphToMapRoutes(routes: GraphRoute[], depots: Loc[], cat: string[]): MapRoute[] {
  const dep = new Map(depots.map((d) => [d.id, d]));
  return routes.map((r, i) => {
    const d = dep.get(r.depot_id);
    const pts = r.stops.map((s) => [s.lon, s.lat] as [number, number]);
    const coords = d ? [[d.lon, d.lat] as [number, number], ...pts, [d.lon, d.lat] as [number, number]] : pts;
    return {
      id: r.label, label: r.label.replace(/^(before|after)-/, 'R'), color: routeColor(cat, i), dash: dash(i), coords,
      stops: r.stops.map((s) => ({ id: s.id, name: s.name, lat: s.lat, lon: s.lon, demand: s.demand, arrival_min: s.arrival_min, late: s.late })),
    };
  });
}

export const pointOf = (l: Loc) => ({ id: l.id, name: l.name, lat: l.lat, lon: l.lon });
