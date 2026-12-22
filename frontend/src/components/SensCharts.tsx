'use client';
import Box from '@mui/material/Box';
import { useInk } from '@/lib/useInk';
import { money, num } from '@/lib/format';
import type { SensJob, SensParam, SensPoint } from '@/lib/types';

export type Metric = 'effective_cost' | 'distance_km' | 'vehicles' | 'unserved' | 'late_stops';
export const METRICS: { key: Metric; label: string; fmt: (n: number) => string }[] = [
  { key: 'effective_cost', label: 'Total cost (incl. unserved penalty)', fmt: (n) => money(n) },
  { key: 'distance_km', label: 'Distance', fmt: (n) => `${num(n, 0)} km` },
  { key: 'vehicles', label: 'Vehicles used', fmt: (n) => num(n) },
  { key: 'unserved', label: 'Unserved customers', fmt: (n) => num(n) },
  { key: 'late_stops', label: 'Late deliveries', fmt: (n) => num(n) },
];
const val = (p: SensPoint, m: Metric) => (p.status === 'ok' ? (p[m] as number | undefined) ?? null : null);
const sign = (n: number) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${Math.abs(n)}%`;

type Res = NonNullable<SensJob['results']>;

/** Tornado: how far each input swings the metric, left of baseline = better (blue), right = worse (red). */
export function Tornado({ res, metric }: { res: Res; metric: Metric }) {
  const ink = useInk();
  const m = METRICS.find((x) => x.key === metric)!;
  const base = res.baseline[metric] as number;
  const rows = res.parameters.map((p) => {
    const pts = p.points.map((pt) => ({ pt, v: val(pt, metric) })).filter((x): x is { pt: SensPoint; v: number } => x.v != null);
    const lo = pts.reduce((a, b) => (b.v < a.v ? b : a), { pt: null as unknown as SensPoint, v: base });
    const hi = pts.reduce((a, b) => (b.v > a.v ? b : a), { pt: null as unknown as SensPoint, v: base });
    return { p, lo, hi, span: hi.v - lo.v };
  }).sort((a, b) => b.span - a.span);
  const all = rows.flatMap((r) => [r.lo.v, r.hi.v, base]);
  const min = Math.min(...all), max = Math.max(...all), pad = (max - min || 1) * 0.04;
  const L = 200, W = 860, R = 120, ROW = 46, TOP = 34, H = TOP + rows.length * ROW + 10;
  const PL = L + 130; // plot starts right of the row labels, leaving room for the left-hand value label
  const x = (v: number) => PL + ((v - (min - pad)) / (max + pad - (min - pad))) * (W - PL - R);
  const bx = x(base);
  return (
    <Box sx={{ overflowX: 'auto' }}>
      <svg width={W} height={H} role="img" aria-label={`Tornado chart of ${m.label} sensitivity`} style={{ display: 'block', fontFamily: 'inherit' }}>
        <line x1={bx} x2={bx} y1={TOP - 12} y2={H - 6} stroke={ink.text} strokeWidth={1.5} strokeDasharray="6 4" />
        <text x={bx} y={TOP - 18} textAnchor="middle" fontSize={11.5} fontWeight={650} fill={ink.text}>Today: {m.fmt(base)}</text>
        {rows.map((r, i) => {
          const y = TOP + i * ROW + ROW / 2;
          const better = r.lo.v < base, worse = r.hi.v > base;
          return (
            <g key={r.p.key}>
              <text x={L - 14} y={y - 2} textAnchor="end" fontSize={13} fontWeight={600} fill={ink.text}>{r.p.label}</text>
              <text x={L - 14} y={y + 13} textAnchor="end" fontSize={11} fill={ink.muted}>base {r.p.base_value != null ? num(r.p.base_value, 1) : '–'} {r.p.unit}</text>
              {better && <>
                <rect x={x(r.lo.v)} y={y - 9} width={bx - x(r.lo.v) - 1} height={18} rx={4} fill="#257de0" opacity={0.95}><title>{`${r.p.label} ${sign(r.lo.pt.pct)} → ${m.fmt(r.lo.v)}`}</title></rect>
                <text x={x(r.lo.v) - 7} y={y + 4} textAnchor="end" fontSize={12} fontWeight={600} fill={ink.text}>{sign(r.lo.pt.pct)} · {m.fmt(r.lo.v)}</text></>}
              {worse && <>
                <rect x={bx + 1} y={y - 9} width={x(r.hi.v) - bx - 1} height={18} rx={4} fill="#ec4647" opacity={0.95}><title>{`${r.p.label} ${sign(r.hi.pt.pct)} → ${m.fmt(r.hi.v)}`}</title></rect>
                <text x={x(r.hi.v) + 7} y={y + 4} fontSize={12} fontWeight={600} fill={ink.text}>{sign(r.hi.pt.pct)} · {m.fmt(r.hi.v)}</text></>}
              {!better && !worse && <text x={bx + 8} y={y + 4} fontSize={12} fill={ink.muted}>no effect</text>}
            </g>
          );
        })}
      </svg>
    </Box>
  );
}

/** One small chart per input with a shared y-axis, so panels are comparable. Red ring = customers left unserved. */
export function SmallMultiples({ res, metric }: { res: Res; metric: Metric }) {
  const ink = useInk();
  const m = METRICS.find((x) => x.key === metric)!;
  const base = res.baseline[metric] as number;
  const pts = res.parameters.flatMap((p) => p.points.map((x) => val(x, metric))).filter((v): v is number => v != null).concat(base);
  const min = Math.min(...pts), max = Math.max(...pts), pad = (max - min || 1) * 0.12;
  const lo = Math.max(0, min - pad), hi = max + pad;
  const W = 300, H = 170, ml = 12, mr = 18, mt = 26, mb = 30;
  const levels = [...res.levels_pct.slice().sort((a, b) => a - b)];
  const xs = (pct: number) => { const all = [...levels.filter((l) => l < 0), 0, ...levels.filter((l) => l > 0)]; const i = all.indexOf(pct); return ml + (i / (all.length - 1 || 1)) * (W - ml - mr); };
  const ys = (v: number) => mt + (1 - (v - lo) / (hi - lo || 1)) * (H - mt - mb);
  return (
    <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))' }}>
      {res.parameters.map((p: SensParam) => {
        const series = [{ pct: 0, v: base, unserved: res.baseline.unserved ?? 0, value: p.base_value }, ...p.points.map((x) => ({ pct: x.pct, v: val(x, metric), unserved: x.unserved ?? 0, value: x.value }))]
          .filter((s): s is { pct: number; v: number; unserved: number; value: number | null } => s.v != null).sort((a, b) => a.pct - b.pct);
        return (
          <Box key={p.key} sx={{ border: 1, borderColor: 'divider', borderRadius: 2, p: 1.25 }}>
            <svg width="100%" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${p.label}: ${m.label} versus change in input`} style={{ display: 'block', fontFamily: 'inherit' }}>
              <text x={ml} y={14} fontSize={13} fontWeight={650} fill={ink.text}>{p.label}</text>
              <text x={W - mr} y={14} textAnchor="end" fontSize={11.5} fill={ink.muted}>swing {p.swing_pct ?? 0}%</text>
              <line x1={ml} x2={W - mr} y1={ys(base)} y2={ys(base)} stroke={ink.muted} strokeWidth={1.2} strokeDasharray="5 4" />
              <line x1={ml} x2={W - mr} y1={H - mb + 4} y2={H - mb + 4} stroke={ink.axis} />
              {[...levels.filter((l) => l < 0), 0, ...levels.filter((l) => l > 0)].map((l) => <text key={l} x={xs(l)} y={H - 10} textAnchor="middle" fontSize={11} fill={ink.muted}>{l === 0 ? 'today' : sign(l)}</text>)}
              <polyline fill="none" stroke={ink.after} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" points={series.map((s) => `${xs(s.pct)},${ys(s.v)}`).join(' ')} />
              {series.map((s) => (
                <g key={s.pct}>
                  {s.unserved > (res.baseline.unserved ?? 0) && <circle cx={xs(s.pct)} cy={ys(s.v)} r={9} fill="none" stroke={ink.bad} strokeWidth={2} />}
                  <circle cx={xs(s.pct)} cy={ys(s.v)} r={4.5} fill={ink.after} stroke={ink.surface} strokeWidth={2}><title>{`${sign(s.pct)}${s.value != null ? ` (${num(s.value, 1)} ${p.unit})` : ''}: ${m.fmt(s.v)}${s.unserved ? ` · ${s.unserved} unserved` : ''}`}</title></circle>
                  {(s.pct === series[0].pct || s.pct === series[series.length - 1].pct) && <text x={xs(s.pct)} y={ys(s.v) - 11} textAnchor={s.pct === series[0].pct ? 'start' : 'end'} fontSize={11.5} fontWeight={600} fill={ink.text}>{m.fmt(s.v)}</text>}
                </g>
              ))}
            </svg>
          </Box>
        );
      })}
    </Box>
  );
}
