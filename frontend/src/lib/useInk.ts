'use client';
import { useColorScheme } from '@mui/material/styles';
import { INK, type Ink } from './palette';

export function useInkMode(): 'light' | 'dark' {
  const { mode, systemMode } = useColorScheme();
  const eff = mode === 'system' ? systemMode : mode;
  return eff === 'dark' ? 'dark' : 'light';
}
export function useInk(): Ink { return INK[useInkMode()]; }
