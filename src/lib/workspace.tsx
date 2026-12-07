"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { getSupabase } from './supabase';
import { authenticatedFetch } from './mrv';

export type Project = { project_id: string; owner_id: string; name: string; location?: string; project_type: string; area_hectares: number | null; status: string; created_at: string; methodology?: string; project_code?: string };
export type AuditRecord = { audit_id: string; project_id: string; project?: Project; status: string; created_at: string; completed_at?: string; success?: boolean; report_path?: string; baseline_hash?: string; current_hash?: string; [key: string]: any };
export type Account = { id: string; email: string; role: string; user_metadata?: { name?: string } };
type Workspace = { user: Account | null; projects: Project[]; audits: AuditRecord[]; loading: boolean; initializingAuth: boolean; error: string; refresh: () => void; logout: () => Promise<void> };
const AUTH_TIMEOUT_MS = 5000;

function withTimeout<T>(promise: Promise<T>, ms: number, message: string): Promise<T> {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(message)), ms);
    promise.then(
      (value) => {
        clearTimeout(timer);
        resolve(value);
      },
      (err) => {
        clearTimeout(timer);
        reject(err);
      },
    );
  });
}

const Context = createContext<Workspace | null>(null);
export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<Account | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [audits, setAudits] = useState<AuditRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [initializingAuth, setInitializingAuth] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);

  const refresh = useCallback(() => setRevision((n) => n + 1), []);

  useEffect(() => {
    let active = true;
    async function initAuth() {
      try {
        await withTimeout(
          getSupabase().auth.getSession(),
          AUTH_TIMEOUT_MS,
          'Authentication check timed out. Verify your Supabase configuration and connection.',
        );
      } catch (e) {
        if (active) setError((e as Error).message);
      } finally {
        if (active) setInitializingAuth(false);
      }
    }
    void initAuth();

    try {
      const { data } = getSupabase().auth.onAuthStateChange((event) => {
        if (event === 'SIGNED_OUT') {
           setUser(null);
           setProjects([]);
           setAudits([]);
        } else if (event === 'SIGNED_IN') {
           refresh();
        }
      });
      return () => { active = false; data.subscription.unsubscribe(); };
    } catch {
      return () => { active = false; };
    }
  }, [refresh]);

  useEffect(() => {
    let active = true;

    async function load() {
      setLoading(true);
      setError('');

      try {
        const session = await withTimeout(
          getSupabase().auth.getSession(),
          AUTH_TIMEOUT_MS,
          'Authentication check timed out. Verify your Supabase configuration and connection.',
        );
        if (session.error) throw session.error;

        if (!session.data.session) {
          if (!active) return;
          setUser(null);
          setProjects([]);
          setAudits([]);
          return;
        }

        const me = await (await authenticatedFetch('/api/auth/me')).json();
        if (!active) return;
        setUser(me.user ?? null);

        const [projectData, auditData] = await Promise.all([
          authenticatedFetch('/api/projects').then((r) => r.json()),
          authenticatedFetch('/api/audit').then((r) => r.json()),
        ]);

        if (!active) return;
        setProjects(projectData.projects || []);
        setAudits(auditData.audits || []);
      } catch (e) {
        if (!active) return;
        setError((e as Error).message);
      } finally {
        if (active) setLoading(false);
      }
    }

    void load();
    return () => { active = false; };
  }, [revision]);

  const logout = useCallback(async () => {
    try {
      const result = await getSupabase().auth.signOut();
      if (result.error) throw result.error;
      setUser(null);
      setProjects([]);
      setAudits([]);
      refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  }, [refresh]);

  const value = useMemo<Workspace>(() => ({ user, projects, audits, loading, initializingAuth, error, refresh, logout }), [audits, error, initializingAuth, loading, logout, projects, refresh, user]);

  return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useWorkspace() {
  const value = useContext(Context);
  if (!value) throw new Error('WorkspaceProvider required');
  return value;
}
