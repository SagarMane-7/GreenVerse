"use client";
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { authenticatedFetch } from '@/lib/mrv';
import { getSupabase } from '@/lib/supabase';
type Project = { project_id: string; name: string; area_hectares: number | null; status: string };
type Audit = { audit_id: string; status: string; report_path: string; [key: string]: unknown };
const input = 'w-full rounded border border-zinc-700 bg-zinc-900 p-3';
export default function AuditPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState('');
  const [baseline, setBaseline] = useState<File | null>(null);
  const [current, setCurrent] = useState<File | null>(null);
  const [result, setResult] = useState<Audit | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [name, setName] = useState('');
  const [area, setArea] = useState('');
  const [location, setLocation] = useState('');
  const [projectType, setProjectType] = useState('');
  const [auditId, setAuditId] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [species, setSpecies] = useState('');
  const [startDate, setStartDate] = useState('');
  const [methodology, setMethodology] = useState('');
  const [boundary, setBoundary] = useState('');
  async function loadProjects() {
    try { setProjects((await (await authenticatedFetch('/api/projects')).json()).projects); }
    catch (e) { setError((e as Error).message); }
  }
  useEffect(() => { void loadProjects(); }, []);
  async function createProject(event: React.FormEvent) {
    event.preventDefault(); setBusy(true); setError('');
    try {
      const response = await authenticatedFetch('/api/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, location: location || null, project_type: projectType, area_hectares: area ? Number(area) : null, latitude: latitude ? Number(latitude) : null, longitude: longitude ? Number(longitude) : null, species: species || null, start_date: startDate || null, methodology: methodology || null, boundary: boundary ? JSON.parse(boundary) : null }) });
      const data = await response.json(); setProjectId(data.project.project_id); await loadProjects();
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }
  async function analyze(event: React.FormEvent) {
    event.preventDefault(); if (!baseline || !current || !projectId) return;
    setBusy(true); setError(''); setResult(null);
    try {
      const body = new FormData(); body.append('previous_image', baseline); body.append('current_image', current); body.append('project_id', projectId);
      setResult(await (await authenticatedFetch('/api/audit/analyze', { method: 'POST', body })).json());
    } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }
  async function download(kind: string) {
    if (!result) return;
    try {
      const path = kind === 'report' ? `/api/audit/report/${result.report_path}` : `/api/audit/${result.audit_id}/assets/${kind}`;
      const blob = await (await authenticatedFetch(path)).blob(); const url = URL.createObjectURL(blob);
      const link = document.createElement('a'); link.href = url; link.download = `${result.audit_id}-${kind}.${blob.type === 'application/pdf' ? 'pdf' : blob.type === 'image/png' ? 'png' : blob.type === 'image/tiff' ? 'tiff' : blob.type === 'image/webp' ? 'webp' : 'jpg'}`; link.click(); URL.revokeObjectURL(url);
    } catch (e) { setError((e as Error).message); }
  }
  return <div className="max-w-5xl mx-auto px-6 py-28 space-y-8">
    <h1 className="text-3xl font-bold">GreenVerse: AI-based Digital Carbon Credit Verification and Validation System</h1>
    <p>Digital MRV within GreenTrade. Automated image analysis supplies pre-verification evidence; it does not issue verified carbon credits.</p>
    <nav className="flex gap-5"><Link href="/login">Log in</Link><Link href="/signup">Sign up</Link><Link href="/review">Reviewer queue</Link>
      <button onClick={async () => { try { const { error } = await getSupabase().auth.signOut(); if (error) throw error; setProjects([]); setResult(null); setProjectId(''); } catch(e) { setError((e as Error).message); } }}>Log out</button></nav>
    {error && <p role="alert" className="rounded border border-amber-600 p-4 text-amber-300">{error}</p>}
    <details className="border border-zinc-700 p-5 rounded"><summary>Create an owned project</summary>
      <form onSubmit={createProject} className="grid gap-3 mt-4">
        <label>Project name<input className={input} required value={name} onChange={e=>setName(e.target.value)} /></label>
        <label>Project type<input className={input} required value={projectType} onChange={e=>setProjectType(e.target.value)} /></label>
        <label>Location, if known<input className={input} value={location} onChange={e=>setLocation(e.target.value)} /></label>
        <label>Area in hectares, if measured<input className={input} type="number" min="0.000001" step="any" value={area} onChange={e=>setArea(e.target.value)} /></label>
        <details><summary>Optional project evidence</summary><div className="grid gap-3 mt-3">
          <label>Latitude<input className={input} type="number" min="-90" max="90" step="any" value={latitude} onChange={e=>setLatitude(e.target.value)} /></label>
          <label>Longitude<input className={input} type="number" min="-180" max="180" step="any" value={longitude} onChange={e=>setLongitude(e.target.value)} /></label>
          <label>Species<input className={input} value={species} onChange={e=>setSpecies(e.target.value)} /></label>
          <label>Project start date<input className={input} type="date" value={startDate} onChange={e=>setStartDate(e.target.value)} /></label>
          <label>Proposed methodology<input className={input} value={methodology} onChange={e=>setMethodology(e.target.value)} /></label>
          <label>Boundary ring: JSON longitude/latitude pairs, closing point repeated<textarea className={input} value={boundary} onChange={e=>setBoundary(e.target.value)} /></label>
        </div></details>
        <button disabled={busy} className="bg-emerald-700 rounded p-3">Save project</button>
      </form>
    </details>
    <form onSubmit={analyze} className="grid gap-5">
      <label>Owned project<select className={input} required value={projectId} onChange={e=>setProjectId(e.target.value)}><option value="">Select a project</option>{projects.map(p=><option key={p.project_id} value={p.project_id}>{p.name} ({p.project_id})</option>)}</select></label>
      <label>Baseline image<input className={input} type="file" required accept="image/jpeg,image/png,image/webp,image/tiff" onChange={e=>setBaseline(e.target.files?.[0] || null)} /></label>
      <label>Current image<input className={input} type="file" required accept="image/jpeg,image/png,image/webp,image/tiff" onChange={e=>setCurrent(e.target.files?.[0] || null)} /></label>
      <button disabled={busy || !projectId} className="rounded p-3 bg-emerald-700 disabled:opacity-50">{busy ? 'Processing request…' : 'Analyze and persist evidence'}</button>
    </form>
    <form className="flex gap-3" onSubmit={async e=>{ e.preventDefault(); setError(''); try { setResult(await (await authenticatedFetch(`/api/audit/${encodeURIComponent(auditId)}`)).json()); } catch(err) { setError((err as Error).message); } }}>
      <input className={input} aria-label="Saved audit ID" placeholder="Saved audit ID" value={auditId} onChange={e=>setAuditId(e.target.value)} required /><button>Load saved audit</button>
    </form>
    {result && <section className="space-y-5"><h2 className="text-xl">Audit {result.audit_id} — {result.status}</h2>
      <p>Missing GPS or capture times require manual evidence. RGB vegetation coverage is a color heuristic, not biomass. Unregistered comparisons have low confidence. Carbon remains unavailable without scientific inputs.</p>
      <div className="flex flex-wrap gap-4">{['report','baseline','current','heatmap','ela','satellite','baseline_mask','current_mask','baseline_overlay','current_overlay'].map(kind=><button className="border p-3 rounded" key={kind} onClick={()=>download(kind)}>Download {kind.replaceAll('_',' ')}</button>)}</div>
      {Object.entries(result).filter(([key])=>!['success','report_path'].includes(key)).map(([key,value])=><details key={key} open={['vegetation_change','carbon_estimation','trust_score','gps_validation','timestamp_validation'].includes(key)} className="border border-zinc-800 rounded p-4"><summary>{key === 'trust_score' ? 'Pre-verification evidence score' : key.replaceAll('_',' ')}</summary><pre className="whitespace-pre-wrap break-words text-sm mt-3">{value == null ? 'Unavailable' : typeof value === 'object' ? JSON.stringify(value,null,2) : String(value)}</pre></details>)}
    </section>}
  </div>;
}
