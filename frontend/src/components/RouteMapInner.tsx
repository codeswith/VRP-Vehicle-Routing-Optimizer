'use client';
import { useEffect, useRef } from 'react';
import * as maplibregl from 'maplibre-gl';
import type { GeoJSONSource, Map as MLMap, MapMouseEvent } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import { hhmm } from '@/lib/format';
import type { MapProps } from './RouteMap';

// Free OpenStreetMap raster tiles. Override with NEXT_PUBLIC_TILE_URL (e.g. a self-hosted or keyed tile server).
const TILE_URL = process.env.NEXT_PUBLIC_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const ATTR = '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
let workerReady = false;
const groups = new Map<string, Set<MLMap>>();

function marker(kind: 'depot' | 'supplier', name: string, color: string, ring: string) {
  const el = document.createElement('div');
  el.title = `${kind === 'depot' ? 'Depot' : 'Supplier'}: ${name}`;
  el.style.cssText = `width:${kind === 'depot' ? 22 : 18}px;height:${kind === 'depot' ? 22 : 18}px;background:${color};` +
    `border:2.5px solid ${ring};box-shadow:0 1px 4px rgba(0,0,0,.35);cursor:default;` +
    (kind === 'depot' ? 'border-radius:6px;' : 'transform:rotate(45deg);border-radius:3px;');
  if (kind === 'depot') el.innerHTML = '<svg viewBox="0 0 24 24" width="14" height="14" style="display:block;margin:1.5px" fill="#fff"><path d="M12 3 3 9v12h6v-7h6v7h6V9z"/></svg>';
  return el;
}

