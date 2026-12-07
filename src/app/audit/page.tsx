"use client";

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Upload, Camera, ArrowRight, CheckCircle, AlertTriangle, Loader2, TrendingUp, Leaf, MapPin, Download, Save, FileText, FileCheck } from 'lucide-react';
import { authenticatedFetch } from '@/lib/mrv';
import { getSupabase } from '@/lib/supabase';
import { useWorkspace } from '@/lib/workspace';

type Project = { project_id: string; project_code?: string; name: string; area_hectares: number | null; status: string; species?: string; };
type Audit = { audit_id: string; status: string; report_path?: string; [key: string]: any };

const inputClass = 'w-full rounded-xl border border-zinc-700 bg-zinc-900/50 p-4 text-zinc-100 focus:outline-none focus:ring-2 focus:ring-emerald-500/50';

export default function AuditPage() {
    const router = useRouter();
    const workspace = useWorkspace();
    const [projects, setProjects] = useState<Project[]>([]);
    const [projectId, setProjectId] = useState('');
    
    // Create project state
    const [name, setName] = useState('');
    const [area, setArea] = useState('');
    const [location, setLocation] = useState('');
    const [projectType, setProjectType] = useState('Farm');
    const [species, setSpecies] = useState('');
    const [customSpecies, setCustomSpecies] = useState('');
    
    // Advanced fields
    const [latitude, setLatitude] = useState('');
    const [longitude, setLongitude] = useState('');
    const [startDate, setStartDate] = useState('');
    const [methodology, setMethodology] = useState('');
    const [boundary, setBoundary] = useState('');
    
    // Images
    const [baseline, setBaseline] = useState<File | null>(null);
    const [baselinePreview, setBaselinePreview] = useState<string | null>(null);
    const [current, setCurrent] = useState<File | null>(null);
    const [currentPreview, setCurrentPreview] = useState<string | null>(null);
    
    // State
    const [result, setResult] = useState<Audit | null>(null);
    const [error, setError] = useState('');
    const [busy, setBusy] = useState(false);
    const [auditId, setAuditId] = useState('');
    const [submittingReview, setSubmittingReview] = useState(false);

    async function loadProjects() {
        try { 
            const res = await authenticatedFetch('/api/projects');
            if (res.ok) {
                const data = await res.json();
                setProjects(data.projects || []); 
            }
        } catch (e) { 
            console.error(e);
        }
    }

    useEffect(() => { void loadProjects(); }, []);

    useEffect(() => {
        return () => {
            if (baselinePreview?.startsWith('blob:')) URL.revokeObjectURL(baselinePreview);
            if (currentPreview?.startsWith('blob:')) URL.revokeObjectURL(currentPreview);
        };
    }, [baselinePreview, currentPreview]);

    const readScaledPreview = async (file: File) => {
        const originalUrl = URL.createObjectURL(file);
        try {
            const img = new Image();
            const src = await new Promise<string>((resolve, reject) => {
                img.onload = () => {
                    const maxSide = 1200;
                    const scale = Math.min(maxSide / img.width, maxSide / img.height, 1);
                    const width = Math.max(1, Math.round(img.width * scale));
                    const height = Math.max(1, Math.round(img.height * scale));
                    const canvas = document.createElement('canvas');
                    canvas.width = width;
                    canvas.height = height;
                    const ctx = canvas.getContext('2d');
                    if (!ctx) {
                        reject(new Error('Canvas not supported'));
                        return;
                    }
                    ctx.drawImage(img, 0, 0, width, height);
                    canvas.toBlob((blob) => {
                        if (!blob) {
                            reject(new Error('Preview generation failed'));
                            return;
                        }
                        const previewUrl = URL.createObjectURL(blob);
                        resolve(previewUrl);
                    }, 'image/jpeg', 0.72);
                };
                img.onerror = () => reject(new Error('Image preview failed'));
                img.src = originalUrl;
            });
            return src;
        } finally {
            URL.revokeObjectURL(originalUrl);
        }
    };

    const handleBaselineUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;
        if (baselinePreview?.startsWith('blob:')) URL.revokeObjectURL(baselinePreview);
        setBaseline(file);
        setResult(null);
        try {
            const preview = await readScaledPreview(file);
            setBaselinePreview(preview);
        } catch (error) {
            console.error(error);
            setBaselinePreview(null);
        }
    };

    const handleCurrentUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;
        if (currentPreview?.startsWith('blob:')) URL.revokeObjectURL(currentPreview);
        setCurrent(file);
        setResult(null);
        try {
            const preview = await readScaledPreview(file);
            setCurrentPreview(preview);
        } catch (error) {
            console.error(error);
            setCurrentPreview(null);
        }
    };

    async function createProject(event: React.FormEvent) {
        event.preventDefault(); 
        setBusy(true); 
        setError('');
        try {
            const response = await authenticatedFetch('/api/projects', { 
                method: 'POST', 
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    name, 
                    location: location || null, 
                    project_type: projectType, 
                    area_hectares: area ? Number(area) : null, 
                    latitude: latitude ? Number(latitude) : null, 
                    longitude: longitude ? Number(longitude) : null, 
                    species: species === 'Other' ? customSpecies : species, 
                    start_date: startDate || null, 
                    methodology: methodology || null, 
                    boundary: boundary ? JSON.parse(boundary) : null 
                }) 
            });
            const data = await response.json(); 
            if (!response.ok) throw new Error(data.error || 'Failed to create farm');
            setProjectId(data.project.project_id); 
            await loadProjects();
            // Reset fields
            setName(''); setArea(''); setLocation(''); setSpecies('');
        } catch (e) { 
            setError((e as Error).message); 
        } finally { 
            setBusy(false); 
        }
    }

    async function analyze(event?: React.FormEvent) {
        if (event) event.preventDefault(); 
        if (!baseline || !current || !projectId) {
            setError("Please select a farm and upload both images.");
            return;
        }
        
        setBusy(true); 
        setError(''); 
        setResult(null);
        
        try {
            const body = new FormData(); 
            body.append('previous_image', baseline); 
            body.append('current_image', current); 
            body.append('project_id', projectId);
            
            const res = await authenticatedFetch('/api/audit/analyze', { method: 'POST', body });
            const data = await res.json();
            
            if (!res.ok) throw new Error(data.error || 'Analysis failed');
            setResult(data);
        } catch (e) { 
            setError((e as Error).message); 
        } finally { 
            setBusy(false); 
        }
    }

    async function download(kind: string) {
        if (!result) return;
        try {
            const path = kind === 'report' ? `/api/audit/report/${result.report_path}` : `/api/audit/${result.audit_id}/assets/${kind}`;
            const res = await authenticatedFetch(path);
            if (!res.ok) throw new Error("Could not download file");
            const blob = await res.blob(); 
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a'); 
            link.href = url; 
            const ext = blob.type === 'application/pdf' ? 'pdf' : blob.type.split('/')[1] || 'jpg';
            link.download = `${result.audit_id}-${kind}.${ext}`; 
            link.click(); 
            window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        } catch (e) { 
            setError((e as Error).message); 
        }
    }

    async function submitForReview() {
        if (!result) return;
        setSubmittingReview(true);
        try {
            const response = await authenticatedFetch(`/api/audit/${result.audit_id}/submit`, { method: 'POST' });
            const submitted = await response.json();
            setResult(submitted);
            await loadProjects();
            workspace.refresh();
            router.push('/portfolio');
        } catch (e) {
            setError((e as Error).message);
        } finally {
            setSubmittingReview(false);
        }
    }

    return (
        <div className="min-h-screen bg-zinc-950 text-zinc-100 pt-24 pb-12 px-4">
            <div className="max-w-6xl mx-auto space-y-8">
                
                {/* Header */}
                <div className="text-center mb-12">
                    <h1 className="text-4xl md:text-5xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent mb-4">
                        Farm Evidence Analysis
                    </h1>
                    <p className="text-zinc-400 text-lg max-w-2xl mx-auto mb-6">
                        Automated digital MRV. Upload "Before" and "After" imagery of your farm to verify vegetation growth and persist evidence for review.
                    </p>
                    <nav className="flex justify-center gap-5 text-sm font-medium">
                        <Link href="/portfolio" className="text-emerald-400 hover:text-emerald-300">My Portfolio</Link>
                        <Link href="/review" className="text-cyan-400 hover:text-cyan-300">Reviewer Queue</Link>
                        <button className="text-zinc-400 hover:text-zinc-300" onClick={async () => { await getSupabase().auth.signOut(); router.push('/login'); }}>Log out</button>
                    </nav>
                </div>

                {error && (
                    <div className="bg-red-500/10 border border-red-500/30 text-red-400 p-4 rounded-xl flex items-center gap-3">
                        <AlertTriangle className="w-5 h-5 flex-shrink-0" />
                        <p>{error}</p>
                    </div>
                )}

                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                    
                    {/* Left Column: Farm Selection & Creation */}
                    <div className="lg:col-span-1 space-y-6">
                        
                        <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl p-6">
                            <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
                                <MapPin className="w-5 h-5 text-emerald-400" />
                                Select Farm
                            </h2>
                            <select 
                                className={inputClass} 
                                value={projectId} 
                                onChange={e => setProjectId(e.target.value)}
                            >
                                <option value="">Select a farm / project</option>
                                {projects.map(p => (
                                    <option key={p.project_id} value={p.project_id}>{p.name} — {p.project_code || p.project_id}</option>
                                ))}
                            </select>
                        </div>

                        <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl p-6">
                            <h2 className="text-xl font-bold mb-4">Or Create New Farm</h2>
                            <form onSubmit={createProject} className="space-y-4">
                                <div>
                                    <label className="block text-sm text-zinc-400 mb-1">Farm Name</label>
                                    <input className={inputClass} required value={name} onChange={e=>setName(e.target.value)} placeholder="e.g. North Valley Farm" />
                                </div>
                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-sm text-zinc-400 mb-1">Crop Type</label>
                                        <select required className={inputClass} value={species} onChange={e=>setSpecies(e.target.value)}>
                                            <option value="">Select Crop Type</option>
                                            <option value="Rice">Rice</option>
                                            <option value="Wheat">Wheat</option>
                                            <option value="Maize">Maize</option>
                                            <option value="Cotton">Cotton</option>
                                            <option value="Sugarcane">Sugarcane</option>
                                            <option value="Soybean">Soybean</option>
                                            <option value="Groundnut">Groundnut</option>
                                            <option value="Tree Plantation">Tree Plantation</option>
                                            <option value="Mango">Mango</option>
                                            <option value="Coconut">Coconut</option>
                                            <option value="Other">Other</option>
                                        </select>
                                        {species === 'Other' && (
                                            <input className={inputClass + " mt-2"} required value={customSpecies} onChange={e=>setCustomSpecies(e.target.value)} placeholder="Specify crop type" />
                                        )}
                                    </div>
                                    <div>
                                        <label className="block text-sm text-zinc-400 mb-1">Area (ha)</label>
                                        <input className={inputClass} type="number" min="0.000001" step="any" value={area} onChange={e=>setArea(e.target.value)} placeholder="e.g. 50" />
                                    </div>
                                </div>
                                <div>
                                    <label className="block text-sm text-zinc-400 mb-1">Location</label>
                                    <input className={inputClass} value={location} onChange={e=>setLocation(e.target.value)} placeholder="e.g. Iowa, USA" />
                                </div>

                                <details className="group border border-zinc-800 rounded-xl">
                                    <summary className="p-4 cursor-pointer font-medium text-sm text-zinc-300 hover:text-white flex justify-between items-center">
                                        Advanced Technical Details
                                        <span className="group-open:rotate-180 transition-transform">▼</span>
                                    </summary>
                                    <div className="p-4 pt-0 space-y-4 border-t border-zinc-800 mt-2">
                                        <div className="grid grid-cols-2 gap-4">
                                            <div>
                                                <label className="block text-xs text-zinc-400 mb-1">Latitude</label>
                                                <input className={inputClass + ' p-2 text-sm'} type="number" step="any" value={latitude} onChange={e=>setLatitude(e.target.value)} />
                                            </div>
                                            <div>
                                                <label className="block text-xs text-zinc-400 mb-1">Longitude</label>
                                                <input className={inputClass + ' p-2 text-sm'} type="number" step="any" value={longitude} onChange={e=>setLongitude(e.target.value)} />
                                            </div>
                                        </div>
                                        <div>
                                            <label className="block text-xs text-zinc-400 mb-1">Methodology</label>
                                            <input className={inputClass + ' p-2 text-sm'} value={methodology} onChange={e=>setMethodology(e.target.value)} />
                                        </div>
                                    </div>
                                </details>

                                <button disabled={busy} className="w-full bg-zinc-800 hover:bg-zinc-700 text-white p-3 rounded-xl transition-colors disabled:opacity-50 flex justify-center items-center gap-2">
                                    <Save className="w-4 h-4" /> Save Farm
                                </button>
                            </form>
                        </div>
                        
                        <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl p-6">
                             <h2 className="text-xl font-bold mb-4">Load Saved Audit</h2>
                             <form className="flex gap-3" onSubmit={async e=>{ e.preventDefault(); setError(''); try { const res = await authenticatedFetch(`/api/audit/${encodeURIComponent(auditId)}`); if (!res.ok) throw new Error("Audit not found"); setResult(await res.json()); } catch(err) { setError((err as Error).message); } }}>
                                <input className={inputClass + ' p-3'} placeholder="GRV-EVD-..." value={auditId} onChange={e=>setAuditId(e.target.value)} required />
                                <button className="bg-zinc-800 p-3 rounded-xl hover:bg-zinc-700 whitespace-nowrap">Load</button>
                             </form>
                        </div>

                    </div>

                    {/* Right Column: Imagery & Analysis */}
                    <div className="lg:col-span-2 space-y-8">
                        
                        {!result ? (
                            <div className="bg-zinc-900/50 border border-zinc-800 rounded-3xl p-8 backdrop-blur-md">
                                <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
                                    <Camera className="w-6 h-6 text-emerald-400" /> Upload Imagery
                                </h2>
                                
                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mb-8">
                                    <div className="border-2 border-dashed border-zinc-700 rounded-2xl h-64 relative hover:bg-zinc-800/30 transition-colors flex flex-col items-center justify-center overflow-hidden group">
                                        <input type="file" accept="image/*" onChange={handleBaselineUpload} className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10" />
                                        {baselinePreview ? (
                                            <>
                                                <img src={baselinePreview} alt="Baseline" className="absolute inset-0 w-full h-full object-cover" />
                                                <div className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                                    <p className="text-white font-medium">Change Before Image</p>
                                                </div>
                                            </>
                                        ) : (
                                            <div className="text-center p-4">
                                                <Upload className="w-8 h-8 text-zinc-500 mx-auto mb-2" />
                                                <p className="text-zinc-300 font-medium mb-1">Before Image</p>
                                                <p className="text-zinc-500 text-sm">Upload baseline photo</p>
                                            </div>
                                        )}
                                    </div>
                                    <div className="border-2 border-dashed border-zinc-700 rounded-2xl h-64 relative hover:bg-zinc-800/30 transition-colors flex flex-col items-center justify-center overflow-hidden group">
                                        <input type="file" accept="image/*" onChange={handleCurrentUpload} className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10" />
                                        {currentPreview ? (
                                            <>
                                                <img src={currentPreview} alt="Current" className="absolute inset-0 w-full h-full object-cover" />
                                                <div className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                                    <p className="text-white font-medium">Change After Image</p>
                                                </div>
                                            </>
                                        ) : (
                                            <div className="text-center p-4">
                                                <Upload className="w-8 h-8 text-zinc-500 mx-auto mb-2" />
                                                <p className="text-zinc-300 font-medium mb-1">After Image</p>
                                                <p className="text-zinc-500 text-sm">Upload recent photo</p>
                                            </div>
                                        )}
                                    </div>
                                </div>
                                
                                <button
                                    onClick={() => analyze()}
                                    disabled={busy || !projectId || !baseline || !current}
                                    className="w-full bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 disabled:opacity-50 disabled:grayscale text-white font-bold py-5 px-8 rounded-2xl shadow-lg shadow-emerald-900/20 flex items-center justify-center gap-3 transition-all"
                                >
                                    {busy ? (
                                        <><Loader2 className="w-6 h-6 animate-spin" /> Processing Evidence & Heatmaps...</>
                                    ) : (
                                        <><TrendingUp className="w-6 h-6" /> Analyze & Persist Evidence</>
                                    )}
                                </button>
                            </div>
                        ) : (
                            <div className="bg-zinc-900/80 border border-emerald-500/30 rounded-3xl p-8 backdrop-blur-md relative overflow-hidden animate-in fade-in slide-in-from-bottom-4 duration-500">
                                <div className="absolute top-0 right-0 p-4 opacity-10 pointer-events-none">
                                    <Leaf className="w-48 h-48 text-emerald-500" />
                                </div>
                                
                                <div className="relative z-10 space-y-8">
                                    <div className="flex items-start justify-between">
                                        <div className="flex items-center gap-3">
                                            <div className="bg-emerald-500/20 p-3 rounded-xl">
                                                <CheckCircle className="w-8 h-8 text-emerald-400" />
                                            </div>
                                            <div>
                                                <h2 className="text-3xl font-bold text-white">Analysis Complete</h2>
                                                <p className="text-emerald-400 font-mono mt-1">{result.audit_id || 'Evidence Generated'}</p>
                                            </div>
                                        </div>
                                        <div className="text-right">
                                            <p className="text-zinc-400 text-sm uppercase tracking-wider mb-1">Status</p>
                                            <p className={`px-3 py-1 rounded-full font-medium ${result.status.includes('INVALID') || result.status.includes('DUPLICATE') ? 'bg-red-500/20 text-red-400' : 'bg-emerald-500/20 text-emerald-300'}`}>{result.status}</p>
                                        </div>
                                    </div>
                                    
                                    {result.reason && (
                                        <div className={`p-4 rounded-xl border ${result.status.includes('INVALID') || result.status.includes('DUPLICATE') ? 'bg-red-500/10 border-red-500/20 text-red-300' : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300'}`}>
                                            <p className="font-medium">{result.reason}</p>
                                        </div>
                                    )}
                                    
                                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                                        <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700 lg:col-span-3 grid grid-cols-2 md:grid-cols-4 gap-4">
                                            <div>
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider">Before Image</p>
                                                <p className="text-sm text-white mt-1">Capture: {result.baseline_metadata?.timestamp?.best_timestamp ? new Date(result.baseline_metadata.timestamp.best_timestamp).toLocaleDateString() : 'Unavailable'}</p>
                                                <p className="text-sm text-zinc-400">Quality: {result.image_quality?.baseline?.classification || 'Unavailable'}</p>
                                            </div>
                                            <div>
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider">After Image</p>
                                                <p className="text-sm text-white mt-1">Capture: {result.current_metadata?.timestamp?.best_timestamp ? new Date(result.current_metadata.timestamp.best_timestamp).toLocaleDateString() : 'Unavailable'}</p>
                                                <p className="text-sm text-zinc-400">Quality: {result.image_quality?.current?.classification || 'Unavailable'}</p>
                                            </div>
                                            <div>
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider">Validation</p>
                                                <p className="text-sm text-white mt-1">Scene: {result.image_validation || 'AGRICULTURAL_SCENE'}</p>
                                                <p className="text-sm text-zinc-400">GPS: {result.gps_validation?.status || 'Unavailable'}</p>
                                                <p className="text-sm text-zinc-400">Crop Match: {result.crop_consistency || 'UNCERTAIN'}</p>
                                            </div>
                                            <div>
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider">Evidence Code</p>
                                                <p className="text-sm text-emerald-400 font-mono mt-1">{result.evidence_code || result.audit_id}</p>
                                            </div>
                                        </div>

                                        {result.vegetation_change ? (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Vegetation Cover</p>
                                                <div className="text-2xl font-mono text-emerald-400 font-bold">
                                                    {result.vegetation_change.current_vegetation_percent !== undefined 
                                                        ? `${result.vegetation_change.current_vegetation_percent.toFixed(1)}%` 
                                                        : (result.vegetation_change.current_green_ratio ? `${(result.vegetation_change.current_green_ratio * 100).toFixed(1)}%` : 'Unavailable')}
                                                </div>
                                                <div className="text-xs text-zinc-500 mt-1">
                                                    Change: {result.vegetation_change.vegetation_change_percent !== undefined 
                                                        ? `${result.vegetation_change.vegetation_change_percent > 0 ? '+' : ''}${result.vegetation_change.vegetation_change_percent.toFixed(1)} pp` 
                                                        : 'Unavailable'}
                                                </div>
                                                <div className="text-xs text-zinc-500 mt-1">
                                                    Analysis Type: {result.spectral_analysis?.baseline?.analysis_type || 'RGB_BASED_ANALYSIS'}
                                                </div>
                                            </div>
                                        ) : (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Vegetation Cover</p>
                                                <div className="text-lg font-mono text-zinc-400 font-bold">NOT ANALYZED</div>
                                            </div>
                                        )}
                                        {result.carbon_estimation ? (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Carbon Status</p>
                                                <div className="text-2xl font-mono text-white font-bold">
                                                    {result.carbon_estimation.estimated_carbon_change !== undefined && result.carbon_estimation.estimated_carbon_change !== null
                                                        ? `${result.carbon_estimation.estimated_carbon_change > 0 ? '+' : ''}${result.carbon_estimation.estimated_carbon_change} tons` 
                                                        : 'Methodology Required'}
                                                </div>
                                                <div className="text-xs text-zinc-500 mt-1">{result.carbon_estimation.estimated_carbon_change !== undefined && result.carbon_estimation.estimated_carbon_change !== null ? 'Based on area + coverage' : 'Estimated tCO2e: Unavailable'}</div>
                                            </div>
                                        ) : (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Carbon Status</p>
                                                <div className="text-lg font-mono text-zinc-400 font-bold">NOT ANALYZED</div>
                                            </div>
                                        )}
                                        {result.evidence_quality ? (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Evidence Quality</p>
                                                <div className="text-2xl font-mono text-cyan-400 font-bold">
                                                    {result.evidence_quality !== 'NOT SCORED' ? `${result.evidence_quality.quality_score}/100` : 'NOT SCORED'}
                                                </div>
                                                <div className="text-xs text-zinc-500 mt-1">Completeness: {result.evidence_quality !== 'NOT SCORED' ? `${result.evidence_quality.completeness_percent}%` : 'NOT SCORED'}</div>
                                            </div>
                                        ) : result.trust_score ? (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Evidence Trust</p>
                                                <div className="text-2xl font-mono text-cyan-400 font-bold">
                                                    {result.trust_score.total_score}/100
                                                </div>
                                                <div className="text-xs text-zinc-500 mt-1">{result.trust_score.grade || 'Pre-verified'}</div>
                                            </div>
                                        ) : (
                                            <div className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700">
                                                <p className="text-zinc-400 text-xs uppercase tracking-wider mb-2">Evidence Quality</p>
                                                <div className="text-lg font-mono text-zinc-400 font-bold">NOT SCORED</div>
                                            </div>
                                        )}
                                    </div>

                                    <div className="flex flex-wrap gap-3 pt-4 border-t border-zinc-800">
                                        {['heatmap', 'report', 'baseline_overlay', 'current_overlay'].map(kind => (
                                            <button 
                                                key={kind} 
                                                onClick={() => download(kind)}
                                                className="bg-zinc-800 hover:bg-zinc-700 text-zinc-300 px-4 py-2 rounded-xl text-sm font-medium transition-colors flex items-center gap-2"
                                            >
                                                <Download className="w-4 h-4" /> 
                                                {kind.charAt(0).toUpperCase() + kind.slice(1).replace('_', ' ')}
                                            </button>
                                        ))}
                                    </div>
                                    
                                    <details className="group border border-zinc-800 rounded-xl">
                                        <summary className="p-4 cursor-pointer font-medium text-sm text-zinc-300 hover:text-white flex justify-between items-center bg-zinc-800/30 rounded-xl group-open:rounded-b-none">
                                            View Raw JSON Output
                                            <span className="group-open:rotate-180 transition-transform">▼</span>
                                        </summary>
                                        <div className="p-4 border-t border-zinc-800 bg-black/30 overflow-x-auto max-h-96 overflow-y-auto">
                                            <pre className="text-xs text-zinc-400 whitespace-pre-wrap">
                                                {JSON.stringify({
                                                    audit_id: result.audit_id,
                                                    status: result.status,
                                                    evidence_code: result.evidence_code,
                                                    reason: result.reason,
                                                    project_id: result.project_id,
                                                    vegetation_change: result.vegetation_change,
                                                    carbon_estimation: result.carbon_estimation,
                                                    evidence_quality: result.evidence_quality,
                                                    spectral_analysis: result.spectral_analysis,
                                                    image_quality: result.image_quality,
                                                }, null, 2)}
                                            </pre>
                                        </div>
                                    </details>

                                    <div className="flex flex-col sm:flex-row gap-4 pt-4 border-t border-emerald-500/20">
                                        <button
                                            onClick={() => {
                                                setResult(null);
                                                setBaseline(null);
                                                setBaselinePreview(null);
                                                setCurrent(null);
                                                setCurrentPreview(null);
                                                setError('');
                                                setSubmittingReview(false);
                                            }}
                                            className="flex-1 bg-zinc-800 text-white font-bold py-4 rounded-xl hover:bg-zinc-700 transition-colors"
                                        >
                                            Start New Audit
                                        </button>
                                        <button
                                            onClick={submitForReview}
                                            disabled={submittingReview}
                                            className="flex-1 bg-gradient-to-r from-emerald-600 to-emerald-500 text-white font-bold py-4 rounded-xl hover:from-emerald-500 hover:to-emerald-400 transition-all shadow-lg shadow-emerald-900/20 flex items-center justify-center gap-2"
                                        >
                                            {submittingReview ? <Loader2 className="w-5 h-5 animate-spin" /> : <FileCheck className="w-5 h-5" />}
                                            Submit for Review
                                        </button>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
