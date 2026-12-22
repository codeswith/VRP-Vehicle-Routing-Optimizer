'use client';
import { useMemo, useState } from 'react';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import Chip from '@mui/material/Chip';
import LinearProgress from '@mui/material/LinearProgress';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@/components/Stack';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import InfoIcon from '@mui/icons-material/InfoOutlined';
import RouteIcon from '@mui/icons-material/AltRoute';
import UploadIcon from '@mui/icons-material/UploadFileOutlined';
import TuneIcon from '@mui/icons-material/TuneOutlined';
import CompareBars from '@/components/CompareBars';
import RouteMap from '@/components/RouteMap';
import { EmptyState, PageHeader, Section, Stat } from '@/components/ui';
import { api } from '@/lib/api';
import { hours, money, num, pct } from '@/lib/format';
import { pointOf, planToMapRoutes } from '@/lib/routes';
import type { Dataset, Plan, Run } from '@/lib/types';
import { useInk, useInkMode } from '@/lib/useInk';
import { useWorkspace } from '@/lib/workspace';

type View = 'before' | 'after' | 'split';

export default function Dashboard() {
  const { datasetId, runId, run: runLite, datasets, loading } = useWorkspace();
  const ink = useInk(); const mode = useInkMode();
  const [view, setView] = useState<View>('split');
  const [sel, setSel] = useState<string | null>(null);

  const runQ = useQuery({ queryKey: ['run', runId], enabled: runId != null, queryFn: () => api<Run>(`/api/runs/${runId}`) });
  const dsQ = useQuery({ queryKey: ['dataset', datasetId], enabled: datasetId != null, queryFn: () => api<Dataset>(`/api/datasets/${datasetId}`) });
  const run = runQ.data; const ds = dsQ.data;

  const before = run?.baseline as Plan | undefined; const after = run?.optimized as Plan | undefined;
  const mrB = useMemo(() => (before ? planToMapRoutes(before.routes, ink.cat) : []), [before, ink.cat]);
  const mrA = useMemo(() => (after ? planToMapRoutes(after.routes, ink.cat) : []), [after, ink.cat]);
  const depots = useMemo(() => (ds?.locations ?? []).filter((l) => l.type === 'depot').map(pointOf), [ds]);
  const suppliers = useMemo(() => (ds?.locations ?? []).filter((l) => l.type === 'supplier').map(pointOf), [ds]);
  const unservedA = useMemo(() => {
    const byId = new Map((ds?.locations ?? []).map((l) => [l.id, l]));
    return (after?.totals.unserved ?? []).map((u) => byId.get(u.id)).filter(Boolean).map((l) => ({ ...pointOf(l!), demand: l!.demand }));
  }, [after, ds]);

  if (loading) return <Skeleton variant="rounded" height={500} />;
  if (!datasets.length) return <><PageHeader title="Dashboard" /><EmptyState icon={<UploadIcon />} title="Start by adding a supply chain" text="Upload a CSV of suppliers, depots and customers (with latitude/longitude), or load the Chicago sample." href="/data" cta="Go to Data & network" /></>;
  if (!runLite && !runQ.isLoading) return <><PageHeader title="Dashboard" /><EmptyState icon={<TuneIcon />} title="No optimisation yet" text="Choose your fleet and constraints, then run the optimiser to compare routes before and after." href="/optimize" cta="Set up an optimisation" /></>;
  if (!run || !ds) return <Skeleton variant="rounded" height={500} />;
  if (run.status === 'failed') return <><PageHeader title={run.name} /><Alert severity="error" action={<Button component={Link} href="/optimize" color="inherit">Adjust parameters</Button>}>{run.error}</Alert></>;
  if (!before || !after || !run.summary) return <><PageHeader title={run.name} /><LinearProgress /></>;

  const c = run.summary.comparison; const b = before.totals; const a = after.totals;
  const mapProps = { depots, suppliers, mode, surface: ink.surface, bad: ink.bad, depotColor: ink.depot, supplierColor: ink.supplier };
  const tableRoutes = view === 'before' ? before.routes : after.routes;
  const tableColors = view === 'before' ? mrB : mrA;
  const selFor = (id: string) => (sel && sel.startsWith(id) ? sel : null);

  return (
    <>
      <PageHeader title="Route dashboard"
        subtitle={<>{run.name} · {ds.name} · {a.customers_total} customers, {ds.counts.depot} depot{ds.counts.depot === 1 ? '' : 's'}</>}
        actions={<><Button component={Link} href="/supply-chain" variant="outlined">Supply chain graph</Button><Button component={Link} href="/optimize" variant="contained" startIcon={<RouteIcon />}>New optimisation</Button></>} />

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr 1fr', lg: '1.5fr repeat(4, 1fr)' }, mb: 2.5 }}>
        <Card sx={{ p: 2.75, gridColumn: { xs: '1 / -1', lg: 'auto' }, bgcolor: 'primary.main', color: '#fff', borderColor: 'transparent' }}>
          <Typography sx={{ opacity: 0.85 }} variant="body2">Cost saved vs legacy plan</Typography>
          <Typography sx={{ fontSize: 56, fontWeight: 700, letterSpacing: '-0.03em', lineHeight: 1.1, mt: 0.5 }}>{c.cost_saved_pct != null ? `${c.cost_saved_pct}%` : '—'}</Typography>
          <Typography sx={{ opacity: 0.9, mt: 0.5 }}>{money(c.cost_saved)} less · {money(b.cost)} → {money(a.cost)}</Typography>
        </Card>
        <Stat label="Distance" value={`${num(a.distance_km, 0)} km`} delta={`▼ ${num(c.distance_saved_km, 0)} km (${c.distance_saved_pct}%)`} deltaGood={c.distance_saved_km >= 0} hint={`was ${num(b.distance_km, 0)} km`} />
        <Stat label="Vehicles used" value={a.vehicles_used} delta={c.vehicles_saved ? `${c.vehicles_saved > 0 ? '▼' : '▲'} ${Math.abs(c.vehicles_saved)} ${c.vehicles_saved > 0 ? 'fewer' : 'more'} than before (${b.vehicles_used})` : `same as before`} deltaGood={c.vehicles_saved > 0 ? true : c.vehicles_saved < 0 ? false : null} hint={`${pct(a.avg_utilization)} avg. load factor`} />
        <Stat label="Late deliveries" value={a.late_stops} delta={b.late_stops ? `▼ from ${b.late_stops}` : 'none before either'} deltaGood={b.late_stops > a.late_stops ? true : null} hint={`${a.customers_served}/${a.customers_total} customers served`} />
        <Stat label="Route time" value={hours(a.duration_h * 60)} delta={`▼ ${num(c.duration_saved_h, 1)} h`} deltaGood={c.duration_saved_h >= 0} hint={`longest route ${num(a.longest_route_h, 1)} h`} />
      </Box>

      {a.unserved.length > 0 && <Alert severity="warning" sx={{ mb: 2.5 }}>{a.unserved.length} customer(s) could not be served within the constraints: {a.unserved.map((u) => u.id).join(', ')}. Shown as grey dots on the map.</Alert>}

      <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', xl: '1fr 440px' }, alignItems: 'start' }}>
        <Section title="Routes on the map" subtitle={view === 'split' ? 'Left: before · Right: after (maps move together)' : view === 'before' ? 'Legacy plan' : 'Optimised plan'}
          action={<ToggleButtonGroup exclusive size="small" value={view} onChange={(_, v) => v && setView(v)}>
            <ToggleButton value="before">Before</ToggleButton><ToggleButton value="after">After</ToggleButton><ToggleButton value="split">Side by side</ToggleButton>
          </ToggleButtonGroup>}>
          <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: view === 'split' ? { xs: '1fr', md: '1fr 1fr' } : '1fr' }}>
            {(view === 'before' || view === 'split') && (
              <Box sx={{ position: 'relative' }}>
                <Chip size="small" label={`Before · ${num(b.distance_km, 0)} km · ${b.vehicles_used} vehicles`} sx={{ position: 'absolute', zIndex: 2, left: 10, top: 10, bgcolor: 'background.paper', border: 1, borderColor: 'divider' }} />
                <RouteMap {...mapProps} routes={mrB} selected={selFor('before')} onSelect={setSel} height={view === 'split' ? 480 : 560} group={view === 'split' ? 'dash' : undefined} fitKey={`b${run.id}${view}`} />
              </Box>
            )}
            {(view === 'after' || view === 'split') && (
              <Box sx={{ position: 'relative' }}>
                <Chip size="small" color="primary" label={`After · ${num(a.distance_km, 0)} km · ${a.vehicles_used} vehicles`} sx={{ position: 'absolute', zIndex: 2, left: 10, top: 10 }} />
                <RouteMap {...mapProps} routes={mrA} unserved={unservedA} selected={selFor('after')} onSelect={setSel} height={view === 'split' ? 480 : 560} group={view === 'split' ? 'dash' : undefined} fitKey={`a${run.id}${view}`} />
              </Box>
            )}
          </Box>
          <Stack direction="row" spacing={2.5} sx={{ mt: 1.5, flexWrap: 'wrap', color: 'text.secondary', fontSize: 13 }}>
            <span>■ Depot</span><span>◆ Supplier</span><span>● Customer (coloured by route)</span><span style={{ color: ink.bad }}>◯ Late arrival</span>
            {mrA.length > 8 && <span>Routes beyond 8 repeat colours and are dashed - click a route to isolate it</span>}
          </Stack>
        </Section>

        <Stack spacing={2.5}>
          <Section title="Before vs after" action={<Tooltip title={run.params.baseline_strategy === 'sequential'
            ? 'Legacy plan: each customer goes to its preferred or nearest depot and vehicles are loaded in dispatch (file) order with no route sequencing.'
            : 'Legacy plan: each customer goes to its preferred or nearest depot and routes are built with greedy nearest-neighbour.'}><InfoIcon fontSize="small" color="action" /></Tooltip>}>
            <CompareBars before={b} after={a} />
          </Section>
        </Stack>
      </Box>

      <Section sx={{ mt: 2.5 }} title={view === 'before' ? 'Routes - before' : 'Routes - after'} subtitle="Click a row to isolate it on the map"
        action={sel && <Button size="small" onClick={() => setSel(null)}>Clear selection</Button>}>
        <Box sx={{ overflowX: 'auto' }}>
          <Table size="small">
            <TableHead><TableRow>
              <TableCell>Route</TableCell><TableCell>Depot</TableCell><TableCell align="right">Stops</TableCell><TableCell align="right">Distance</TableCell>
              <TableCell align="right">Duration</TableCell><TableCell>Load factor</TableCell><TableCell align="right">Late</TableCell><TableCell align="right">Cost</TableCell>
            </TableRow></TableHead>
            <TableBody>
              {tableRoutes.map((r, i) => (
                <TableRow key={r.id} hover selected={sel === r.id} onClick={() => setSel(sel === r.id ? null : r.id)} sx={{ cursor: 'pointer' }}>
                  <TableCell><Stack direction="row" spacing={1} alignItems="center">
                    <Box sx={{ width: 14, height: 14, borderRadius: '50%', bgcolor: tableColors[i]?.color, border: tableColors[i]?.dash ? '2px dashed' : 0, borderColor: ink.surface }} />
                    <b>{tableColors[i]?.label}</b><Typography variant="caption" color="text.secondary">{r.vehicle_type}</Typography></Stack></TableCell>
                  <TableCell>{r.depot_name}</TableCell>
                  <TableCell align="right">{r.n_stops}</TableCell>
                  <TableCell align="right">{num(r.distance_km, 1)} km</TableCell>
                  <TableCell align="right">{hours(r.duration_min)}</TableCell>
                  <TableCell sx={{ minWidth: 210 }}>
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Box sx={{ flex: 1, height: 8, borderRadius: 4, bgcolor: 'action.hover', overflow: 'hidden' }}>
                        <Box sx={{ width: `${Math.min(100, r.utilization * 100)}%`, height: '100%', bgcolor: r.overload ? ink.bad : ink.after }} />
                      </Box>
                      <Typography variant="body2" sx={{ width: 74, fontVariantNumeric: 'tabular-nums' }}>{r.load}/{r.capacity}</Typography>
                    </Stack>
                  </TableCell>
                  <TableCell align="right" sx={{ color: r.late_stops ? 'error.main' : 'text.secondary', fontWeight: r.late_stops ? 700 : 400 }}>{r.late_stops || '–'}</TableCell>
                  <TableCell align="right">{money(r.cost)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Box>
      </Section>
    </>
  );
}
