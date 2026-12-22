'use client';
import { createTheme } from '@mui/material/styles';

const font = '"Inter Variable", system-ui, -apple-system, "Segoe UI", sans-serif';

export const theme = createTheme({
  cssVariables: { colorSchemeSelector: 'data' },
  colorSchemes: {
    light: {
      palette: {
        primary: { main: '#1757ac' },
        secondary: { main: '#6a4ce2' },
        success: { main: '#006c10' },
        warning: { main: '#b86e00' },
        error: { main: '#c92d2e' },
        background: { default: '#f6f7f9', paper: '#ffffff' },
        text: { primary: '#191919', secondary: '#666666' },
        divider: '#e7e7e7',
      },
    },
    dark: {
      palette: {
        primary: { main: '#338ced' },
        secondary: { main: '#9887ef' },
        success: { main: '#53c556' },
        warning: { main: '#fbb315' },
        error: { main: '#eb6263' },
        background: { default: '#0b0b0b', paper: '#191919' },
        text: { primary: '#efefef', secondary: '#9c9c9c' },
        divider: '#303030',
      },
    },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: font,
    h4: { fontWeight: 650, letterSpacing: '-0.02em' },
    h5: { fontWeight: 650, letterSpacing: '-0.015em' },
    h6: { fontWeight: 620, letterSpacing: '-0.01em' },
    subtitle1: { fontWeight: 600 },
    subtitle2: { fontWeight: 600 },
    button: { textTransform: 'none', fontWeight: 600 },
    overline: { fontWeight: 650, letterSpacing: '0.08em' },
  },
  components: {
    MuiPaper: { defaultProps: { elevation: 0 }, styleOverrides: { root: { backgroundImage: 'none' } } },
    MuiCard: {
      defaultProps: { variant: 'outlined' },
      styleOverrides: { root: ({ theme: t }) => ({ borderColor: t.vars.palette.divider, borderRadius: 14 }) },
    },
    MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { borderRadius: 9 } } },
    MuiChip: { styleOverrides: { root: { fontWeight: 550 } } },
    MuiTableCell: {
      styleOverrides: {
        head: ({ theme: t }) => ({ fontWeight: 600, color: t.vars.palette.text.secondary, fontSize: 12.5,
          textTransform: 'uppercase', letterSpacing: '0.04em' }),
      },
    },
    MuiTooltip: { defaultProps: { arrow: true } },
    MuiOutlinedInput: { styleOverrides: { root: { borderRadius: 9 } } },
  },
});
