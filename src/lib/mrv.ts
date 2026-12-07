import { getSupabase } from './supabase';
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://127.0.0.1:8000';
export async function authenticatedFetch(path: string, init: RequestInit = {}) {
  const { data, error } = await getSupabase().auth.getSession();
  if (error || !data.session) throw new Error('Please log in to continue.');
  const headers = new Headers(init.headers);
  headers.set('Authorization', `Bearer ${data.session.access_token}`);
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const msg = body?.error?.message || (typeof body?.detail === 'object' ? body?.detail?.message : body?.detail) || `Request failed (${response.status}).`;
    throw new Error(msg);
  }
  return response;
}
