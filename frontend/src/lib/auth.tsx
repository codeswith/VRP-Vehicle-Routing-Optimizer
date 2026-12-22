'use client';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { api, tokenStore } from './api';

interface User { id: number; email: string; name: string }
interface AuthCtx {
  user: User | null; ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, name: string, password: string) => Promise<void>;
  logout: () => void;
}
const Ctx = createContext<AuthCtx>(null as unknown as AuthCtx);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const router = useRouter();

  useEffect(() => {
    if (!tokenStore.get()) { setReady(true); return; }
    api<User>('/api/auth/me').then(setUser).catch(() => tokenStore.clear()).finally(() => setReady(true));
  }, []);

  const finish = useCallback((r: { access_token: string; user: User }) => {
    tokenStore.set(r.access_token);
    setUser(r.user);
  }, []);
  const login = useCallback(async (email: string, password: string) => {
    finish(await api('/api/auth/login', { method: 'POST', json: { email, password } }));
  }, [finish]);
  const register = useCallback(async (email: string, name: string, password: string) => {
    finish(await api('/api/auth/register', { method: 'POST', json: { email, name, password } }));
  }, [finish]);
  const logout = useCallback(() => { tokenStore.clear(); setUser(null); router.replace('/login'); }, [router]);

  const value = useMemo(() => ({ user, ready, login, register, logout }), [user, ready, login, register, logout]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
