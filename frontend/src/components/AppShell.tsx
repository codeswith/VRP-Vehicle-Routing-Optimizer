'use client';
import { useState, type ReactNode } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { useColorScheme } from '@mui/material/styles';
import AppBar from '@mui/material/AppBar';
import Avatar from '@mui/material/Avatar';
import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import Divider from '@mui/material/Divider';
import Drawer from '@mui/material/Drawer';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';
import Menu from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import Toolbar from '@mui/material/Toolbar';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import useMediaQuery from '@mui/material/useMediaQuery';
import { useTheme } from '@mui/material/styles';
import DashboardIcon from '@mui/icons-material/SpaceDashboardOutlined';
import StorageIcon from '@mui/icons-material/UploadFileOutlined';
import TuneIcon from '@mui/icons-material/TuneOutlined';
import HubIcon from '@mui/icons-material/HubOutlined';
import QueryStatsIcon from '@mui/icons-material/QueryStatsOutlined';
import PsychologyIcon from '@mui/icons-material/PsychologyAltOutlined';
import MenuIcon from '@mui/icons-material/Menu';
import LightModeIcon from '@mui/icons-material/LightModeOutlined';
import DarkModeIcon from '@mui/icons-material/DarkModeOutlined';
import { Brand } from './Brand';
import WorkspaceBar from './WorkspaceBar';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';

const W = 252;
const NAV = [
  { href: '/dashboard', label: 'Dashboard', icon: <DashboardIcon /> },
  { href: '/data', label: 'Data & network', icon: <StorageIcon /> },
  { href: '/optimize', label: 'Optimise', icon: <TuneIcon /> },
  { href: '/supply-chain', label: 'Supply chain graph', icon: <HubIcon /> },
  { href: '/sensitivity', label: 'Sensitivity', icon: <QueryStatsIcon /> },
  { href: '/studio', label: 'AI Studio', icon: <PsychologyIcon /> },
];

interface Health { status: string; postgres: boolean; neo4j: boolean; llm: { available: boolean; mode: string; label?: string } }

function Nav({ onNavigate }: { onNavigate?: () => void }) {
  const path = usePathname();
  const health = useQuery({ queryKey: ['health'], queryFn: () => api<Health>('/api/health'), refetchInterval: 30_000 });
  const h = health.data;
  const dot = (ok: boolean | undefined) => (
    <Box component="span" sx={{ width: 8, height: 8, borderRadius: '50%', display: 'inline-block', mr: 0.75, bgcolor: ok == null ? 'text.disabled' : ok ? 'success.main' : 'error.main' }} />
  );
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <Toolbar sx={{ px: 2.5, minHeight: 72 }}><Brand /></Toolbar>
      <List sx={{ px: 1.5, flex: 1 }}>
        {NAV.map((n) => {
          const active = path.startsWith(n.href);
          return (
            <ListItemButton key={n.href} component={Link} href={n.href} onClick={onNavigate} selected={active}
              sx={{ borderRadius: 2, mb: 0.5, py: 1, '&.Mui-selected': { bgcolor: 'action.selected', color: 'primary.main', '& .MuiListItemIcon-root': { color: 'primary.main' } } }}>
              <ListItemIcon sx={{ minWidth: 38, color: 'text.secondary' }}>{n.icon}</ListItemIcon>
              <ListItemText primary={n.label} slotProps={{ primary: { sx: { fontWeight: active ? 650 : 500, fontSize: 14.5 } } }} />
            </ListItemButton>
          );
        })}
      </List>
      <Divider />
      <Box sx={{ p: 2.5 }}>
        <Typography variant="overline" color="text.secondary">System</Typography>
        <Box sx={{ mt: 0.5, fontSize: 13, color: 'text.secondary', lineHeight: 1.9 }}>
          <div>{dot(h?.postgres)}PostgreSQL</div>
          <div>{dot(h?.neo4j)}Neo4j graph</div>
          <div>{dot(h ? h.llm.available : undefined)}AI Studio · {h ? (h.llm.available ? (h.llm.label ?? 'LLM') : 'retrieval-only') : '…'}</div>
        </Box>
      </Box>
    </Box>
  );
}

export default function AppShell({ children }: { children: ReactNode }) {
  const theme = useTheme();
  const wide = useMediaQuery(theme.breakpoints.up('lg'));
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const { mode, setMode, systemMode } = useColorScheme();
  const [anchor, setAnchor] = useState<null | HTMLElement>(null);
  const effective = mode === 'system' ? systemMode : mode;

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      {wide ? (
        <Drawer variant="permanent" sx={{ width: W, flexShrink: 0, '& .MuiDrawer-paper': { width: W, boxSizing: 'border-box', borderRight: 1, borderColor: 'divider' } }} open>
          <Nav />
        </Drawer>
      ) : (
        <Drawer open={open} onClose={() => setOpen(false)} sx={{ '& .MuiDrawer-paper': { width: W } }}><Nav onNavigate={() => setOpen(false)} /></Drawer>
      )}
      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        <AppBar position="sticky" color="inherit" elevation={0}
          sx={{ borderBottom: 1, borderColor: 'divider', bgcolor: 'background.paper', backgroundImage: 'none' }}>
          <Toolbar sx={{ gap: 1.5, minHeight: 64 }}>
            {!wide && <IconButton edge="start" onClick={() => setOpen(true)} aria-label="Open menu"><MenuIcon /></IconButton>}
            <WorkspaceBar />
            <Box sx={{ flex: 1 }} />
            <Tooltip title={effective === 'dark' ? 'Switch to light' : 'Switch to dark'}>
              <IconButton onClick={() => setMode(effective === 'dark' ? 'light' : 'dark')} aria-label="Toggle colour theme">
                {effective === 'dark' ? <LightModeIcon /> : <DarkModeIcon />}
              </IconButton>
            </Tooltip>
            <Chip onClick={(e) => setAnchor(e.currentTarget)} variant="outlined" sx={{ height: 38, borderRadius: 5, pl: 0.5 }}
              avatar={<Avatar sx={{ bgcolor: 'primary.main', color: '#fff !important', fontSize: 13 }}>{(user?.name || user?.email || '?').slice(0, 1).toUpperCase()}</Avatar>}
              label={<Box sx={{ display: { xs: 'none', sm: 'block' } }}>{user?.name || user?.email}</Box>} />
            <Menu anchorEl={anchor} open={!!anchor} onClose={() => setAnchor(null)}>
              <Box sx={{ px: 2, py: 1 }}><Typography variant="body2" color="text.secondary">{user?.email}</Typography></Box>
              <Divider />
              <MenuItem onClick={logout}>Sign out</MenuItem>
            </Menu>
          </Toolbar>
        </AppBar>
        <Box component="main" sx={{ p: { xs: 2, md: 3.5 }, maxWidth: 1600, width: '100%', mx: 'auto' }}>{children}</Box>
      </Box>
    </Box>
  );
}
