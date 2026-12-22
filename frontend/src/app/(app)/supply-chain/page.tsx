'use client';
import { useMemo, useState } from 'react';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import IconButton from '@mui/material/IconButton';
import Skeleton from '@mui/material/Skeleton';
import Stack from '@/components/Stack';
import Tab from '@mui/material/Tab';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableHead from '@mui/material/TableHead';
import TableRow from '@mui/material/TableRow';
import Tabs from '@mui/material/Tabs';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import CopyIcon from '@mui/icons-material/ContentCopy';
import OpenIcon from '@mui/icons-material/OpenInNew';
import TuneIcon from '@mui/icons-material/TuneOutlined';
import HubIcon from '@mui/icons-material/HubOutlined';
import NetworkLanes from '@/components/NetworkLanes';
import RouteMap from '@/components/RouteMap';
import { EmptyState, PageHeader, Section } from '@/components/ui';
import { api } from '@/lib/api';
import { num } from '@/lib/format';
import { graphToMapRoutes, pointOf } from '@/lib/routes';
import { routeColor } from '@/lib/palette';
import type { Dataset, DepotStat, GraphRoute, RunGraph } from '@/lib/types';
import { useInk, useInkMode } from '@/lib/useInk';
import { useWorkspace } from '@/lib/workspace';

const CYPHER = [
  { t: 'Which depot serves each customer after optimisation?', q: 'MATCH (r:Route {scenario:"after"})-[:STARTS_AT]->(d:Depot)\nMATCH (r)-[s:STOPS_AT]->(c:Customer)\nRETURN d.name AS depot, r.label AS route, s.seq AS stop, c.name AS customer\nORDER BY depot, route, stop' },
  { t: 'Customers whose depot changed between before and after', q: 'MATCH (:Route {scenario:"before"})-[:STARTS_AT]->(d1:Depot), (r1:Route {scenario:"before"})-[:STOPS_AT]->(c:Customer)\nMATCH (r2:Route {scenario:"after"})-[:STOPS_AT]->(c), (r2)-[:STARTS_AT]->(d2:Depot)\nWHERE r1.run_id = r2.run_id AND (r1)-[:STARTS_AT]->(d1) AND d1 <> d2\nRETURN c.name, d1.name AS before, d2.name AS after' },
  { t: 'Supplier → depot → customer reach', q: 'MATCH (s:Supplier)-[:SUPPLIES]->(d:Depot)<-[:STARTS_AT]-(r:Route {scenario:"after"})-[:STOPS_AT]->(c:Customer)\nRETURN s.name AS supplier, d.name AS depot, count(DISTINCT c) AS customers' },
];

function Scenario({ title, color, routes, depots, suppliers, links, sel, setSel, cat }: {
  title: string; color: string; routes: GraphRoute[]; depots: ReturnType<typeof useDepotsSuppliers>['depots']; suppliers: ReturnType<typeof useDepotsSuppliers>['suppliers'];
  links: RunGraph['supply_links']; sel: string | null; setSel: (s: string | null) => void; cat: string[];
}) {
  const km = routes.reduce((a, r) => a + r.distance_km, 0);
  return (
    <Box>
      <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 1 }}>
        <Box sx={{ width: 12, height: 12, borderRadius: 0.5, bgcolor: color }} />
        <Typography variant="subtitle1">{title}</Typography>
        <Typography variant="body2" color="text.secondary">{routes.length} routes · {num(km, 0)} km</Typography>
      </Stack>
      <NetworkLanes routes={routes} depots={depots} suppliers={suppliers} links={links} selected={sel && sel.startsWith(title.toLowerCase()) ? sel : null}
        onSelect={setSel} colorOf={(i) => routeColor(cat, i - 1)} />
    </Box>
  );
}

function useDepotsSuppliers(ds?: Dataset) {
  return useMemo(() => ({ depots: (ds?.locations ?? []).filter((l) => l.type === 'depot'), suppliers: (ds?.locations ?? []).filter((l) => l.type === 'supplier') }), [ds]);
}

