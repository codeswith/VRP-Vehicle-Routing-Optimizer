'use client';
import { useCallback, useMemo, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import Chip from '@mui/material/Chip';
import Dialog from '@mui/material/Dialog';
import DialogActions from '@mui/material/DialogActions';
import DialogContent from '@mui/material/DialogContent';
import DialogTitle from '@mui/material/DialogTitle';
import IconButton from '@mui/material/IconButton';
import LinearProgress from '@mui/material/LinearProgress';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Stack from '@/components/Stack';
import Table from '@mui/material/Table';
import TableBody from '@mui/material/TableBody';
import TableCell from '@mui/material/TableCell';
import TableHead from '@mui/material/TableHead';
import TablePagination from '@mui/material/TablePagination';
import TableRow from '@mui/material/TableRow';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import CloudUploadIcon from '@mui/icons-material/CloudUploadOutlined';
import DeleteIcon from '@mui/icons-material/DeleteOutlined';
import DownloadIcon from '@mui/icons-material/FileDownloadOutlined';
import RouteMap from '@/components/RouteMap';
import { PageHeader, Section } from '@/components/ui';
import { API_URL, ApiError, api } from '@/lib/api';
import { ago, hhmm, num } from '@/lib/format';
import { pointOf } from '@/lib/routes';
import type { Dataset } from '@/lib/types';
import { useInk, useInkMode } from '@/lib/useInk';
import { useWorkspace } from '@/lib/workspace';

interface Problem { row: number; message: string }

export default function DataPage() {
  const qc = useQueryClient();
  const { datasets, datasetId, setDatasetId } = useWorkspace();
  const ink = useInk(); const mode = useInkMode();
  const fileRef = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [name, setName] = useState('');
  const [problems, setProblems] = useState<{ message: string; errors: Problem[]; total: number } | null>(null);
  const [warn, setWarn] = useState<string[]>([]);
  const [page, setPage] = useState(0);
  const [del, setDel] = useState<Dataset | null>(null);

  const samples = useQuery({ queryKey: ['samples'], queryFn: () => api<{ key: string; file: string; rows: number }[]>('/api/datasets/samples') });
  const detail = useQuery({ queryKey: ['dataset', datasetId], enabled: datasetId != null, queryFn: () => api<Dataset>(`/api/datasets/${datasetId}`) });

  const onCreated = useCallback((d: Dataset) => {
    qc.invalidateQueries({ queryKey: ['datasets'] });
    qc.setQueryData(['dataset', d.id], d);
    setDatasetId(d.id); setProblems(null); setName(''); setWarn(d.warnings ?? []); setPage(0);
  }, [qc, setDatasetId]);
  const onError = (e: unknown) => {
    if (e instanceof ApiError && e.detail && typeof e.detail === 'object') {
      const d = e.detail as { message: string; errors?: Problem[]; total_errors?: number };
      setProblems({ message: d.message ?? e.message, errors: d.errors ?? [], total: d.total_errors ?? d.errors?.length ?? 0 });
    } else setProblems({ message: e instanceof Error ? e.message : 'Upload failed', errors: [], total: 0 });
  };
  const upload = useMutation({
    mutationFn: (file: File) => { const f = new FormData(); f.append('file', file); f.append('name', name || file.name.replace(/\.[^.]+$/, '')); return api<Dataset>('/api/datasets', { method: 'POST', form: f }); },
    onSuccess: onCreated, onError,
  });
  const sample = useMutation({ mutationFn: (key: string) => api<Dataset>(`/api/datasets/sample/${key}`, { method: 'POST' }), onSuccess: onCreated, onError });
  const remove = useMutation({
    mutationFn: (id: number) => api<void>(`/api/datasets/${id}`, { method: 'DELETE' }),
    onSuccess: () => { setDel(null); qc.invalidateQueries({ queryKey: ['datasets'] }); qc.invalidateQueries({ queryKey: ['runs'] }); },
  });

  const d = detail.data; const locs = d?.locations ?? [];
  const depots = useMemo(() => locs.filter((l) => l.type === 'depot').map(pointOf), [locs]);
  const suppliers = useMemo(() => locs.filter((l) => l.type === 'supplier').map(pointOf), [locs]);
  const customers = useMemo(() => locs.filter((l) => l.type === 'customer').map((l) => ({ ...pointOf(l), demand: l.demand })), [locs]);
  const links = useMemo(() => {
    const byId = new Map(locs.map((l) => [l.id, l]));
    return (d?.supply_links ?? []).flatMap((k) => { const a = byId.get(k.source), b = byId.get(k.target); return a && b ? [{ coords: [[a.lon, a.lat], [b.lon, b.lat]] as [number, number][] }] : []; });
  }, [locs, d]);
  const busy = upload.isPending || sample.isPending;
  const pick = (f?: File | null) => { if (f) { setProblems(null); upload.mutate(f); } };

  return (
    <>
      <PageHeader title="Data & network" subtitle="Upload locations to build the supply chain: suppliers feed depots, depots deliver to customers. Everything is mirrored into the Neo4j graph." />
      <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', lg: '1.2fr 1fr' }, alignItems: 'start' }}>
        <Section title="Upload locations (CSV)">
          <input ref={fileRef} type="file" accept=".csv,text/csv" hidden onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ''; }} />
          <Box onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]); }}
            onClick={() => fileRef.current?.click()} role="button" tabIndex={0} onKeyDown={(e) => e.key === 'Enter' && fileRef.current?.click()}
            sx={{ border: 2, borderStyle: 'dashed', borderColor: drag ? 'primary.main' : 'divider', borderRadius: 3, p: 4.5, textAlign: 'center', cursor: 'pointer',
              bgcolor: drag ? 'action.hover' : 'transparent', transition: 'all .15s', '&:hover': { borderColor: 'primary.main', bgcolor: 'action.hover' } }}>
            <CloudUploadIcon sx={{ fontSize: 40, color: 'primary.main' }} />
            <Typography sx={{ fontWeight: 600, mt: 1 }}>Drop a CSV here or click to browse</Typography>
            <Typography variant="body2" color="text.secondary">Required: <code>lat</code>, <code>lon</code>. Recommended: id, name, type, demand, tw_start, tw_end, service_min, parent</Typography>
          </Box>
          {busy && <LinearProgress sx={{ mt: 2 }} />}
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mt: 2 }} alignItems={{ sm: 'center' }}>
            <TextField size="small" label="Dataset name (optional)" value={name} onChange={(e) => setName(e.target.value)} sx={{ flex: 1 }} />
            <Button startIcon={<DownloadIcon />} href={`${API_URL}/api/datasets/template`} component="a" download>Template</Button>
          </Stack>
          {problems && (
            <Alert severity="error" sx={{ mt: 2 }}>
              <b>{problems.message}</b>
              {problems.errors.length > 0 && <Box component="ul" sx={{ m: 0, mt: 0.5, pl: 2.5 }}>{problems.errors.slice(0, 8).map((p, i) => <li key={i}>{p.row ? `Row ${p.row}: ` : ''}{p.message}</li>)}</Box>}
              {problems.total > 8 && <div>…and {problems.total - 8} more.</div>}
            </Alert>
          )}
          {warn.map((w) => <Alert key={w} severity="info" sx={{ mt: 2 }}>{w}</Alert>)}
          <Typography variant="overline" color="text.secondary" sx={{ display: 'block', mt: 3 }}>Or try a sample</Typography>
          <Stack direction="row" spacing={1.5} sx={{ mt: 0.5, flexWrap: 'wrap' }}>
            {(samples.data ?? []).map((s) => (
              <Button key={s.key} variant="outlined" disabled={busy} onClick={() => sample.mutate(s.key)}>
                {s.key.replace(/_/g, ' ')} <Chip size="small" label={`${s.rows} rows`} sx={{ ml: 1 }} />
              </Button>
            ))}
          </Stack>
          <Box sx={{ mt: 3, p: 2, borderRadius: 2, bgcolor: 'action.hover', fontSize: 13.5, color: 'text.secondary' }}>
            <b>Supply chain tiers.</b> Use <code>type</code> = <code>supplier</code> / <code>depot</code> / <code>customer</code>. A depot's <code>parent</code> names its supplier; a customer's <code>parent</code> names a preferred depot (used by the legacy baseline).
            Times are <code>HH:MM</code>; without a type column the first row is the depot.
          </Box>
        </Section>

        <Section title="Your datasets" subtitle="Select one to preview and optimise">
          {datasets.length === 0 ? <Typography color="text.secondary">Nothing yet - upload a file or load a sample.</Typography> : (
            <List disablePadding>
              {datasets.map((x) => (
                <ListItemButton key={x.id} selected={x.id === datasetId} onClick={() => { setDatasetId(x.id); setPage(0); }} sx={{ borderRadius: 2, mb: 0.5 }}>
                  <ListItemText primary={x.name} slotProps={{ primary: { sx: { fontWeight: 600 } } }}
                    secondary={`${x.counts.supplier} suppliers · ${x.counts.depot} depots · ${x.counts.customer} customers · demand ${num(x.total_demand)} · ${ago(x.created_at)}`} />
                  <IconButton aria-label={`Delete ${x.name}`} onClick={(e) => { e.stopPropagation(); setDel(x); }}><DeleteIcon /></IconButton>
                </ListItemButton>
              ))}
            </List>
          )}
        </Section>
      </Box>

      {d && (
        <Box sx={{ mt: 2.5, display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', xl: '1fr 1fr' } }}>
          <Section title={`Network preview · ${d.name}`}
            subtitle={<>Dashed purple lines are supplier → depot links ({d.graph_source === 'neo4j' ? 'read from Neo4j' : 'Neo4j offline - computed locally'})</>}>
            <RouteMap routes={[]} depots={depots} suppliers={suppliers} customers={customers} links={links} fitSuppliers mode={mode} surface={ink.surface} bad={ink.bad}
              depotColor={ink.depot} supplierColor={ink.supplier} height={440} fitKey={`ds${d.id}`} />
          </Section>
          <Section title={`Locations (${locs.length})`}>
            <Box sx={{ overflowX: 'auto' }}>
              <Table size="small">
                <TableHead><TableRow><TableCell>ID</TableCell><TableCell>Name</TableCell><TableCell>Type</TableCell><TableCell align="right">Demand</TableCell><TableCell>Window</TableCell><TableCell align="right">Lat / Lon</TableCell></TableRow></TableHead>
                <TableBody>
                  {locs.slice(page * 8, page * 8 + 8).map((l) => (
                    <TableRow key={l.id} hover>
                      <TableCell><b>{l.id}</b></TableCell><TableCell>{l.name}</TableCell>
                      <TableCell><Chip size="small" label={l.type} color={l.type === 'customer' ? 'default' : l.type === 'depot' ? 'primary' : 'secondary'} variant={l.type === 'customer' ? 'outlined' : 'filled'} /></TableCell>
                      <TableCell align="right">{l.type === 'customer' ? l.demand : '–'}</TableCell>
                      <TableCell>{l.tw_start != null || l.tw_end != null ? `${hhmm(l.tw_start)}–${hhmm(l.tw_end)}` : '–'}</TableCell>
                      <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>{l.lat.toFixed(4)}, {l.lon.toFixed(4)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Box>
            <TablePagination component="div" count={locs.length} page={page} onPageChange={(_, p) => setPage(p)} rowsPerPage={8} rowsPerPageOptions={[8]} />
          </Section>
        </Box>
      )}

      <Dialog open={!!del} onClose={() => setDel(null)}>
        <DialogTitle>Delete “{del?.name}”?</DialogTitle>
        <DialogContent><Typography>This removes the dataset, its {del?.runs ?? 0} run(s), sensitivity results, AI Studio context and the Neo4j graph for it. This cannot be undone.</Typography></DialogContent>
        <DialogActions><Button onClick={() => setDel(null)}>Cancel</Button><Button color="error" variant="contained" onClick={() => del && remove.mutate(del.id)} disabled={remove.isPending}>Delete</Button></DialogActions>
      </Dialog>
    </>
  );
}
