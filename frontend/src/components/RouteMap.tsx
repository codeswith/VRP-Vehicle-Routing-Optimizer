'use client';
import dynamic from 'next/dynamic';
import Skeleton from '@mui/material/Skeleton';

export interface MapStop { id: string; name: string; lat: number; lon: number; demand: number; arrival_min: number; late: boolean }
export interface MapRoute { id: string; label: string; color: string; dash: boolean; coords: [number, number][]; stops: MapStop[] }
export interface MapPoint { id: string; name: string; lat: number; lon: number }
export interface MapProps {
  routes: MapRoute[]; depots: MapPoint[]; customers?: (MapPoint & { demand: number })[]; suppliers?: MapPoint[]; unserved?: (MapPoint & { demand: number })[];
  links?: { coords: [number, number][] }[]; selected?: string | null; onSelect?: (id: string | null) => void;
  mode: 'light' | 'dark'; surface: string; bad: string; depotColor: string; supplierColor: string;
  height?: number; group?: string; fitKey?: string; fitSuppliers?: boolean;
}

const Inner = dynamic(() => import('./RouteMapInner'), { ssr: false, loading: () => <Skeleton variant="rounded" height={460} /> });
export default function RouteMap(p: MapProps) { return <Inner {...p} />; }
