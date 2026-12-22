'use client';
import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import LinearProgress from '@mui/material/LinearProgress';
import MenuItem from '@mui/material/MenuItem';
import Skeleton from '@mui/material/Skeleton';
import Slider from '@mui/material/Slider';
import Stack from '@/components/Stack';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import TextField from '@mui/material/TextField';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import LightbulbIcon from '@mui/icons-material/LightbulbOutlined';
import PlayIcon from '@mui/icons-material/PlayArrowRounded';
import PsychologyIcon from '@mui/icons-material/PsychologyAltOutlined';
import TuneIcon from '@mui/icons-material/TuneOutlined';
import QueryStatsIcon from '@mui/icons-material/QueryStatsOutlined';
import { METRICS, SmallMultiples, Tornado, type Metric } from '@/components/SensCharts';
import { EmptyState, PageHeader, Section, Stat } from '@/components/ui';
import { api } from '@/lib/api';
import { money, num } from '@/lib/format';
import type { SensJob } from '@/lib/types';
import { useWorkspace } from '@/lib/workspace';

const PARAMS: Record<string, string> = {
  capacity: 'Vehicle capacity', demand: 'Customer demand', fleet_size: 'Fleet size per depot', speed: 'Average speed',
  cost_per_km: 'Cost per km', fixed_cost: 'Fixed cost per vehicle', service_time: 'Service time', tw_width: 'Time-window width', max_duration: 'Max route duration',
};
const LEVELS = [-30, -20, -10, -5, 5, 10, 20, 30];

