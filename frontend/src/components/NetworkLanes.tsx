'use client';
import { useMemo, useState } from 'react';
import Box from '@mui/material/Box';
import { useInk } from '@/lib/useInk';
import { hhmm, num } from '@/lib/format';
import type { GraphRoute, Loc, SupplyLink } from '@/lib/types';

const LANE = 40, GAP = 22, PAD = 24, X_SUP = 70, X_DEP = 290, X_LABEL = 380, X_CHAIN = 560, STEP = 34;

interface Props { routes: GraphRoute[]; depots: Loc[]; suppliers: Loc[]; links: SupplyLink[]; selected?: string | null; onSelect?: (label: string | null) => void; colorOf: (idx: number) => string }

/** Tiered supply-chain diagram: suppliers -> depots -> one lane per route with its stops in sequence. */
export default function NetworkLanes({ routes, depots, suppliers, links, selected, onSelect, colorOf }: Props) {
  const ink = useInk();
  const [tip, setTip] = useState<{ x: number; y: number; lines: string[] } | null>(null);

  const layout = useMemo(() => {
    let y = PAD;
    const blocks = depots.map((d) => {
      const rs = routes.filter((r) => r.depot_id === d.id);
      const h = Math.max(1, rs.length) * LANE;
      const b = { depot: d, routes: rs, top: y, h, cy: y + h / 2 };
      y += h + GAP;
      return b;
    });
    const maxStops = Math.max(1, ...routes.map((r) => r.stops.length));
    return { blocks, height: y + PAD - GAP, width: X_CHAIN + maxStops * STEP + 60 };
  }, [routes, depots]);

  const supY = useMemo(() => {
    // each supplier sits at the mean height of the depots it feeds
    const m = new Map<string, number>();
    for (const s of suppliers) {
      const ys = links.filter((l) => l.source === s.id).map((l) => layout.blocks.find((b) => b.depot.id === l.target)?.cy).filter((v): v is number => v != null);
      m.set(s.id, ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : PAD);
    }
    // de-overlap
    const sorted = [...m.entries()].sort((a, b) => a[1] - b[1]);
    let last = -Infinity;
    for (const [id, v] of sorted) { const nv = Math.max(v, last + 54); m.set(id, nv); last = nv; }
    return m;
  }, [suppliers, links, layout]);

  const H = Math.max(layout.height, ...[...supY.values()].map((v) => v + 40), 120);
  const show = (e: React.MouseEvent, lines: string[]) => {
    const r = (e.currentTarget.closest('[data-wrap]') as HTMLElement).getBoundingClientRect();
    setTip({ x: e.clientX - r.left + 12, y: e.clientY - r.top + 12, lines });
  };

  return (
    <Box data-wrap sx={{ position: 'relative', overflowX: 'auto', border: 1, borderColor: 'divider', borderRadius: 2, bgcolor: 'background.paper' }}>
      <svg width={layout.width} height={H} role="img" aria-label="Supply chain network diagram" style={{ display: 'block', fontFamily: 'inherit' }}>
        {[['Suppliers', X_SUP], ['Depots', X_DEP], ['Routes', X_LABEL], ['Stops in delivery order', X_CHAIN]].map(([t, x]) => (
          <text key={t as string} x={x as number} y={14} fontSize={10.5} fontWeight={650} letterSpacing=".06em" fill={ink.muted} textAnchor={x === X_SUP || x === X_DEP ? 'middle' : 'start'}>{(t as string).toUpperCase()}</text>
        ))}
        {/* supplier -> depot links */}
        {links.map((l) => {
          const b = layout.blocks.find((x) => x.depot.id === l.target); const sy = supY.get(l.source);
          if (!b || sy == null) return null;
          const mx = (X_SUP + X_DEP) / 2;
          return (
            <g key={`${l.source}-${l.target}`}>
              <path d={`M${X_SUP + 14},${sy} C${mx},${sy} ${mx},${b.cy} ${X_DEP - 18},${b.cy}`} fill="none" stroke={ink.supplier} strokeWidth={2} opacity={0.7} />
              <text x={mx} y={(sy + b.cy) / 2 - 6} textAnchor="middle" fontSize={11} fill={ink.muted}>{num(l.km, 0)} km</text>
            </g>
          );
        })}
        {suppliers.map((s) => {
          const y = supY.get(s.id) ?? PAD;
          return (
            <g key={s.id} onMouseMove={(e) => show(e, [s.name, 'Supplier'])} onMouseLeave={() => setTip(null)}>
              <rect x={X_SUP - 14} y={y - 14} width={28} height={28} rx={4} transform={`rotate(45 ${X_SUP} ${y})`} fill={ink.supplier} stroke={ink.surface} strokeWidth={2.5} />
              <text x={X_SUP} y={y + 32} textAnchor="middle" fontSize={11.5} fontWeight={600} fill={ink.text}>{s.id}</text>
            </g>
          );
        })}
        {layout.blocks.map((b) => (
          <g key={b.depot.id}>
            <rect x={X_LABEL - 12} y={b.top - 4} width={layout.width - X_LABEL - 8} height={b.h + 8} rx={8} fill={ink.grid} opacity={0.35} />
            <g onMouseMove={(e) => show(e, [b.depot.name, `${b.routes.length} routes · ${b.routes.reduce((a, r) => a + r.stops.length, 0)} customers`])} onMouseLeave={() => setTip(null)}>
              <rect x={X_DEP - 18} y={b.cy - 18} width={36} height={36} rx={9} fill={ink.depot} stroke={ink.surface} strokeWidth={2.5} />
              <path d="M12 3 3 9v12h6v-7h6v7h6V9z" transform={`translate(${X_DEP - 11} ${b.cy - 11}) scale(.92)`} fill={ink.surface} />
              <text x={X_DEP} y={b.cy + 34} textAnchor="middle" fontSize={11.5} fontWeight={600} fill={ink.text}>{b.depot.id}</text>
            </g>
            {b.routes.map((r, i) => {
              const cy = b.top + i * LANE + LANE / 2, col = colorOf(r.idx), sel = selected === r.label, dim = selected != null && !sel;
              const x0 = X_CHAIN, xs = r.stops.map((_, k) => x0 + k * STEP);
              return (
                <g key={r.label} opacity={dim ? 0.3 : 1} style={{ cursor: 'pointer' }} onClick={() => onSelect?.(sel ? null : r.label)}>
                  <path d={`M${X_DEP + 18},${b.cy} C${X_DEP + 70},${b.cy} ${X_LABEL - 60},${cy} ${X_LABEL - 8},${cy}`} fill="none" stroke={col} strokeWidth={sel ? 3 : 2} opacity={0.8} />
                  <text x={X_LABEL} y={cy - 3} fontSize={12.5} fontWeight={650} fill={ink.text}>{r.label.replace('before-', 'R').replace('after-', 'R')}</text>
                  <text x={X_LABEL} y={cy + 12} fontSize={11} fill={ink.muted}>{num(r.distance_km, 0)} km · {r.load}/{r.capacity}</text>
                  <line x1={X_CHAIN - 70} y1={cy} x2={xs[xs.length - 1] ?? x0} y2={cy} stroke={col} strokeWidth={sel ? 3.5 : 2.4} strokeLinecap="round" />
                  <line x1={X_LABEL + 96} y1={cy} x2={X_CHAIN - 70} y2={cy} stroke={col} strokeWidth={2.4} strokeDasharray="2 5" strokeLinecap="round" opacity={0.0} />
                  {r.stops.map((s, k) => (
                    <g key={s.id} onMouseMove={(e) => show(e, [`${s.id} · ${s.name}`, `${r.label} · stop ${s.seq} · arrives ${hhmm(s.arrival_min)}${s.late ? ' · LATE' : ''}`, `demand ${s.demand}`])} onMouseLeave={() => setTip(null)}>
                      {s.late && <circle cx={xs[k]} cy={cy} r={11} fill="none" stroke={ink.bad} strokeWidth={2.2} />}
                      <circle cx={xs[k]} cy={cy} r={6.5} fill={col} stroke={ink.surface} strokeWidth={2} />
                    </g>
                  ))}
                </g>
              );
            })}
            {b.routes.length === 0 && <text x={X_LABEL} y={b.cy + 4} fontSize={12} fill={ink.muted}>No routes from this depot</text>}
          </g>
        ))}
      </svg>
      {tip && (
        <Box sx={{ position: 'absolute', left: tip.x, top: tip.y, pointerEvents: 'none', bgcolor: 'grey.900', color: '#fff', px: 1.25, py: 0.75, borderRadius: 1.5, fontSize: 12, zIndex: 3, maxWidth: 280, boxShadow: 3 }}>
          {tip.lines.map((l, i) => <div key={i} style={{ fontWeight: i === 0 ? 650 : 400 }}>{l}</div>)}
        </Box>
      )}
    </Box>
  );
}