export default function RouteMapInner(p: MapProps) {
  const host = useRef<HTMLDivElement>(null);
  const map = useRef<MLMap | null>(null);
  const loaded = useRef(false);
  const markers = useRef<maplibregl.Marker[]>([]);
  const latest = useRef(p);
  latest.current = p;

  // ---- create map once
  useEffect(() => {
    if (!workerReady) { maplibregl.setWorkerUrl('/maplibre/maplibre-gl-worker.mjs'); workerReady = true; }
    const m = new maplibregl.Map({
      container: host.current!, center: [-87.7, 41.85], zoom: 8.5, attributionControl: { compact: true },
      style: {
        version: 8,
        sources: { osm: { type: 'raster', tiles: [TILE_URL], tileSize: 256, maxzoom: 19, attribution: ATTR } },
        layers: [
          // the basemap is toned down so route colours carry the information
          { id: 'base-light', type: 'raster', source: 'osm', layout: { visibility: 'visible' },
            paint: { 'raster-saturation': -0.85, 'raster-contrast': -0.15, 'raster-brightness-min': 0.12 } },
          { id: 'base-dark', type: 'raster', source: 'osm', layout: { visibility: 'none' },
            paint: { 'raster-saturation': -0.9, 'raster-brightness-max': 0.3, 'raster-contrast': 0.1 } },
        ],
      },
    });
    map.current = m;
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 12, maxWidth: '260px' });

    m.on('load', () => {
      const empty = { type: 'FeatureCollection', features: [] } as GeoJSON.FeatureCollection;
      m.addSource('routes', { type: 'geojson', data: empty });
      m.addSource('stops', { type: 'geojson', data: empty });
      m.addSource('links', { type: 'geojson', data: empty });
      m.addLayer({ id: 'links', type: 'line', source: 'links', paint: { 'line-color': ['get', 'color'], 'line-width': 1.6, 'line-dasharray': [1, 2], 'line-opacity': 0.8 } });
      m.addLayer({ id: 'routes-casing', type: 'line', source: 'routes', layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': ['get', 'surface'], 'line-width': ['case', ['get', 'sel'], 7, 5], 'line-opacity': ['case', ['get', 'dim'], 0.1, 0.8] } });
      m.addLayer({ id: 'routes-solid', type: 'line', source: 'routes', filter: ['!', ['get', 'dash']], layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': ['get', 'color'], 'line-width': ['case', ['get', 'sel'], 4.5, 2.6], 'line-opacity': ['case', ['get', 'dim'], 0.18, 0.95] } });
      m.addLayer({ id: 'routes-dash', type: 'line', source: 'routes', filter: ['get', 'dash'], layout: { 'line-join': 'round' },
        paint: { 'line-color': ['get', 'color'], 'line-width': ['case', ['get', 'sel'], 4.5, 2.6], 'line-dasharray': [2.2, 1.4], 'line-opacity': ['case', ['get', 'dim'], 0.18, 0.95] } });
      m.addLayer({ id: 'stops-late', type: 'circle', source: 'stops', filter: ['==', ['get', 'late'], true],
        paint: { 'circle-radius': 10, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': ['get', 'bad'], 'circle-stroke-width': 2.2, 'circle-opacity': ['case', ['get', 'dim'], 0.2, 1] } });
      m.addLayer({ id: 'stops', type: 'circle', source: 'stops',
        paint: { 'circle-radius': ['case', ['get', 'sel'], 6.5, 5], 'circle-color': ['get', 'color'], 'circle-stroke-color': ['get', 'surface'], 'circle-stroke-width': 2,
          'circle-opacity': ['case', ['get', 'dim'], 0.25, 1], 'circle-stroke-opacity': ['case', ['get', 'dim'], 0.25, 1] } });
      loaded.current = true;
      apply(true);
    });

    const hit = (e: MapMouseEvent) => (loaded.current && m.getLayer('stops') ? m.queryRenderedFeatures(e.point, { layers: ['stops', 'routes-solid', 'routes-dash'] })[0] : undefined);
    m.on('mousemove', (e: MapMouseEvent) => {
      const f = hit(e);
      m.getCanvas().style.cursor = f ? 'pointer' : '';
      const pr = f?.properties as Record<string, unknown> | undefined;
      if (f && f.layer.id === 'stops' && pr) {
        const el = document.createElement('div');
        const b = document.createElement('b'); b.textContent = `${pr.sid} · ${pr.name}`;
        const d = document.createElement('div');
        d.textContent = Number(pr.seq) > 0
          ? `${pr.route} · stop ${pr.seq} · arrives ${hhmm(Number(pr.arr))}${pr.late ? ' (LATE)' : ''} · demand ${pr.demand}`
          : `${pr.route} · demand ${pr.demand}`;
        d.style.cssText = 'font-size:12px;margin-top:2px;color:#444';
        el.append(b, d);
        popup.setLngLat((f.geometry as GeoJSON.Point).coordinates as [number, number]).setDOMContent(el).addTo(m);
      } else popup.remove();
    });
    m.on('mouseout', () => popup.remove());
    m.on('click', (e: MapMouseEvent) => {
      const f = hit(e);
      latest.current.onSelect?.(f ? (f.properties as { rid: string }).rid : null);
    });

    // camera sync for side-by-side comparison
    m.on('move', (e: { originalEvent?: unknown }) => {
      const g = latest.current.group;
      if (!g || !e.originalEvent) return;
      groups.get(g)?.forEach((o) => { if (o !== m) o.jumpTo({ center: m.getCenter(), zoom: m.getZoom(), bearing: m.getBearing(), pitch: m.getPitch() }); });
    });
    if (p.group) { if (!groups.has(p.group)) groups.set(p.group, new Set()); groups.get(p.group)!.add(m); }

    const ro = new ResizeObserver(() => m.resize());
    ro.observe(host.current!);
    return () => {
      ro.disconnect(); markers.current.forEach((x) => x.remove()); markers.current = [];
      if (p.group) groups.get(p.group)?.delete(m);
      m.remove(); map.current = null; loaded.current = false;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function apply(fit: boolean) {
    const m = map.current, q = latest.current;
    if (!m || !loaded.current) return;
    m.setLayoutProperty('base-light', 'visibility', q.mode === 'dark' ? 'none' : 'visible');
    m.setLayoutProperty('base-dark', 'visibility', q.mode === 'dark' ? 'visible' : 'none');
    const anySel = q.selected != null;
    const lines: GeoJSON.Feature[] = []; const pts: GeoJSON.Feature[] = [];
    const bounds = new maplibregl.LngLatBounds();
    for (const r of q.routes) {
      const sel = q.selected === r.id, dim = anySel && !sel;
      lines.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: r.coords },
        properties: { rid: r.id, color: r.color, dash: r.dash, sel, dim, surface: q.surface } });
      r.coords.forEach((c) => bounds.extend(c));
      r.stops.forEach((s, i) => pts.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [s.lon, s.lat] },
        properties: { rid: r.id, route: r.label, sid: s.id, name: s.name, seq: i + 1, arr: s.arrival_min, late: s.late, demand: s.demand,
          color: r.color, sel, dim, surface: q.surface, bad: q.bad } }));
    }
    for (const u of q.unserved ?? []) {
      pts.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [u.lon, u.lat] },
        properties: { rid: '', route: 'UNSERVED', sid: u.id, name: u.name, seq: 0, arr: 0, late: false, demand: u.demand, color: '#9a9a9a', sel: false, dim: false, surface: q.surface, bad: q.bad } });
      bounds.extend([u.lon, u.lat]);
    }
    for (const c of q.customers ?? []) {
      pts.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [c.lon, c.lat] },
        properties: { rid: '', route: 'Customer', sid: c.id, name: c.name, seq: 0, arr: 0, late: false, demand: c.demand, color: '#2f7ec9', sel: false, dim: false, surface: q.surface, bad: q.bad } });
      bounds.extend([c.lon, c.lat]);
    }
    (m.getSource('routes') as GeoJSONSource).setData({ type: 'FeatureCollection', features: lines });
    (m.getSource('stops') as GeoJSONSource).setData({ type: 'FeatureCollection', features: pts });
    const links: GeoJSON.Feature[] = (q.links ?? []).map((l) => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: l.coords }, properties: { color: q.supplierColor } }));
    (m.getSource('links') as GeoJSONSource).setData({ type: 'FeatureCollection', features: links });

    markers.current.forEach((x) => x.remove()); markers.current = [];
    for (const d of q.depots) {
      markers.current.push(new maplibregl.Marker({ element: marker('depot', d.name, q.depotColor, q.surface) }).setLngLat([d.lon, d.lat]).addTo(m));
      bounds.extend([d.lon, d.lat]);
    }
    for (const s of q.suppliers ?? []) {
      markers.current.push(new maplibregl.Marker({ element: marker('supplier', s.name, q.supplierColor, q.surface) }).setLngLat([s.lon, s.lat]).addTo(m));
      if (q.fitSuppliers) bounds.extend([s.lon, s.lat]);
    }
    if (fit && !bounds.isEmpty()) m.fitBounds(bounds, { padding: 56, duration: 0, maxZoom: 13 });
  }

  const fitKey = p.fitKey ?? p.routes.map((r) => r.id).join('|') + p.depots.length;
  useEffect(() => { apply(true); }, [fitKey, p.mode, p.depots, p.suppliers, p.links, p.unserved, p.customers]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { apply(false); }, [p.selected, p.routes]); // eslint-disable-line react-hooks/exhaustive-deps

  return <div ref={host} style={{ width: '100%', height: p.height ?? 460, borderRadius: 12, overflow: 'hidden' }} />;
}
