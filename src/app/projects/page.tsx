"use client";
import { useState } from 'react';
import Link from 'next/link';
import { Plus, FolderOpen, MapPin, Leaf, ArrowRight } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace';
import { authenticatedFetch } from '@/lib/mrv';
import { PageHeading, ProjectCards, Notice, panel, field } from '@/components/PlatformUI';
export default function Projects() {
 const w=useWorkspace(); const [open,setOpen]=useState(false); const [busy,setBusy]=useState(false); const [error,setError]=useState(''); const [created,setCreated]=useState('');
 async function create(e:React.FormEvent<HTMLFormElement>) {
  e.preventDefault();setBusy(true);setError('');setCreated('');
  const values=new FormData(e.currentTarget); const text=(key:string)=>String(values.get(key)||'').trim(); const number=(key:string)=>text(key)?Number(text(key)):null;
  try {const data=await (await authenticatedFetch('/api/projects',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:text('name'),project_type:text('project_type'),location:text('location')||null,area_hectares:number('area'),latitude:number('latitude'),longitude:number('longitude'),species:text('species')||null,start_date:text('start_date')||null,methodology:text('methodology')||null,boundary:text('boundary')?JSON.parse(text('boundary')):null})})).json();setCreated(data.project.project_id);w.refresh();setOpen(false);}catch(err){setError((err as Error).message);}finally{setBusy(false);}
 }
 return <main className="mx-auto max-w-7xl px-5 py-10 md:px-8"><PageHeading eyebrow="GreenVerse MRV / Workspace" title="Your Projects" description="Build an evidence trail from your first baseline to independent review. Every project belongs to your authenticated account." action={<button onClick={()=>setOpen(!open)} className="btn-primary gap-2"><Plus size={18}/>New project</button>} />
  {error&&<Notice error>{error}</Notice>}{created&&<div className="mb-6"><Notice>Project saved. <Link className="underline" href={`/audit?project=${created}`}>Upload baseline and current evidence</Link>.</Notice></div>}
  {open&&<form onSubmit={create} className={`${panel} mb-8 space-y-6`}><div className="flex items-center gap-3"><FolderOpen className="text-emerald-400"/><div><h2 className="text-xl font-semibold">Create a project</h2><p className="text-sm text-zinc-500">Use known project facts. Leave unknown measurements blank.</p></div></div><div className="grid gap-5 md:grid-cols-2">
   <label className="space-y-2 text-sm">Project name<input name="name" required maxLength={200} className={field} placeholder="Name of your project" /></label>
   <label className="space-y-2 text-sm">Project type<input name="project_type" required maxLength={100} className={field} placeholder="e.g. Forest restoration" /></label>
   <label className="space-y-2 text-sm">Location<input name="location" maxLength={500} className={field} placeholder="Locality, region, country — if known" /></label>
   <label className="space-y-2 text-sm">Measured area (hectares)<input name="area" type="number" min="0.000001" step="any" className={field} placeholder="Leave blank if unavailable" /></label>
   <label className="space-y-2 text-sm">Latitude<input name="latitude" type="number" min="-90" max="90" step="any" className={field} /></label>
   <label className="space-y-2 text-sm">Longitude<input name="longitude" type="number" min="-180" max="180" step="any" className={field} /></label>
   <label className="space-y-2 text-sm">Species, if known<input name="species" maxLength={500} className={field} /></label>
   <label className="space-y-2 text-sm">Project start date<input name="start_date" type="date" className={field} /></label>
  </div><label className="block space-y-2 text-sm">Proposed methodology<input name="methodology" maxLength={500} className={field} placeholder="A methodology name alone does not authorize carbon issuance" /></label><details className="text-sm text-zinc-400"><summary className="cursor-pointer">Optional project boundary</summary><label className="mt-3 block">Closed ring of [longitude, latitude] pairs<textarea name="boundary" className={`${field} mt-2`} rows={3} placeholder="Paste your measured boundary coordinates as JSON" /></label></details><div className="flex flex-wrap gap-3"><button disabled={busy||!w.user} className="btn-primary disabled:opacity-40">{busy?'Saving project…':'Save project'}</button><button type="button" onClick={()=>setOpen(false)} className="btn-secondary">Cancel</button></div>{!w.user&&<Notice>Log in before saving a project.</Notice>}</form>}
  <ProjectCards title="Project evidence workspace" />
 </main>;
}
