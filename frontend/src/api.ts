import { Platform } from 'react-native';

// Set EXPO_PUBLIC_API_URL in frontend/.env (e.g. your Vercel backend URL).
// Android emulators reach the host machine at 10.0.2.2 instead of localhost.
const fallback = Platform.OS === 'android' ? 'http://10.0.2.2:5000' : 'http://localhost:5000';
export const API_URL = (process.env.EXPO_PUBLIC_API_URL || fallback).replace(/\/$/, '');

export type Job = {
  id: string;
  title: string;
  company: string;
  url: string;
  source: string;
  source_type: 'board' | 'company' | 'remote-board';
  location: string;
  job_type: string;
  remote: boolean;
  salary_text: string;
  salary_min: number | null;
  salary_max: number | null;
  currency: string;
  posted_at: string | null;
  posted_text: string;
  description: string;
  logo: string;
  tags: string[];
  found_in?: string[];
};

export type Source = { id: string; label: string; kind: 'board' | 'company' | 'remote-board'; default: boolean };

export type SourceStatus = { label: string; ok: boolean; found?: number; kept?: number; error?: string; setup?: boolean; blocked?: boolean };

export type SearchResult = {
  count: number;
  jobs: Job[];
  sources: Record<string, SourceStatus>;
  took_ms: number;
  cached: boolean;
};

export type SearchForm = {
  role: string;
  location: string;
  country: string;
  company: string;
  job_type: string;
  work_mode: string;
  experience: string;
  posted_within: string;
  min_salary: string;
  salary_only: boolean;
  sources: string[];
};

export type User = { id: string; email: string; name: string };

export async function api<T>(path: string, opts: { method?: string; body?: unknown; token?: string | null } = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method: opts.method || (opts.body ? 'POST' : 'GET'),
      headers: {
        'Content-Type': 'application/json',
        ...(opts.token ? { Authorization: `Bearer ${opts.token}` } : {}),
      },
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new Error(`Can't reach the server at ${API_URL}`);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { error?: string }).error || `Request failed (${res.status})`);
  return data as T;
}
