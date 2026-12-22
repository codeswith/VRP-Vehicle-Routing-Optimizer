'use client';
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from './api';
import type { Dataset, Run } from './types';

interface WS {
  datasetId: number | null; runId: number | null;
  setDatasetId: (id: number | null) => void; setRunId: (id: number | null) => void;
  datasets: Dataset[]; runs: Run[]; dataset: Dataset | undefined; run: Run | undefined; loading: boolean;
}
const Ctx = createContext<WS>(null as unknown as WS);
export const useWorkspace = () => useContext(Ctx);

const read = (k: string) => { const v = typeof window === 'undefined' ? null : window.localStorage.getItem(k); return v ? Number(v) : null; };
const write = (k: string, v: number | null) => { if (v == null) window.localStorage.removeItem(k); else window.localStorage.setItem(k, String(v)); };

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [datasetId, setDs] = useState<number | null>(null);
  const [runId, setRun] = useState<number | null>(null);
  useEffect(() => { setDs(read('vrp_ds')); setRun(read('vrp_run')); }, []);

  const datasetsQ = useQuery({ queryKey: ['datasets'], queryFn: () => api<Dataset[]>('/api/datasets') });
  const runsQ = useQuery({
    queryKey: ['runs', datasetId], enabled: datasetId != null,
    queryFn: () => api<Run[]>(`/api/runs?dataset_id=${datasetId}`),
    refetchInterval: (q) => (q.state.data?.some((r) => r.status === 'queued' || r.status === 'running') ? 2000 : false),
  });
  const datasets = datasetsQ.data ?? [];
  const runs = runsQ.data ?? [];

  // keep selection valid: default to newest dataset / newest finished run
  useEffect(() => {
    if (!datasetsQ.data) return;
    if (datasetId == null || !datasets.some((d) => d.id === datasetId)) {
      const next = datasets[0]?.id ?? null; setDs(next); write('vrp_ds', next);
    }
  }, [datasetsQ.data]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!runsQ.data) return;
    if (runId == null || !runs.some((r) => r.id === runId)) {
      const next = runs.find((r) => r.status === 'done')?.id ?? null; setRun(next); write('vrp_run', next);
    }
  }, [runsQ.data, datasetId]); // eslint-disable-line react-hooks/exhaustive-deps

  const value = useMemo<WS>(() => ({
    datasetId, runId, datasets, runs,
    dataset: datasets.find((d) => d.id === datasetId), run: runs.find((r) => r.id === runId),
    loading: datasetsQ.isLoading || (datasetId != null && runsQ.isLoading),
    setDatasetId: (id) => { setDs(id); write('vrp_ds', id); setRun(null); write('vrp_run', null); },
    setRunId: (id) => { setRun(id); write('vrp_run', id); },
  }), [datasetId, runId, datasets, runs, datasetsQ.isLoading, runsQ.isLoading]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
