"use client";
import { useState } from 'react';
import Link from 'next/link';
import { ArrowRight, FolderOpen, Leaf, MapPin, AlertCircle, Loader2, Trash2, X } from 'lucide-react';
import { useWorkspace, Project } from '@/lib/workspace';
import { authenticatedFetch } from '@/lib/mrv';

export const panel = 'rounded-2xl border border-zinc-800 bg-zinc-900/50 p-6';
export const field = 'w-full rounded-xl border border-zinc-700 bg-zinc-950 px-4 py-3 text-zinc-100 focus:outline-none focus:ring-2 focus:ring-emerald-500/40';
export function PageHeading({ eyebrow, title, description, action }: { eyebrow: string; title: string; description: string; action?: React.ReactNode }) {
  return <header className="mb-8 flex flex-wrap items-end justify-between gap-5"><div className="max-w-3xl"><p className="mb-3 text-xs font-semibold uppercase tracking-[0.2em] text-emerald-400">{eyebrow}</p><h1 className="text-3xl font-bold tracking-tight md:text-4xl">{title}</h1><p className="mt-3 text-zinc-400 leading-relaxed">{description}</p></div>{action}</header>;
}
export function Notice({ children, error = false }: { children: React.ReactNode; error?: boolean }) {
  return <div role={error ? 'alert' : 'status'} className={`flex gap-3 rounded-xl border p-4 text-sm leading-relaxed ${error ? 'border-amber-500/25 bg-amber-500/5 text-amber-200' : 'border-cyan-500/20 bg-cyan-500/5 text-cyan-200'}`}><AlertCircle className="mt-0.5 h-4 w-4 shrink-0" /><div>{children}</div></div>;
}
export function EmptyState({ title, description, href, label = 'Create a project' }: { title: string; description: string; href?: string; label?: string }) {
  return <div className="rounded-2xl border border-dashed border-zinc-700 bg-gradient-to-br from-emerald-500/5 via-zinc-900/50 to-cyan-500/5 px-6 py-12 text-center"><div className="mx-auto mb-5 grid h-14 w-14 place-items-center rounded-2xl border border-emerald-500/20 bg-emerald-500/10"><FolderOpen className="h-6 w-6 text-emerald-400" /></div><h3 className="text-xl font-semibold">{title}</h3><p className="mx-auto mt-3 max-w-lg text-sm leading-relaxed text-zinc-400">{description}</p>{href && <Link className="btn-primary mt-6 text-sm" href={href}>{label}<ArrowRight className="ml-2 h-4 w-4" /></Link>}</div>;
}
export function Metric({ label, value, note }: { label: string; value: React.ReactNode; note?: string }) {
  return <div className={panel}><p className="text-sm text-zinc-400">{label}</p><div className="mt-3 text-2xl font-semibold text-zinc-100">{value}</div>{note && <p className="mt-2 text-xs text-zinc-500">{note}</p>}</div>;
}
export function Status({ value }: { value?: string }) { return <span className="inline-flex rounded-full border border-emerald-500/20 bg-emerald-500/10 px-2.5 py-1 text-[11px] font-semibold tracking-wide text-emerald-300">{(value || 'Unavailable').replaceAll('_', ' ')}</span>; }
export function SessionNotice() {
  const w = useWorkspace();
  if (w.loading) return <p className="flex gap-2 p-4 text-zinc-400"><Loader2 className="h-4 w-4 animate-spin" />Loading your workspace…</p>;
  if (w.error) return <Notice error>{w.error}</Notice>;
  if (!w.user) return <Notice><Link className="font-semibold underline" href="/login">Log in</Link> to view your own projects, audits and review status. <Link className="underline" href="/signup">Create an account</Link> if you are new.</Notice>;
  return null;
}
export function ProjectCards({ projects, title = 'Projects Under Verification' }: { projects?: Project[]; title?: string }) {
  const w = useWorkspace();
  const list = projects || w.projects;
  const [projectToDelete, setProjectToDelete] = useState<Project | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  const handleDelete = async (projectId: string) => {
    setDeleting(true);
    setDeleteError('');
    try {
      await authenticatedFetch(`/api/projects/${projectId}`, { method: 'DELETE' });
      setProjectToDelete(null);
      w.refresh();
    } catch (err) {
      setDeleteError((err as Error).message || 'Failed to delete project.');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-semibold">{title}</h2>
        <Link href="/projects" className="flex items-center gap-2 text-sm text-emerald-400 hover:text-emerald-300 transition">
          Manage projects <ArrowRight className="h-4 w-4" />
        </Link>
      </div>
      <p className="text-sm text-zinc-400">Your private project evidence. Review approval does not make a project tradable.</p>
      <SessionNotice />
      {w.user && !w.loading && !w.error && !list.length && (
        <EmptyState title="Your first project starts here" description="Add project details and baseline evidence to begin independent pre-verification." href="/projects" />
      )}

      {/* Confirmation Modal */}
      {projectToDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm animate-in fade-in duration-150">
          <div className="w-full max-w-md rounded-2xl border border-zinc-800 bg-zinc-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3 text-red-400">
                <div className="grid h-10 w-10 place-items-center rounded-xl border border-red-500/20 bg-red-500/10">
                  <Trash2 className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-zinc-100">Delete Project?</h3>
                  <p className="text-xs text-zinc-400">This action is permanent and cannot be undone.</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => { setProjectToDelete(null); setDeleteError(''); }}
                className="text-zinc-500 hover:text-zinc-300 p-1"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <p className="text-sm text-zinc-300 leading-relaxed">
              Are you sure you want to delete <strong className="text-zinc-100 font-semibold">{projectToDelete.name}</strong>
              {projectToDelete.project_code ? ` (${projectToDelete.project_code})` : ''}? 
              All associated farm records, baseline/current evidence uploads, and audits will be permanently removed.
            </p>

            {deleteError && (
              <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-300">
                {deleteError}
              </div>
            )}

            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                disabled={deleting}
                onClick={() => { setProjectToDelete(null); setDeleteError(''); }}
                className="rounded-xl border border-zinc-700 bg-zinc-800 px-4 py-2 text-sm font-medium text-zinc-300 hover:bg-zinc-700 hover:text-white transition"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleting}
                onClick={() => handleDelete(projectToDelete.project_id || (projectToDelete as any).id)}
                className="flex items-center gap-2 rounded-xl bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500 transition disabled:opacity-50"
              >
                {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
                {deleting ? 'Deleting…' : 'Delete Project'}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {list.map(p => {
          const projId = p.project_id || (p as any).id;
          const projectAudits = w.audits.filter(a => a.project_id === projId);
          const audit = projectAudits.sort((a, b) => new Date(b.submitted_at || b.created_at || 0).getTime() - new Date(a.submitted_at || a.created_at || 0).getTime())[0];
          return (
            <article key={projId} className="group overflow-hidden rounded-2xl border border-zinc-800 bg-zinc-900/50 transition hover:border-emerald-500/40">
              <div className="flex h-28 items-center justify-between bg-gradient-to-br from-emerald-500/10 to-cyan-500/5 p-6">
                <div className="flex items-center gap-2.5">
                  <Leaf className="h-9 w-9 text-emerald-400" />
                  {p.project_code && (
                    <span className="font-mono text-[11px] text-emerald-400/90 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-500/20">
                      {p.project_code}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full border border-amber-400/20 bg-zinc-950/80 px-3 py-1 text-xs text-amber-300">
                    NOT TRADABLE
                  </span>
                  {w.user && (
                    <button
                      type="button"
                      onClick={() => { setProjectToDelete(p); setDeleteError(''); }}
                      title={`Delete project "${p.name}"`}
                      aria-label={`Delete project ${p.name}`}
                      className="rounded-full border border-zinc-700/80 bg-zinc-950/90 p-1.5 text-zinc-400 transition hover:border-red-500/50 hover:bg-red-500/10 hover:text-red-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>

              <div className="space-y-4 p-6">
                <div className="flex items-center justify-between gap-2">
                  <Status value={audit?.status || p.status} />
                  {p.project_code && (
                    <span className="text-xs font-mono text-zinc-500">
                      {p.project_code}
                    </span>
                  )}
                </div>
                <h3 className="text-lg font-semibold text-zinc-100">{p.name}</h3>
                <p className="flex gap-2 text-sm text-zinc-400">
                  <MapPin className="h-4 w-4 shrink-0 text-zinc-500" />
                  {p.location || 'Location unavailable'}
                </p>
                <dl className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <dt className="text-zinc-500">Area</dt>
                    <dd className="font-medium text-zinc-200">{p.area_hectares == null ? 'Unavailable' : `${p.area_hectares} ha`}</dd>
                  </div>
                  <div>
                    <dt className="text-zinc-500">Type</dt>
                    <dd className="font-medium text-zinc-200">{p.project_type}</dd>
                  </div>
                  <div>
                    <dt className="text-zinc-500">Evidence score</dt>
                    <dd className="font-medium text-zinc-200">
                      {audit
                        ? (audit.evidence_quality?.quality_score ?? audit.trust_score?.total_score) != null
                          ? `${audit.evidence_quality?.quality_score ?? audit.trust_score?.total_score} / 100`
                          : 'Unavailable'
                        : 'Unavailable'}
                    </dd>
                  </div>
                </dl>

                <div className="flex items-center gap-2 pt-1">
                  <Link
                    href={audit ? `/audit?audit=${audit.audit_id}` : `/audit?project=${projId}`}
                    className="flex flex-1 items-center justify-between rounded-xl border border-zinc-700 px-4 py-2.5 text-sm font-medium text-emerald-300 hover:bg-zinc-800 transition"
                  >
                    <span>{audit ? 'View evidence' : 'Submit evidence'}</span>
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                  {w.user && (
                    <button
                      type="button"
                      onClick={() => { setProjectToDelete(p); setDeleteError(''); }}
                      title="Delete project"
                      className="rounded-xl border border-zinc-800 p-2.5 text-zinc-400 hover:border-red-500/40 hover:bg-red-500/10 hover:text-red-400 transition"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

