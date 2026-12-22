'use client';
import Box from '@mui/material/Box';
import MenuItem from '@mui/material/MenuItem';
import TextField from '@mui/material/TextField';
import Chip from '@mui/material/Chip';
import { useWorkspace } from '@/lib/workspace';

export default function WorkspaceBar() {
  const { datasets, datasetId, setDatasetId, runs, runId, setRunId } = useWorkspace();
  return (
    <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center', flexWrap: 'wrap' }}>
      <TextField select size="small" label="Dataset" value={datasetId ?? ''} onChange={(e) => setDatasetId(Number(e.target.value))}
        sx={{ minWidth: { xs: 140, sm: 220 } }} disabled={!datasets.length}>
        {datasets.length === 0 && <MenuItem value="">No datasets yet</MenuItem>}
        {datasets.map((d) => <MenuItem key={d.id} value={d.id}>{d.name}</MenuItem>)}
      </TextField>
      <TextField select size="small" label="Run" value={runId ?? ''} onChange={(e) => setRunId(Number(e.target.value))}
        sx={{ minWidth: { xs: 120, sm: 220 }, display: { xs: 'none', sm: 'inline-flex' } }} disabled={!runs.length}>
        {runs.length === 0 && <MenuItem value="">No runs yet</MenuItem>}
        {runs.map((r) => (
          <MenuItem key={r.id} value={r.id} disabled={r.status !== 'done'}>
            {r.name}
            {r.status !== 'done' && <Chip size="small" label={r.status} sx={{ ml: 1 }} color={r.status === 'failed' ? 'error' : 'default'} />}
          </MenuItem>
        ))}
      </TextField>
    </Box>
  );
}