export default function SensitivityPage() {
  const qc = useQueryClient();
  const { run, runId, datasets, loading } = useWorkspace();
  const [params, setParams] = useState<string[]>(Object.keys(PARAMS));
  const [levels, setLevels] = useState<number[]>([-20, -10, 10, 20]);
  const [tl, setTl] = useState(5);
  const [metric, setMetric] = useState<Metric>('effective_cost');
  const [view, setView] = useState<'charts' | 'table'>('charts');
  const [jobId, setJobId] = useState<number | null>(null);

  const jobs = useQuery({ queryKey: ['sens-jobs', runId], enabled: runId != null, queryFn: () => api<SensJob[]>(`/api/runs/${runId}/sensitivity`) });
  useEffect(() => { setJobId(jobs.data?.[0]?.id ?? null); }, [runId, jobs.data?.length]); // eslint-disable-line react-hooks/exhaustive-deps
  const job = useQuery({ queryKey: ['sens', jobId], enabled: jobId != null, queryFn: () => api<SensJob>(`/api/sensitivity/${jobId}`),
    refetchInterval: (q) => (q.state.data && (q.state.data.status === 'done' || q.state.data.status === 'failed') ? false : 1500) });
  const j = job.data; const res = j?.results ?? null;
  useEffect(() => { if (j?.status === 'done') qc.invalidateQueries({ queryKey: ['sens-jobs', runId] }); }, [j?.status]); // eslint-disable-line react-hooks/exhaustive-deps

  const start = useMutation({
    mutationFn: () => api<SensJob>(`/api/runs/${runId}/sensitivity`, { method: 'POST', json: { parameters: params, levels_pct: levels, time_limit_s: tl } }),
    onSuccess: (x) => { setJobId(x.id); qc.setQueryData(['sens', x.id], x); qc.invalidateQueries({ queryKey: ['sens-jobs', runId] }); },
  });
  const nSolves = 1 + params.length * levels.length;
  const estMin = Math.max(0.2, (nSolves * tl) / 3 / 60);
  const running = j && (j.status === 'queued' || j.status === 'running');
  const toggle = <T,>(arr: T[], v: T) => (arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v]);
  const rows = useMemo(() => (res ? res.parameters.flatMap((p) => p.points.map((pt) => ({ p, pt }))) : []), [res]);

  if (loading) return <Skeleton variant="rounded" height={400} />;
  if (!datasets.length || !run) return <><PageHeader title="Sensitivity analysis" /><EmptyState icon={<TuneIcon />} title="Solve a routing problem first" text="Sensitivity analysis re-solves your optimised plan under changed assumptions, so it needs a finished optimisation run." href="/optimize" cta="Optimise" /></>;
  if (run.status !== 'done') return <><PageHeader title="Sensitivity analysis" /><Alert severity="info">Select a finished run in the header to analyse.</Alert></>;

  const ask = `Explain the sensitivity analysis findings for run ${run.id}: which inputs matter most, where the plan breaks, and what I should do about it.`;
  return (
    <>
      <PageHeader title="Sensitivity analysis" subtitle={<>How robust is <b>{run.name}</b>? Each scenario scales one input and re-solves the whole routing problem, so you see real re-planned costs - not a linear guess.</>}
        actions={res && <Button component={Link} href={`/studio?q=${encodeURIComponent(ask)}`} startIcon={<PsychologyIcon />} variant="outlined">Ask AI Studio</Button>} />

      <Section title="Scenarios" sx={{ mb: 2.5 }}>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>Inputs to vary</Typography>
        <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1, mb: 2.5 }}>
          {Object.entries(PARAMS).map(([k, l]) => <Chip key={k} label={l} clickable color={params.includes(k) ? 'primary' : 'default'} variant={params.includes(k) ? 'filled' : 'outlined'} onClick={() => setParams(toggle(params, k))} />)}
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>Change each input by</Typography>
        <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1, mb: 2.5 }}>
          {LEVELS.map((l) => <Chip key={l} label={`${l > 0 ? '+' : '−'}${Math.abs(l)}%`} clickable color={levels.includes(l) ? 'primary' : 'default'} variant={levels.includes(l) ? 'filled' : 'outlined'} onClick={() => setLevels(toggle(levels, l).sort((a, b) => a - b))} />)}
        </Stack>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={3} alignItems={{ md: 'center' }}>
          <Box sx={{ width: { xs: '100%', md: 320 }, px: 1 }}>
            <Typography variant="body2" color="text.secondary">Solver time per scenario: <b>{tl} s</b></Typography>
            <Slider value={tl} min={2} max={30} onChange={(_, v) => setTl(v as number)} valueLabelDisplay="auto" />
          </Box>
          <Typography variant="body2" color="text.secondary" sx={{ flex: 1 }}>{nSolves} solves (incl. today's baseline) · about {estMin < 1 ? 'under a minute' : `${Math.ceil(estMin)} min`} with parallel solving. Unserved customers are allowed and penalised so stressed scenarios still report numbers.</Typography>
          <Button size="large" variant="contained" startIcon={<PlayIcon />} disabled={!params.length || !levels.length || start.isPending || !!running} onClick={() => start.mutate()}>Run analysis</Button>
        </Stack>
        {start.error && <Alert severity="error" sx={{ mt: 2 }}>{(start.error as Error).message}</Alert>}
        {(jobs.data?.length ?? 0) > 1 && (
          <TextField select size="small" label="Earlier analyses" value={jobId ?? ''} onChange={(e) => setJobId(Number(e.target.value))} sx={{ mt: 2, minWidth: 260 }}>
            {jobs.data!.map((x) => <MenuItem key={x.id} value={x.id}>#{x.id} · {x.config.parameters.length} inputs × {x.config.levels_pct.length} levels · {x.status}</MenuItem>)}
          </TextField>
        )}
      </Section>

      {running && <Section sx={{ mb: 2.5 }}><Typography variant="subtitle1">Re-solving scenarios… {Math.round((j!.progress ?? 0) * 100)}%</Typography><LinearProgress variant="determinate" value={(j!.progress ?? 0) * 100} sx={{ mt: 1.5, height: 8, borderRadius: 4 }} /></Section>}
      {j?.status === 'failed' && <Alert severity="error" sx={{ mb: 2.5 }}>{j.error}</Alert>}
      {!j && !start.isPending && <EmptyState icon={<QueryStatsIcon />} title="No analysis yet" text="Pick the inputs and levels above, then run the analysis to see which assumptions drive your cost and where the plan breaks." />}

      {res && (
        <>
          <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr 1fr', md: 'repeat(4, 1fr)' }, mb: 2.5 }}>
            <Stat label="Baseline cost (re-solved)" value={money(res.baseline.effective_cost)} hint={`${res.solves} scenarios solved`} />
            <Stat label="Most sensitive input" value={res.parameters[0]?.label ?? '–'} hint={res.parameters[0] ? `${res.parameters[0].swing_pct}% cost swing` : undefined} />
            <Stat label="Vehicles in baseline" value={res.baseline.vehicles} hint={`${num(res.baseline.distance_km, 0)} km`} />
            <Stat label="Breaking points found" value={res.parameters.filter((p) => p.points.some((x) => (x.unserved ?? 0) > (res.baseline.unserved ?? 0))).length} hint="inputs that leave customers unserved" />
          </Box>

          <Section title="What the analysis says" sx={{ mb: 2.5 }}>
            <Stack spacing={1.25}>
              {res.insights.map((t, i) => (
                <Stack key={i} direction="row" spacing={1.25} alignItems="flex-start"><LightbulbIcon sx={{ fontSize: 20, mt: 0.2, color: 'warning.main' }} /><Typography>{t}</Typography></Stack>
              ))}
            </Stack>
          </Section>

          <Section title="Results" action={<Stack direction="row" spacing={1.5}>
            <TextField select size="small" value={metric} onChange={(e) => setMetric(e.target.value as Metric)} sx={{ minWidth: 250 }} label="Measure">
              {METRICS.map((m) => <MenuItem key={m.key} value={m.key}>{m.label}</MenuItem>)}</TextField>
            <ToggleButtonGroup exclusive size="small" value={view} onChange={(_, v) => v && setView(v)}><ToggleButton value="charts">Charts</ToggleButton><ToggleButton value="table">Table</ToggleButton></ToggleButtonGroup>
          </Stack>}>
            {view === 'charts' ? (
              <Stack spacing={4}>
                <Box><Typography variant="subtitle2" sx={{ mb: 1 }}>Impact ranking <Typography component="span" variant="body2" color="text.secondary">- blue: improves, red: worsens, vs today's plan</Typography></Typography><Tornado res={res} metric={metric} /></Box>
                <Box><Typography variant="subtitle2" sx={{ mb: 1 }}>Response curves <Typography component="span" variant="body2" color="text.secondary">- same scale in every panel; <span style={{ color: '#ec4647' }}>red ring</span> = customers left unserved</Typography></Typography><SmallMultiples res={res} metric={metric} /></Box>
              </Stack>
            ) : (
              <Box sx={{ overflowX: 'auto' }}>
                <Table size="small">
                  <TableHead><TableRow><TableCell>Input</TableCell><TableCell align="right">Change</TableCell><TableCell align="right">Value</TableCell><TableCell align="right">Total cost</TableCell><TableCell align="right">Distance</TableCell><TableCell align="right">Vehicles</TableCell><TableCell align="right">Unserved</TableCell><TableCell align="right">Late</TableCell></TableRow></TableHead>
                  <TableBody>
                    {rows.map(({ p, pt }) => (
                      <TableRow key={`${p.key}${pt.pct}`} hover>
                        <TableCell>{p.label}</TableCell><TableCell align="right">{pt.pct > 0 ? '+' : '−'}{Math.abs(pt.pct)}%</TableCell>
                        <TableCell align="right">{pt.value != null ? num(pt.value, 1) : '–'} {p.unit}</TableCell>
                        {pt.status === 'ok' ? <>
                          <TableCell align="right">{money(pt.effective_cost)}</TableCell><TableCell align="right">{num(pt.distance_km, 0)} km</TableCell><TableCell align="right">{pt.vehicles}</TableCell>
                          <TableCell align="right" sx={{ color: (pt.unserved ?? 0) > 0 ? 'error.main' : undefined, fontWeight: (pt.unserved ?? 0) > 0 ? 700 : 400 }}>{pt.unserved}</TableCell><TableCell align="right">{pt.late_stops}</TableCell></>
                          : <TableCell colSpan={5} sx={{ color: 'error.main' }}>{pt.status}{pt.error ? `: ${pt.error}` : ''}</TableCell>}
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </Box>
            )}
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 2 }}>{res.note}</Typography>
          </Section>
        </>
      )}
    </>
  );
}
