"use client";
import Link from 'next/link';
import { ArrowUpRight, ScanLine, Leaf, FolderOpen, ShieldCheck } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace';
import { PageHeading, Metric, ProjectCards, Status, EmptyState, panel } from '@/components/PlatformUI';
export default function Dashboard() {
  const w = useWorkspace();
  const available = !!w.user && !w.error && !w.loading;

  return (
    <main className="mx-auto max-w-7xl px-5 py-10 md:px-8">
      <PageHeading 
        eyebrow="GreenTrade / Overview" 
        title="Your climate workspace" 
        description="Projects, evidence and independent review — connected in one place." 
        action={<Link href="/audit" className="btn-primary gap-2"><ScanLine size={18}/>Start an audit</Link>} 
      />

      <section className="relative mb-8 overflow-hidden rounded-2xl border border-emerald-500/20 bg-zinc-900/50 p-6 flex items-center justify-between flex-wrap gap-4">
        <div>
            <h2 className="text-xl font-semibold text-emerald-400 flex items-center gap-2"><Leaf size={20}/> GreenVerse Farm Verification</h2>
            <p className="mt-1 text-sm text-zinc-400">Manage and verify farm evidence.</p>
        </div>
        <div className="flex gap-3">
            <Link href="/audit" className="btn-primary bg-emerald-600 hover:bg-emerald-700 text-white border-0 gap-2"><ScanLine size={16}/>Start New Audit</Link>
            <Link href="#recent-audits" className="px-4 py-2 rounded-xl border border-zinc-700 hover:bg-zinc-800 text-sm font-medium transition-colors">View Audits</Link>
        </div>
      </section>

      <div className="mb-10 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Metric label="Your projects" value={available ? w.projects.length : '—'} note="Owned project records"/>
        <Metric label="Evidence audits" value={available ? w.audits.length : '—'} note="Persisted analysis snapshots"/>
        <Metric label="Awaiting review" value={available ? w.audits.filter(a => a.status === 'NEEDS_REVIEW').length : '—'} note="Independent decision required"/>
        <Metric label="Issued carbon credits" value="Unavailable" note="Methodology and issuance required"/>
      </div>

      <ProjectCards/>

      <section id="recent-audits" className="mt-10 space-y-5">
        <h2 className="text-xl font-semibold">Recent audit activity</h2>
        {available && !w.audits.length ? (
          <EmptyState title="No audit activity yet" description="Submit a pair of real project images to begin building your evidence history." href="/audit" label="Open audit system"/>
        ) : (
          <div className="space-y-3">
            {w.audits.slice(0, 6).map(a => (
              <Link href={`/audit?audit=${a.audit_id}`} key={a.audit_id} className={`${panel} flex flex-wrap items-center justify-between gap-4 hover:border-emerald-500/30`}>
                <div>
                  <p className="font-medium">{a.project?.name || a.project_id}</p>
                  <p className="mt-1 text-xs text-zinc-500">{a.created_at} · {a.audit_id}</p>
                </div>
                <Status value={a.status}/>
              </Link>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
