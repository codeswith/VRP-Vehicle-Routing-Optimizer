'use client';
import { useState, type FormEvent } from 'react';
import { useRouter } from 'next/navigation';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import Link from '@mui/material/Link';
import Stack from '@/components/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import RouteIcon from '@mui/icons-material/AltRoute';
import HubIcon from '@mui/icons-material/Hub';
import PsychologyIcon from '@mui/icons-material/PsychologyAlt';
import QueryStatsIcon from '@mui/icons-material/QueryStats';
import { Brand } from '@/components/Brand';
import { useAuth } from '@/lib/auth';

const features = [
  { icon: <RouteIcon />, title: 'Optimise routes', text: 'OR-Tools solves capacity, time-window and multi-depot routing in seconds.' },
  { icon: <HubIcon />, title: 'See the supply chain', text: 'Suppliers, depots and customers live in a Neo4j graph - compare before and after.' },
  { icon: <QueryStatsIcon />, title: 'Stress-test the plan', text: 'Sensitivity analysis shows which assumptions your plan depends on.' },
  { icon: <PsychologyIcon />, title: 'Ask AI Studio', text: 'Retrieval-augmented answers grounded in your data, runs and graph.' },
];

export default function LoginPage() {
  const { login, register } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('admin@vrp.local');
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(''); setBusy(true);
    try {
      if (mode === 'login') await login(email, password); else await register(email, name, password);
      router.replace('/dashboard');
    } catch (err) { setError(err instanceof Error ? err.message : 'Something went wrong'); }
    finally { setBusy(false); }
  }

  return (
    <Box sx={{ minHeight: '100vh', display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1.1fr 1fr' }, bgcolor: 'background.default' }}>
      <Box sx={{
        display: { xs: 'none', md: 'flex' }, flexDirection: 'column', justifyContent: 'space-between', p: 7, color: '#fff',
        background: 'radial-gradient(1200px 600px at 10% 0%, #2a6fcf 0%, #123f80 45%, #0b2a57 100%)', position: 'relative', overflow: 'hidden',
      }}>
        <svg style={{ position: 'absolute', inset: 0, opacity: 0.18 }} width="100%" height="100%" aria-hidden>
          <defs><pattern id="g" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M48 0H0V48" fill="none" stroke="#fff" strokeWidth="0.6" /></pattern></defs>
          <rect width="100%" height="100%" fill="url(#g)" />
          <g fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round">
            <path d="M80 520 C 200 380, 280 560, 380 420 S 560 300, 640 360" />
            <path d="M120 200 C 220 260, 300 120, 420 200 S 560 260, 600 140" strokeDasharray="2 9" />
          </g>
          <g fill="#fff"><circle cx="80" cy="520" r="7" /><circle cx="380" cy="420" r="5" /><circle cx="640" cy="360" r="7" /><circle cx="420" cy="200" r="5" /><circle cx="600" cy="140" r="7" /></g>
        </svg>
        <Box sx={{ position: 'relative', '& .MuiTypography-root': { color: '#fff' } }}><Brand /></Box>
        <Box sx={{ position: 'relative', maxWidth: 520 }}>
          <Typography variant="h3" sx={{ fontWeight: 700, letterSpacing: '-0.03em', mb: 2, lineHeight: 1.1 }}>
            Fewer miles. Fewer trucks. Every customer on time.
          </Typography>
          <Typography sx={{ opacity: 0.85, mb: 5, fontSize: 17 }}>
            Plan, compare and stress-test delivery routes across your whole supply chain.
          </Typography>
          <Stack spacing={2.5}>
            {features.map((f) => (
              <Stack key={f.title} direction="row" spacing={2} alignItems="flex-start">
                <Box sx={{ width: 38, height: 38, borderRadius: 2, display: 'grid', placeItems: 'center', bgcolor: 'rgba(255,255,255,0.14)', flexShrink: 0 }}>{f.icon}</Box>
                <Box><Typography sx={{ fontWeight: 600 }}>{f.title}</Typography><Typography sx={{ opacity: 0.8, fontSize: 14 }}>{f.text}</Typography></Box>
              </Stack>
            ))}
          </Stack>
        </Box>
        <Typography variant="caption" sx={{ position: 'relative', opacity: 0.6 }}>OR-Tools · Neo4j · PostgreSQL · Claude</Typography>
      </Box>

      <Box sx={{ display: 'grid', placeItems: 'center', p: 3 }}>
        <Card sx={{ width: '100%', maxWidth: 420, p: 4 }}>
          <Box sx={{ display: { md: 'none' }, mb: 3 }}><Brand /></Box>
          <Typography variant="h5" sx={{ mb: 0.5 }}>{mode === 'login' ? 'Welcome back' : 'Create your account'}</Typography>
          <Typography color="text.secondary" sx={{ mb: 3 }}>{mode === 'login' ? 'Sign in to continue to your workspace.' : 'Start optimising in a minute.'}</Typography>
          <form onSubmit={submit}>
            <Stack spacing={2}>
              {error && <Alert severity="error">{error}</Alert>}
              {mode === 'register' && <TextField label="Name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />}
              <TextField label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
              <TextField label="Password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'} helperText={mode === 'register' ? 'At least 8 characters' : undefined} />
              <Button type="submit" size="large" variant="contained" disabled={busy}>{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}</Button>
            </Stack>
          </form>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 3, textAlign: 'center' }}>
            {mode === 'login' ? 'New here? ' : 'Already have an account? '}
            <Link component="button" type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(''); }}>
              {mode === 'login' ? 'Create an account' : 'Sign in'}
            </Link>
          </Typography>
          {mode === 'login' && <Alert severity="info" variant="outlined" sx={{ mt: 2.5 }}>Local demo account: <b>admin@vrp.local</b> · password from <code>.env</code> (default <code>ChangeMe123!</code>)</Alert>}
        </Card>
      </Box>
    </Box>
  );
}
