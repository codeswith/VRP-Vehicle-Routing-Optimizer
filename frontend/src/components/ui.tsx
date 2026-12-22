'use client';
import type { ReactNode } from 'react';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import Link from 'next/link';
import Stack from '@/components/Stack';
import Typography from '@mui/material/Typography';

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'flex-end' }} spacing={2} sx={{ mb: 3 }}>
      <Box>
        <Typography variant="h4" component="h1">{title}</Typography>
        {subtitle && <Typography color="text.secondary" sx={{ mt: 0.5, maxWidth: 760 }}>{subtitle}</Typography>}
      </Box>
      {actions && <Stack direction="row" spacing={1.5}>{actions}</Stack>}
    </Stack>
  );
}

export function EmptyState({ icon, title, text, href, cta }: { icon: ReactNode; title: string; text: string; href?: string; cta?: string }) {
  return (
    <Card sx={{ p: { xs: 4, md: 8 }, textAlign: 'center' }}>
      <Box sx={{ width: 64, height: 64, mx: 'auto', mb: 2, borderRadius: 3, display: 'grid', placeItems: 'center', bgcolor: 'action.hover', color: 'primary.main', '& svg': { fontSize: 32 } }}>{icon}</Box>
      <Typography variant="h6" sx={{ mb: 0.5 }}>{title}</Typography>
      <Typography color="text.secondary" sx={{ maxWidth: 480, mx: 'auto', mb: 3 }}>{text}</Typography>
      {href && <Button component={Link} href={href} variant="contained">{cta}</Button>}
    </Card>
  );
}

export function Section({ title, subtitle, action, children, sx }: { title?: ReactNode; subtitle?: ReactNode; action?: ReactNode; children: ReactNode; sx?: object }) {
  return (
    <Card sx={{ p: 2.5, ...sx }}>
      {(title || action) && (
        <Stack direction="row" justifyContent="space-between" alignItems="flex-start" sx={{ mb: 2 }} spacing={2}>
          <Box>
            {title && <Typography variant="subtitle1">{title}</Typography>}
            {subtitle && <Typography variant="body2" color="text.secondary">{subtitle}</Typography>}
          </Box>
          {action}
        </Stack>
      )}
      {children}
    </Card>
  );
}

/** Stat tile: label, proportional-figure value, optional delta and hint. */
export function Stat({ label, value, delta, deltaGood, hint }: { label: string; value: ReactNode; delta?: ReactNode; deltaGood?: boolean | null; hint?: ReactNode }) {
  return (
    <Card sx={{ p: 2.25, height: '100%' }}>
      <Typography variant="body2" color="text.secondary">{label}</Typography>
      <Typography sx={{ fontSize: 30, fontWeight: 650, letterSpacing: '-0.02em', lineHeight: 1.25, mt: 0.5 }}>{value}</Typography>
      {delta != null && (
        <Typography variant="body2" sx={{ fontWeight: 600, mt: 0.25, color: deltaGood == null ? 'text.secondary' : deltaGood ? 'success.main' : 'error.main' }}>{delta}</Typography>
      )}
      {hint && <Typography variant="caption" color="text.secondary">{hint}</Typography>}
    </Card>
  );
}
