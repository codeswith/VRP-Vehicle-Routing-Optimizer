'use client';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import Chip from '@mui/material/Chip';
import FormControlLabel from '@mui/material/FormControlLabel';
import IconButton from '@mui/material/IconButton';
import InputAdornment from '@mui/material/InputAdornment';
import LinearProgress from '@mui/material/LinearProgress';
import MenuItem from '@mui/material/MenuItem';
import Slider from '@mui/material/Slider';
import Stack from '@/components/Stack';
import Switch from '@mui/material/Switch';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import AddIcon from '@mui/icons-material/Add';
import CloseIcon from '@mui/icons-material/Close';
import PlayIcon from '@mui/icons-material/PlayArrowRounded';
import UploadIcon from '@mui/icons-material/UploadFileOutlined';
import { EmptyState, PageHeader, Section } from '@/components/ui';
import { api } from '@/lib/api';
import { minToInput, money, num, timeToMin } from '@/lib/format';
import type { Dataset, Run, RunParams, VehicleType } from '@/lib/types';
import { useWorkspace } from '@/lib/workspace';

function Num({ label, value, onChange, unit, min, max, step, helper, nullable }: {
  label: string; value: number | null; onChange: (v: number | null) => void; unit?: string; min?: number; max?: number; step?: number; helper?: ReactNode; nullable?: boolean;
}) {
  return (
    <TextField size="small" type="number" label={label} value={value ?? ''} helperText={helper}
      onChange={(e) => { const s = e.target.value; onChange(s === '' ? (nullable ? null : (min ?? 0)) : Number(s)); }}
      slotProps={{ htmlInput: { min, max, step }, input: unit ? { endAdornment: <InputAdornment position="end">{unit}</InputAdornment> } : undefined }} />
  );
}

const PRESETS: { key: string; label: string; hint: string; patch: Partial<RunParams> }[] = [
  { key: 'balanced', label: 'Balanced', hint: 'Cost objective, 20 s search', patch: { objective: 'cost', time_limit_s: 20, balance_routes: false, metaheuristic: 'guided_local_search', first_solution: 'path_cheapest_arc' } },
  { key: 'distance', label: 'Shortest distance', hint: 'Minimise km only', patch: { objective: 'distance', time_limit_s: 20 } },
  { key: 'fair', label: 'Fair workloads', hint: 'Balance route lengths', patch: { objective: 'cost', balance_routes: true, time_limit_s: 25 } },
  { key: 'quick', label: 'Quick preview', hint: '5 s search', patch: { time_limit_s: 5, first_solution: 'savings' } },
  { key: 'deep', label: 'Deep search', hint: '90 s search', patch: { time_limit_s: 90, metaheuristic: 'guided_local_search' } },
];