export default function SupplyChainPage() {
  const { runId, datasetId, run: runLite, datasets, loading } = useWorkspace();
  const ink = useInk(); const mode = useInkMode();
  const [view, setView] = useState<'before' | 'after' | 'split'>('split');
  const [tab, setTab] = useState(0);
  const [sel, setSel] = useState<string | null>(null);
  const graphQ = useQuery({ queryKey: ['graph', runId], enabled: runId != null, queryFn: () => api<RunGraph>(`/api/runs/${runId}/graph`) });
  const dsQ = useQuery({ queryKey: ['dataset', datasetId], enabled: datasetId != null, queryFn: () => api<Dataset>(`/api/datasets/${datasetId}`) });
  const g = graphQ.data; const ds = dsQ.data;
  const { depots, suppliers } = useDepotsSuppliers(ds);
  const mapDepots = useMemo(() => depots.map(pointOf), [depots]);
  const mapSup = useMemo(() => suppliers.map(pointOf), [suppliers]);
  const mrB = useMemo(() => (g ? graphToMapRoutes(g.before.routes, depots, ink.cat) : []), [g, depots, ink.cat]);
  const mrA = useMemo(() => (g ? graphToMapRoutes(g.after.routes, depots, ink.cat) : []), [g, depots, ink.cat]);
  const mapLinks = useMemo(() => {
    const byId = new Map((ds?.locations ?? []).map((l) => [l.id, l]));
    return (g?.supply_links ?? []).flatMap((k) => { const a = byId.get(k.source), b = byId.get(k.target); return a && b ? [{ coords: [[a.lon, a.lat], [b.lon, b.lat]] as [number, number][] }] : []; });
  }, [g, ds]);

  if (loading) return <Skeleton variant="rounded" height={420} />;
  if (!datasets.length) return <><PageHeader title="Supply chain graph" /><EmptyState icon={<HubIcon />} title="No supply chain yet" text="Upload a CSV with suppliers, depots and customers to build the graph." href="/data" cta="Upload data" /></>;
  if (!runLite) return <><PageHeader title="Supply chain graph" /><EmptyState icon={<TuneIcon />} title="Run an optimisation to compare" text="The before and after graphs are created when a run completes." href="/optimize" cta="Optimise" /></>;
  if (!g || !ds) return <Skeleton variant="rounded" height={420} />;

  const copy = (t: string) => navigator.clipboard?.writeText(t);
  const mapProps = { depots: mapDepots, suppliers: mapSup, links: mapLinks, fitSuppliers: false, mode, surface: ink.surface, bad: ink.bad, depotColor: ink.depot, supplierColor: ink.supplier };
  const stat = (arr: DepotStat[], id: string) => arr.find((x) => x.depot_id === id);

  return (
    <>
      <PageHeader title="Supply chain graph"
        subtitle={<>Suppliers → depots → customers, as stored in Neo4j. Compare how the same demand is served before and after optimisation.</>}
        actions={<>
          <Chip color={g.source === 'neo4j' ? 'success' : 'warning'} variant="outlined" label={g.source === 'neo4j' ? 'Read from Neo4j' : 'Neo4j offline · showing stored run data'} />
          <Button endIcon={<OpenIcon />} href="http://localhost:7474" target="_blank" rel="noreferrer">Neo4j Browser</Button>
        </>} />

      <Section sx={{ mb: 2.5 }} title={`${runLite.name} · ${ds.name}`}
        action={<ToggleButtonGroup exclusive size="small" value={view} onChange={(_, v) => v && setView(v)}>
          <ToggleButton value="before">Before</ToggleButton><ToggleButton value="after">After</ToggleButton><ToggleButton value="split">Compare</ToggleButton></ToggleButtonGroup>}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2, borderBottom: 1, borderColor: 'divider' }}>
          <Tab label="Network diagram" /><Tab label="Geographic map" />
        </Tabs>
        {tab === 0 ? (
          <Stack spacing={3}>
            {(view === 'before' || view === 'split') && <Scenario title="Before" color={ink.before} routes={g.before.routes} depots={depots} suppliers={suppliers} links={g.supply_links} sel={sel} setSel={(s) => setSel(s)} cat={ink.cat} />}
            {(view === 'after' || view === 'split') && <Scenario title="After" color={ink.after} routes={g.after.routes} depots={depots} suppliers={suppliers} links={g.supply_links} sel={sel} setSel={(s) => setSel(s)} cat={ink.cat} />}
            <Typography variant="caption" color="text.secondary">Each lane is one vehicle route, drawn in delivery order. Red rings mark late arrivals. Click a lane to highlight it; hover a node for details.</Typography>
          </Stack>
        ) : (
          <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: view === 'split' ? { xs: '1fr', md: '1fr 1fr' } : '1fr' }}>
            {(view === 'before' || view === 'split') && <Box><Typography variant="subtitle2" sx={{ mb: 0.5 }}>Before</Typography><RouteMap {...mapProps} routes={mrB} height={520} group={view === 'split' ? 'sc' : undefined} fitKey={`scb${runId}${view}`} /></Box>}
            {(view === 'after' || view === 'split') && <Box><Typography variant="subtitle2" sx={{ mb: 0.5 }}>After</Typography><RouteMap {...mapProps} routes={mrA} height={520} group={view === 'split' ? 'sc' : undefined} fitKey={`sca${runId}${view}`} /></Box>}
          </Box>
        )}
      </Section>

      <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', xl: '1.2fr 1fr' }, alignItems: 'start' }}>
        <Section title="Depot workload" subtitle="Aggregated in Neo4j with Cypher - how the optimiser rebalanced the network">
          <Box sx={{ overflowX: 'auto' }}>
            <Table size="small">
              <TableHead><TableRow><TableCell>Depot</TableCell><TableCell align="right">Routes</TableCell><TableCell align="right">Customers</TableCell><TableCell align="right">Demand</TableCell><TableCell align="right">Distance (km)</TableCell></TableRow></TableHead>
              <TableBody>
                {depots.map((d) => { const b = stat(g.before.depots, d.id), a = stat(g.after.depots, d.id);
                  const cell = (x?: number, y?: number, dg = 0) => <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}><span style={{ color: ink.muted }}>{num(x ?? 0, dg)}</span> → <b>{num(y ?? 0, dg)}</b></TableCell>;
                  return <TableRow key={d.id}><TableCell><b>{d.id}</b> · {d.name}</TableCell>{cell(b?.routes, a?.routes)}{cell(b?.customers, a?.customers)}{cell(b?.demand, a?.demand)}{cell(b?.distance_km, a?.distance_km, 0)}</TableRow>; })}
              </TableBody>
            </Table>
          </Box>
          {g.supply_links.length > 0 && <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>Upstream: {g.supply_links.map((l) => `${l.source} → ${l.target} (${num(l.km, 0)} km)`).join(' · ')}</Typography>}
        </Section>

        <Section title="Explore it yourself" subtitle="Paste these into the Neo4j Browser (neo4j / vrp-neo4j-pass)">
          <Stack spacing={1.5}>
            {CYPHER.map((c) => (
              <Box key={c.t}>
                <Stack direction="row" justifyContent="space-between" alignItems="center"><Typography variant="body2" sx={{ fontWeight: 600 }}>{c.t}</Typography>
                  <Tooltip title="Copy"><IconButton size="small" onClick={() => copy(c.q)} aria-label="Copy query"><CopyIcon fontSize="small" /></IconButton></Tooltip></Stack>
                <Box component="pre" sx={{ m: 0, mt: 0.5, p: 1.25, borderRadius: 1.5, bgcolor: 'action.hover', fontSize: 12, overflowX: 'auto', fontFamily: 'ui-monospace, Consolas, monospace' }}>{c.q}</Box>
              </Box>
            ))}
          </Stack>
        </Section>
      </Box>
      <Alert severity="info" variant="outlined" sx={{ mt: 2.5 }}>Ask AI Studio things like “Which customers moved to a different depot?” - graph facts are retrieved live. <Link href="/studio">Open AI Studio</Link></Alert>
    </>
  );
}
