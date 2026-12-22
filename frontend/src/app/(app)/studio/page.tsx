'use client';
import { Suspense, useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import Alert from '@mui/material/Alert';
import Avatar from '@mui/material/Avatar';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import Chip from '@mui/material/Chip';
import Collapse from '@mui/material/Collapse';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemText from '@mui/material/ListItemText';
import Stack from '@/components/Stack';
import TextField from '@mui/material/TextField';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import AddIcon from '@mui/icons-material/Add';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import DeleteIcon from '@mui/icons-material/DeleteOutlined';
import SendIcon from '@mui/icons-material/ArrowUpward';
import StopIcon from '@mui/icons-material/Stop';
import { PageHeader } from '@/components/ui';
import { api, streamChat } from '@/lib/api';
import type { ChatSource } from '@/lib/types';
import { useWorkspace } from '@/lib/workspace';

interface Msg { role: 'user' | 'assistant'; content: string; sources?: ChatSource[]; pending?: boolean }
interface Session { id: number; title: string }

function Cite({ n, sources }: { n: number; sources?: ChatSource[] }) {
  const s = sources?.find((x) => x.n === n);
  return (
    <Tooltip title={s ? <><b>{s.title}</b><br />{s.excerpt.slice(0, 220)}…</> : `Source ${n}`}>
      <Chip size="small" label={n} sx={{ height: 18, fontSize: 11, mx: 0.25, verticalAlign: 'baseline', cursor: 'help', bgcolor: 'action.selected' }} />
    </Tooltip>
  );
}

function Answer({ m }: { m: Msg }) {
  const [open, setOpen] = useState(false);
  const text = m.content.replace(/\[S(\d+)\]/g, '[$1](#src-$1)');
  return (
    <Box>
      <Box sx={{ '& p': { my: 0.75 }, '& ul, & ol': { pl: 3, my: 0.75 }, '& table': { borderCollapse: 'collapse', my: 1, fontSize: 14 }, '& th, & td': { border: 1, borderColor: 'divider', px: 1.25, py: 0.5 }, '& code': { bgcolor: 'action.hover', px: 0.5, borderRadius: 0.5 } }}>
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ a: ({ href, children }) => href?.startsWith('#src-') ? <Cite n={Number(href.slice(5))} sources={m.sources} /> : <a href={href} target="_blank" rel="noreferrer">{children}</a> }}>{text || ' '}</ReactMarkdown>
      </Box>
      {m.pending && !m.content && <Typography color="text.secondary" variant="body2">Retrieving context and thinking…</Typography>}
      {!!m.sources?.length && !m.pending && (
        <Box sx={{ mt: 1 }}>
          <Button size="small" onClick={() => setOpen(!open)}>{open ? 'Hide' : 'Show'} {m.sources.length} sources</Button>
          <Collapse in={open}>
            <Stack spacing={0.75} sx={{ mt: 0.5 }}>
              {m.sources.map((s) => (
                <Box key={s.n} sx={{ p: 1.25, borderRadius: 1.5, bgcolor: 'action.hover', fontSize: 13 }}>
                  <b>[{s.n}] {s.title}</b> <Chip size="small" label={s.scope === 'kb' ? 'knowledge base' : s.scope === 'graph' ? 'Neo4j graph' : s.scope} sx={{ ml: 0.5, height: 18, fontSize: 11 }} />
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>{s.excerpt}{s.excerpt.length >= 300 ? '…' : ''}</Typography>
                </Box>
              ))}
            </Stack>
          </Collapse>
        </Box>
      )}
    </Box>
  );
}

