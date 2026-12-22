import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

export function Mark({ size = 30 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden>
      <rect width="32" height="32" rx="9" fill="#1757ac" />
      <path d="M7 22 L13 11 L19 19 L25 9" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="7" cy="22" r="2.6" fill="#fff" /><circle cx="25" cy="9" r="2.6" fill="#fff" />
      <circle cx="13" cy="11" r="1.8" fill="#9dc8f7" /><circle cx="19" cy="19" r="1.8" fill="#9dc8f7" />
    </svg>
  );
}

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25 }}>
      <Mark />
      {!compact && (
        <Box>
          <Typography sx={{ fontWeight: 700, lineHeight: 1.1, letterSpacing: '-0.02em' }}>VRP</Typography>
          <Typography variant="caption" color="text.secondary" sx={{ lineHeight: 1 }}>Route optimisation</Typography>
        </Box>
      )}
    </Box>
  );
}
