'use client';
import Box from '@mui/material/Box';
import Stack from '@/components/Stack';
import Typography from '@mui/material/Typography';
import { useInk } from '@/lib/useInk';
import { money, num } from '@/lib/format';
import type { Totals } from '@/lib/types';

interface Metric { key: string; label: string; before: number; after: number; fmt: (n: number) => string; lowerIsBetter: boolean; unit?: string }

function Bar({ value, max, color, label }: { value: number; max: number; color: string; label: string }) {
  const w = max > 0 ? Math.max(value / max, value > 0 ? 0.01 : 0) : 0;
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, height: 18 }}>
      <Box sx={{ flex: 1, position: 'relative', height: 10 }}>
        <Box sx={{ position: 'absolute', inset: 0, width: `${w * 100}%`, bgcolor: color, borderRadius: '0 5px 5px 0', transition: 'width .5s' }} />
      </Box>
      <Typography variant="body2" sx={{ width: 84, textAlign: 'right', fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>{label}</Typography>
    </Box>
  );
}

export default function CompareBars({ before, after }: { before: Totals; after: Totals }) {
  const ink = useInk();
  const metrics: Metric[] = [
    { key: 'cost', label: 'Total cost', before: before.cost, after: after.cost, fmt: (n) => money(n), lowerIsBetter: true },
    { key: 'dist', label: 'Distance', before: before.distance_km, after: after.distance_km, fmt: (n) => `${num(n, 0)} km`, lowerIsBetter: true },
    { key: 'dur', label: 'Route time (all vehicles)', before: before.duration_h, after: after.duration_h, fmt: (n) => `${num(n, 1)} h`, lowerIsBetter: true },
    { key: 'veh', label: 'Vehicles used', before: before.vehicles_used, after: after.vehicles_used, fmt: (n) => num(n), lowerIsBetter: true },
    { key: 'late', label: 'Late deliveries', before: before.late_stops, after: after.late_stops, fmt: (n) => num(n), lowerIsBetter: true },
    { key: 'wait', label: 'Waiting time', before: before.wait_h, after: after.wait_h, fmt: (n) => `${num(n, 1)} h`, lowerIsBetter: true },
  ];
  return (
    <Box>
      <Stack direction="row" spacing={2.5} sx={{ mb: 2 }}>
        {[['Before (legacy plan)', ink.before], ['After (optimised)', ink.after]].map(([l, c]) => (
          <Stack key={l} direction="row" spacing={0.75} alignItems="center"><Box sx={{ width: 12, height: 12, borderRadius: 0.5, bgcolor: c }} /><Typography variant="body2" color="text.secondary">{l}</Typography></Stack>
        ))}
      </Stack>
      <Stack spacing={2.25}>
        {metrics.map((m) => {
          const max = Math.max(m.before, m.after);
          const change = m.before ? (m.after - m.before) / m.before : 0;
          const good = m.lowerIsBetter ? change < 0 : change > 0;
          return (
            <Box key={m.key}>
              <Stack direction="row" justifyContent="space-between" alignItems="baseline">
                <Typography variant="body2" sx={{ fontWeight: 600 }}>{m.label}</Typography>
                {m.before !== m.after && m.before > 0 && (
                  <Typography variant="caption" sx={{ fontWeight: 700, color: good ? 'success.main' : 'error.main' }}>
                    {change < 0 ? '▼' : '▲'} {Math.abs(change * 100).toFixed(1)}%
                  </Typography>
                )}
              </Stack>
              <Bar value={m.before} max={max} color={ink.before} label={m.fmt(m.before)} />
              <Bar value={m.after} max={max} color={ink.after} label={m.fmt(m.after)} />
            </Box>
          );
        })}
      </Stack>
    </Box>
  );
}