function Studio() {
  const qc = useQueryClient();
  const sp = useSearchParams();
  const { dataset, run, runId, datasetId } = useWorkspace();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [sid, setSid] = useState<number | null>(null);
  const [input, setInput] = useState(sp.get('q') ?? '');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const abort = useRef<AbortController | null>(null);
  const end = useRef<HTMLDivElement>(null);

  const status = useQuery({ queryKey: ['studio-status'], queryFn: () => api<{ available: boolean; mode: string; model: string; label?: string }>('/api/studio/status') });
  const sessions = useQuery({ queryKey: ['studio-sessions'], queryFn: () => api<Session[]>('/api/studio/sessions') });
  const sugg = useQuery({ queryKey: ['studio-sugg', runId], queryFn: () => api<string[]>(`/api/studio/suggestions${runId ? `?run_id=${runId}` : ''}`) });
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }); }, [msgs]);

  const open = useCallback(async (id: number) => {
    const r = await api<{ messages: Msg[] }>(`/api/studio/sessions/${id}`); setSid(id); setMsgs(r.messages); setErr('');
  }, []);
  const fresh = () => { abort.current?.abort(); setSid(null); setMsgs([]); setErr(''); setBusy(false); };

  async function send(text: string) {
    const q = text.trim(); if (!q || busy) return;
    setInput(''); setErr(''); setBusy(true);
    setMsgs((m) => [...m, { role: 'user', content: q }, { role: 'assistant', content: '', pending: true }]);
    const ctl = new AbortController(); abort.current = ctl;
    try {
      await streamChat({ message: q, session_id: sid, dataset_id: datasetId, run_id: runId }, (ev, d) => {
        if (ev === 'meta') { setSid(d.session_id); setMsgs((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, sources: d.sources } : x))); }
        if (ev === 'delta') setMsgs((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, content: x.content + d.text } : x)));
      }, ctl.signal);
    } catch (e) { if ((e as Error).name !== 'AbortError') setErr((e as Error).message); }
    finally {
      setMsgs((m) => m.map((x, i) => (i === m.length - 1 ? { ...x, pending: false } : x)));
      setBusy(false); qc.invalidateQueries({ queryKey: ['studio-sessions'] });
    }
  }

  const grounded = run ? `${run.name} · ${dataset?.name}` : dataset ? dataset.name : 'no dataset selected';
  return (
    <>
      <PageHeader title="AI Studio" subtitle="Ask questions about your network, results and VRP concepts. Answers are grounded in retrieved facts (Postgres full-text search + live Neo4j graph lookups) and cite their sources." />
      {status.data && !status.data.available && (
        <Alert severity="info" sx={{ mb: 2 }}>Running in <b>retrieval-only mode</b> - no language model was found, so you see the matching facts instead of a written answer. For free written answers start <b>Ollama</b> (it is detected automatically), or set <code>ANTHROPIC_API_KEY</code> / <code>LLM_BASE_URL</code>, <code>LLM_API_KEY</code>, <code>LLM_MODEL</code> in <code>.env</code> and restart the API.</Alert>
      )}
      <Box sx={{ display: 'grid', gap: 2.5, gridTemplateColumns: { xs: '1fr', lg: '260px 1fr' }, alignItems: 'start' }}>
        <Card sx={{ p: 1.5, display: { xs: 'none', lg: 'block' }, position: 'sticky', top: 88 }}>
          <Button fullWidth startIcon={<AddIcon />} variant="outlined" onClick={fresh} sx={{ mb: 1 }}>New chat</Button>
          <List dense disablePadding sx={{ maxHeight: 520, overflowY: 'auto' }}>
            {(sessions.data ?? []).map((s) => (
              <ListItemButton key={s.id} selected={s.id === sid} onClick={() => open(s.id)} sx={{ borderRadius: 1.5 }}>
                <ListItemText primary={s.title} slotProps={{ primary: { noWrap: true, sx: { fontSize: 13.5 } } }} />
                <IconButton size="small" aria-label="Delete chat" onClick={async (e) => { e.stopPropagation(); await api(`/api/studio/sessions/${s.id}`, { method: 'DELETE' }); if (s.id === sid) fresh(); qc.invalidateQueries({ queryKey: ['studio-sessions'] }); }}><DeleteIcon fontSize="small" /></IconButton>
              </ListItemButton>
            ))}
            {!sessions.data?.length && <Typography variant="body2" color="text.secondary" sx={{ p: 1 }}>No conversations yet.</Typography>}
          </List>
        </Card>

        <Card sx={{ display: 'flex', flexDirection: 'column', minHeight: 560, height: 'calc(100vh - 230px)' }}>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ px: 2.5, py: 1.25, borderBottom: 1, borderColor: 'divider', flexWrap: 'wrap', gap: 1 }}>
            <Typography variant="body2" color="text.secondary">Grounded in:</Typography>
            <Chip size="small" label={grounded} />
            <Chip size="small" variant="outlined" label="Knowledge base" /><Chip size="small" variant="outlined" label="Neo4j graph" />
            <Box sx={{ flex: 1 }} />
            <Chip size="small" color={status.data?.available ? 'primary' : 'default'} icon={<AutoAwesomeIcon />} label={status.data?.available ? (status.data.label ?? 'AI') : 'Retrieval-only'} />
          </Stack>

          <Box sx={{ flex: 1, overflowY: 'auto', p: 2.5 }}>
            {msgs.length === 0 ? (
              <Box sx={{ maxWidth: 640, mx: 'auto', textAlign: 'center', mt: { xs: 2, md: 6 } }}>
                <Avatar sx={{ width: 56, height: 56, mx: 'auto', mb: 2, bgcolor: 'primary.main' }}><AutoAwesomeIcon /></Avatar>
                <Typography variant="h5" sx={{ mb: 0.5 }}>What would you like to know?</Typography>
                <Typography color="text.secondary" sx={{ mb: 3 }}>Try a suggestion, or mention a customer ID such as <code>C001</code> to pull its graph neighbourhood before and after.</Typography>
                <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1, justifyContent: 'center' }}>
                  {(sugg.data ?? []).map((s) => <Chip key={s} clickable variant="outlined" label={s} onClick={() => send(s)} />)}
                </Stack>
              </Box>
            ) : (
              <Stack spacing={2.5}>
                {msgs.map((m, i) => m.role === 'user' ? (
                  <Box key={i} sx={{ alignSelf: 'flex-end', maxWidth: '82%', bgcolor: 'primary.main', color: '#fff', px: 2, py: 1.1, borderRadius: '16px 16px 4px 16px' }}>{m.content}</Box>
                ) : (
                  <Stack key={i} direction="row" spacing={1.5} alignItems="flex-start">
                    <Avatar sx={{ width: 32, height: 32, bgcolor: 'action.selected', color: 'primary.main' }}><AutoAwesomeIcon fontSize="small" /></Avatar>
                    <Box sx={{ flex: 1, minWidth: 0 }}><Answer m={m} /></Box>
                  </Stack>
                ))}
                <div ref={end} />
              </Stack>
            )}
          </Box>

          {err && <Alert severity="error" sx={{ mx: 2.5, mb: 1 }}>{err}</Alert>}
          <Box component="form" onSubmit={(e) => { e.preventDefault(); send(input); }} sx={{ p: 2, borderTop: 1, borderColor: 'divider', display: 'flex', gap: 1.5 }}>
            <TextField fullWidth multiline maxRows={5} size="small" placeholder="Ask about routes, costs, depots, customers, sensitivity…" value={input}
              onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(input); } }} />
            {busy ? <IconButton color="primary" onClick={() => abort.current?.abort()} aria-label="Stop"><StopIcon /></IconButton>
              : <IconButton type="submit" color="primary" disabled={!input.trim()} aria-label="Send" sx={{ bgcolor: 'primary.main', color: '#fff', '&:hover': { bgcolor: 'primary.dark' }, '&.Mui-disabled': { bgcolor: 'action.disabledBackground' } }}><SendIcon /></IconButton>}
          </Box>
        </Card>
      </Box>
    </>
  );
}

export default function StudioPage() { return <Suspense fallback={null}><Studio /></Suspense>; }
