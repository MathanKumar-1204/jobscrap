import AsyncStorage from '@react-native-async-storage/async-storage';
import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';

import { api, Job, User } from './api';

type AuthState = {
  user: User | null;
  token: string | null;
  ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  savedIds: Set<string>;
  toggleSave: (job: Job) => Promise<void>;
  refreshSaved: () => Promise<Job[]>;
};

const AuthContext = createContext<AuthState>(null as unknown as AuthState);
const KEY = 'jobfinder.session';

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());

  const refreshSaved = useCallback(
    async (t: string | null = token) => {
      if (!t) return [];
      const { jobs } = await api<{ jobs: Job[] }>('/api/saved', { token: t });
      setSavedIds(new Set(jobs.map((j) => j.id)));
      return jobs;
    },
    [token],
  );

  const start = useCallback(async (t: string, u: User) => {
    setToken(t);
    setUser(u);
    await AsyncStorage.setItem(KEY, JSON.stringify({ token: t, user: u }));
    refreshSaved(t).catch(() => {});
  }, [refreshSaved]);

  useEffect(() => {
    (async () => {
      try {
        const raw = await AsyncStorage.getItem(KEY);
        if (raw) {
          const s = JSON.parse(raw);
          const { user: u } = await api<{ user: User }>('/api/auth/me', { token: s.token });
          setToken(s.token);
          setUser(u);
          refreshSaved(s.token).catch(() => {});
        }
      } catch {
        await AsyncStorage.removeItem(KEY);
      } finally {
        setReady(true);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const value: AuthState = {
    user,
    token,
    ready,
    savedIds,
    refreshSaved: () => refreshSaved(),
    login: async (email, password) => {
      const r = await api<{ token: string; user: User }>('/api/auth/login', { body: { email, password } });
      await start(r.token, r.user);
    },
    signup: async (name, email, password) => {
      const r = await api<{ token: string; user: User }>('/api/auth/signup', { body: { name, email, password } });
      await start(r.token, r.user);
    },
    logout: async () => {
      setToken(null);
      setUser(null);
      setSavedIds(new Set());
      await AsyncStorage.removeItem(KEY);
    },
    toggleSave: async (job) => {
      if (!token) throw new Error('Log in to save jobs');
      const has = savedIds.has(job.id);
      const next = new Set(savedIds);
      has ? next.delete(job.id) : next.add(job.id);
      setSavedIds(next); // optimistic
      try {
        if (has) await api(`/api/saved/${job.id}`, { method: 'DELETE', token });
        else await api('/api/saved', { body: { job }, token });
      } catch (e) {
        setSavedIds(savedIds);
        throw e;
      }
    },
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