export default function OptimizePage() {
  const router = useRouter();
  const qc = useQueryClient();
  const { dataset: dsLite, datasetId, setRunId, datasets } = useWorkspace();
  const detail = useQuery({ queryKey: ['dataset', datasetId], enabled: datasetId != null, queryFn: () => api<Dataset>(`/api/datasets/${datasetId}`) });
  const ds = detail.data;
  const [p, setP] = useState<RunParams | null>(null);
  const [name, setName] = useState('');
  const [runId, setRunLocal] = useState<number | null>(null);
  const [started, setStarted] = useState(0);
  const [tick, setTick] = useState(0);

  useEffect(() => { if (ds?.suggested_params) { setP({ ...ds.suggested_params, time_limit_s: 20 }); setRunLocal(null); } }, [ds?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (!runId) return; const t = setInterval(() => setTick((x) => x + 1), 500); return () => clearInterval(t); }, [runId]);

  const status = useQuery({ queryKey: ['run-status', runId], enabled: runId != null, queryFn: () => api<Run>(`/api/runs/${runId}`),
    refetchInterval: (q) => (q.state.data && (q.state.data.status === 'done' || q.state.data.status === 'failed') ? false : 1500) });
  const run = status.data;
  useEffect(() => {
    if (run?.status === 'done') { qc.invalidateQueries({ queryKey: ['runs'] }); qc.invalidateQueries({ queryKey: ['run', run.id] }); setRunId(run.id); }
  }, [run?.status]); // eslint-disable-line react-hooks/exhaustive-deps

  const start = useMutation({
    mutationFn: () => api<Run>('/api/runs', { method: 'POST', json: { dataset_id: datasetId, name, params: p } }),
    onSuccess: (r) => { setRunLocal(r.id); setStarted(Date.now()); qc.invalidateQueries({ queryKey: ['runs'] }); },
  });

  const set = <K extends keyof RunParams>(k: K, v: RunParams[K]) => setP((x) => (x ? { ...x, [k]: v } : x));
  const setVT = (i: number, patch: Partial<VehicleType>) => setP((x) => x && { ...x, vehicle_types: x.vehicle_types.map((v, j) => (j === i ? { ...v, ...patch } : v)) });

  const depots = useMemo(() => (ds?.locations ?? []).filter((l) => l.type === 'depot'), [ds]);
  const cap = useMemo(() => {
    if (!p || !ds) return null;
    const nDep = p.depot_ids?.length ?? depots.length;
    const total = p.vehicle_types.reduce((a, v) => a + v.count * v.capacity, 0) * nDep;
    return { total, demand: ds.total_demand, ratio: ds.total_demand ? total / ds.total_demand : 0, vehicles: p.vehicle_types.reduce((a, v) => a + v.count, 0) * nDep };
  }, [p, ds, depots]);

  if (!datasets.length) return <><PageHeader title="Optimise" /><EmptyState icon={<UploadIcon />} title="No dataset yet" text="Upload locations first, then come back to configure the optimisation." href="/data" cta="Go to Data & network" /></>;
  if (!p || !ds) return <LinearProgress />;

  const running = run && (run.status === 'queued' || run.status === 'running');
  const elapsed = started ? Math.round((Date.now() - started) / 1000) + 0 * tick : 0;

  return (
    <>
      <PageHeader title="Optimise" subtitle={<>Configure fleet, constraints and solver for <b>{dsLite?.name}</b>. The optimised plan is compared against a legacy baseline built from the same data.</>}
        actions={<Button size="large" variant="contained" startIcon={<PlayIcon />} disabled={start.isPending || !!running} onClick={() => start.mutate()}>Run optimisation</Button>} />

      <Stack direction="row" spacing={1} sx={{ mb: 2.5, flexWrap: 'wrap', gap: 1 }}>
        {PRESETS.map((x) => <Chip key={x.key} clickable variant="outlined" label={<span><b>{x.label}</b> · {x.hint}</span>} onClick={() => setP({ ...p, ...x.patch })} />)}
      </Stack>

      <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', xl: '1fr 380px' }, alignItems: 'start' }}>
        <Stack spacing={2.5}>
          <Section title="Fleet" subtitle="Vehicles available at each depot. Mix types to model small vans and large trucks."
            action={<Button size="small" startIcon={<AddIcon />} disabled={p.vehicle_types.length >= 4}
              onClick={() => set('vehicle_types', [...p.vehicle_types, { name: `Type ${p.vehicle_types.length + 1}`, count: 2, capacity: 60, fixed_cost: 90, cost_per_km: 0.9, max_distance_km: null }])}>Add type</Button>}>
            <Stack spacing={2}>
              {p.vehicle_types.map((v, i) => (
                <Box key={i} sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: { xs: '1fr 1fr', md: '1.3fr repeat(5, 1fr) 40px' }, alignItems: 'start' }}>
                  <TextField size="small" label="Name" value={v.name} onChange={(e) => setVT(i, { name: e.target.value })} />
                  <Num label="Count / depot" value={v.count} min={1} max={200} onChange={(x) => setVT(i, { count: Math.max(1, Math.round(x ?? 1)) })} />
                  <Num label="Capacity" value={v.capacity} min={1} unit="u" onChange={(x) => setVT(i, { capacity: Math.max(1, Math.round(x ?? 1)) })} />
                  <Num label="Fixed cost" value={v.fixed_cost} min={0} unit="$" onChange={(x) => setVT(i, { fixed_cost: x ?? 0 })} />
                  <Num label="Cost / km" value={v.cost_per_km} min={0} step={0.1} unit="$" onChange={(x) => setVT(i, { cost_per_km: x ?? 0 })} />
                  <Num label="Max km" value={v.max_distance_km} min={1} nullable unit="km" onChange={(x) => setVT(i, { max_distance_km: x })} />
                  <IconButton aria-label="Remove vehicle type" disabled={p.vehicle_types.length === 1} onClick={() => set('vehicle_types', p.vehicle_types.filter((_, j) => j !== i))}><CloseIcon /></IconButton>
                </Box>
              ))}
            </Stack>
            {cap && (
              <Box sx={{ mt: 2.5 }}>
                <Stack direction="row" justifyContent="space-between"><Typography variant="body2" color="text.secondary">Fleet capacity vs demand</Typography>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>{num(cap.total)} capacity · {num(cap.demand)} demand · {cap.ratio.toFixed(2)}× · {cap.vehicles} vehicles</Typography></Stack>
                <LinearProgress variant="determinate" value={Math.min(100, (cap.ratio / 2) * 100)} color={cap.ratio < 1 ? 'error' : cap.ratio < 1.15 ? 'warning' : 'primary'} sx={{ height: 8, borderRadius: 4, mt: 0.75 }} />
                {cap.ratio < 1 && <Alert severity="error" sx={{ mt: 1.5 }}>Fleet capacity is below total demand - enable “allow unserved customers” or add vehicles.</Alert>}
                {cap.ratio >= 1 && cap.ratio < 1.15 && <Alert severity="warning" sx={{ mt: 1.5 }}>Very little slack: packing is hard and time windows may become infeasible.</Alert>}
              </Box>
            )}
            {depots.length > 1 && (
              <Box sx={{ mt: 2.5 }}>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>Active depots (fleet is available at each)</Typography>
                <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
                  {depots.map((d) => { const on = !p.depot_ids || p.depot_ids.includes(d.id);
                    return <Chip key={d.id} label={`${d.id} · ${d.name}`} color={on ? 'primary' : 'default'} variant={on ? 'filled' : 'outlined'}
                      onClick={() => { const cur = p.depot_ids ?? depots.map((x) => x.id); const next = on ? cur.filter((x) => x !== d.id) : [...cur, d.id]; if (next.length) set('depot_ids', next.length === depots.length ? null : next); }} />; })}
                </Stack>
              </Box>
            )}
          </Section>

          <Section title="Operations" subtitle="How vehicles move and how time is costed.">
            <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' } }}>
              <Num label="Average speed" value={p.speed_kmh} unit="km/h" min={5} max={120} onChange={(x) => set('speed_kmh', x ?? 40)} />
              <Num label="Road circuity" value={p.circuity} step={0.05} min={1} max={2.5} helper="road ÷ straight line" onChange={(x) => set('circuity', x ?? 1.3)} />
              <TextField size="small" type="time" label="Earliest departure" value={minToInput(p.depart_min)} onChange={(e) => e.target.value && set('depart_min', timeToMin(e.target.value))} slotProps={{ inputLabel: { shrink: true } }} />
              <Num label="Max route duration" value={p.max_route_duration_min == null ? null : p.max_route_duration_min / 60} unit="h" step={0.5} min={0.5} nullable helper="blank = no limit" onChange={(x) => set('max_route_duration_min', x == null ? null : Math.round(x * 60))} />
              <Num label="Driver cost" value={p.cost_per_hour} unit="$/h" min={0} onChange={(x) => set('cost_per_hour', x ?? 0)} />
              <Num label="Default service time" value={p.default_service_min} unit="min" min={0} helper="when a stop has none" onChange={(x) => set('default_service_min', x ?? 0)} />
              <Num label="Max waiting" value={p.max_wait_min} unit="min" min={0} max={720} helper="before a window opens" onChange={(x) => set('max_wait_min', Math.round(x ?? 0))} />
            </Box>
          </Section>

          <Section title="Constraints & objective">
            <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' } }}>
              <Stack>
                <FormControlLabel control={<Switch checked={p.use_time_windows} onChange={(e) => set('use_time_windows', e.target.checked)} />} label="Respect customer time windows" />
                <FormControlLabel control={<Switch checked={p.balance_routes} onChange={(e) => set('balance_routes', e.target.checked)} />} label="Balance route lengths (fair workloads)" />
                <FormControlLabel control={<Switch checked={p.allow_unserved} onChange={(e) => set('allow_unserved', e.target.checked)} />} label="Allow unserved customers (penalised)" />
                {p.allow_unserved && <Box sx={{ mt: 1 }}><Num label="Penalty per unserved customer" value={p.unserved_penalty} unit="$" min={0} onChange={(x) => set('unserved_penalty', x ?? 0)} /></Box>}
              </Stack>
              <Stack spacing={2}>
                <TextField select size="small" label="Objective" value={p.objective} onChange={(e) => set('objective', e.target.value as RunParams['objective'])} helperText="Cost = fixed + distance + driver time">
                  <MenuItem value="cost">Minimise total cost</MenuItem><MenuItem value="distance">Minimise distance</MenuItem>
                </TextField>
                <TextField select size="small" label="Baseline for comparison" value={p.baseline_strategy} onChange={(e) => set('baseline_strategy', e.target.value as RunParams['baseline_strategy'])}
                  helperText="Sets how weak the “before” plan is - nearest neighbour is the conservative choice">
                  <MenuItem value="sequential">Legacy dispatch order (customers loaded in file order)</MenuItem><MenuItem value="nearest_neighbor">Greedy nearest neighbour</MenuItem>
                </TextField>
              </Stack>
            </Box>
          </Section>

          <Section title="Solver">
            <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 1.2fr' }, alignItems: 'start' }}>
              <TextField select size="small" label="First solution" value={p.first_solution} onChange={(e) => set('first_solution', e.target.value)}>
                {['path_cheapest_arc', 'savings', 'parallel_cheapest_insertion', 'local_cheapest_insertion', 'automatic'].map((x) => <MenuItem key={x} value={x}>{x.replace(/_/g, ' ')}</MenuItem>)}
              </TextField>
              <TextField select size="small" label="Metaheuristic" value={p.metaheuristic} onChange={(e) => set('metaheuristic', e.target.value)}>
                {['guided_local_search', 'tabu_search', 'simulated_annealing', 'automatic'].map((x) => <MenuItem key={x} value={x}>{x.replace(/_/g, ' ')}</MenuItem>)}
              </TextField>
              <Box sx={{ px: 1 }}>
                <Typography variant="body2" color="text.secondary">Search time: <b>{p.time_limit_s} s</b></Typography>
                <Slider value={p.time_limit_s} min={2} max={120} step={1} onChange={(_, v) => set('time_limit_s', v as number)} valueLabelDisplay="auto" />
              </Box>
            </Box>
          </Section>
        </Stack>

        <Stack spacing={2.5} sx={{ position: { xl: 'sticky' }, top: { xl: 88 } }}>
          <Section title="Run">
            <Stack spacing={2}>
              <TextField size="small" label="Run name" placeholder={`Run ${(dsLite?.runs ?? 0) + 1}`} value={name} onChange={(e) => setName(e.target.value)} />
              <Stack spacing={0.5} sx={{ fontSize: 14, color: 'text.secondary' }}>
                <div>Dataset: <b style={{ color: 'inherit' }}>{ds.name}</b></div>
                <div>{ds.counts.customer} customers · {ds.counts.depot} depots · demand {num(ds.total_demand)}</div>
                <div>Fleet: {cap?.vehicles} vehicles · fixed cost up to {money(p.vehicle_types.reduce((a, v) => a + v.count * v.fixed_cost, 0) * (p.depot_ids?.length ?? depots.length))}</div>
              </Stack>
              <Button size="large" variant="contained" startIcon={<PlayIcon />} disabled={start.isPending || !!running} onClick={() => start.mutate()}>
                {running ? 'Optimising…' : 'Run optimisation'}
              </Button>
              {start.error && <Alert severity="error">{(start.error as Error).message}</Alert>}
            </Stack>
          </Section>

          {run && (
            <Card sx={{ p: 2.5 }}>
              {running && <>
                <Typography variant="subtitle1">Solving…</Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>Building the legacy baseline, then searching for better routes (up to {p.time_limit_s} s). {elapsed}s elapsed.</Typography>
                <LinearProgress variant={elapsed > p.time_limit_s ? 'indeterminate' : 'determinate'} value={Math.min(100, (elapsed / p.time_limit_s) * 100)} sx={{ height: 8, borderRadius: 4 }} />
              </>}
              {run.status === 'failed' && <Alert severity="error"><b>Could not find a plan.</b><br />{run.error}</Alert>}
              {run.status === 'done' && run.summary && (
                <>
                  <Typography variant="subtitle1" sx={{ color: 'success.main' }}>Optimisation complete</Typography>
                  <Typography sx={{ fontSize: 34, fontWeight: 700, letterSpacing: '-0.02em' }}>{run.summary.comparison.cost_saved_pct ?? '–'}% cheaper</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>{money(run.summary.comparison.cost_saved)} saved · {num(run.summary.comparison.distance_saved_km, 0)} km less · {run.summary.after.vehicles_used} vehicles · {run.summary.after.late_stops} late</Typography>
                  <Stack direction="row" spacing={1}><Button variant="contained" component={Link} href="/dashboard">View dashboard</Button><Button variant="outlined" component={Link} href="/sensitivity">Sensitivity</Button></Stack>
                </>
              )}
            </Card>
          )}
        </Stack>
      </Box>
    </>
  );
}
