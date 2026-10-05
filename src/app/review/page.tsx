"use client";
import { useEffect, useState } from 'react';
import { authenticatedFetch } from '@/lib/mrv';
type Audit = { audit_id: string; project_id: string; status: string };
export default function ReviewPage() {
  const [audits, setAudits] = useState<Audit[]>([]);
  const [error, setError] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  async function load() {
    try { setAudits((await (await authenticatedFetch('/api/audit/queue')).json()).audits); }
    catch (e) { setError((e as Error).message); }
  }
  useEffect(() => { void load(); }, []);
  async function decide(id: string, decision: string) {
    setBusy(true); setError('');
    try {
      await authenticatedFetch(`/api/audit/${id}/review`, { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({decision, reason}) });
      await load();
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }
  return <main className="max-w-5xl mx-auto px-6 py-28 space-y-6"><h1 className="text-3xl">Independent evidence review</h1>
    <p>Approval records a reviewer decision. It does not establish a carbon quantity or authorize minting.</p>
    {error && <p role="alert">{error}</p>}
    <label>Decision rationale<textarea className="w-full bg-zinc-900 border p-3" minLength={10} maxLength={3000} value={reason} onChange={e=>setReason(e.target.value)} /></label>
    {audits.map(a=><section className="border p-5 space-y-3" key={a.audit_id}><p>{a.audit_id} — {a.project_id}</p>
      <details><summary>Persisted evidence</summary><pre className="whitespace-pre-wrap text-sm">{JSON.stringify(a,null,2)}</pre></details>
      {['APPROVED','REJECTED'].map(d=><button className="border rounded p-3 mr-4 disabled:opacity-50" disabled={busy || reason.length<10} key={d} onClick={()=>decide(a.audit_id,d)}>{d}</button>)}
    </section>)}
    {!audits.length && <p>No audits loaded for review.</p>}
  </main>;
}
