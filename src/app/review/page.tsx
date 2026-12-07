"use client";

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { authenticatedFetch } from '@/lib/mrv';
import { CheckCircle, XCircle, AlertTriangle, Loader2, FileText, Download } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace';

type Audit = { audit_id: string; evidence_code?: string; project_id: string; status: string; project: any; created_at: string; submitted_at?: string; carbon_status?: string; trust_score?: any; carbon_estimation?: any };

export default function ReviewPage() {
    const w = useWorkspace();
    const [audits, setAudits] = useState<Audit[]>([]);
    const [error, setError] = useState('');
    const [reason, setReason] = useState('');
    const [busyId, setBusyId] = useState<string | null>(null);
    const [selectedAudit, setSelectedAudit] = useState<Audit | null>(null);

    async function load() {
        try { 
            const res = await authenticatedFetch('/api/audit/queue');
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Failed to load queue');
            setAudits(data.audits || []); 
        }
        catch (e) { setError((e as Error).message); }
    }

    useEffect(() => { void load(); }, []);

    async function decide(id: string, decision: 'APPROVED' | 'REJECTED' | 'REQUEST_MORE_EVIDENCE') {
        if (reason.length < 10) {
            setError("Rationale must be at least 10 characters long.");
            return;
        }
        setBusyId(id); 
        setError('');
        try {
            const res = await authenticatedFetch(`/api/audit/${id}/review`, { 
                method: 'POST', 
                headers: {'Content-Type':'application/json'}, 
                body: JSON.stringify({decision, rationale: reason}) 
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || 'Failed to submit review');
            setReason('');
            setSelectedAudit(null);
            await load();
            w.refresh();
        } catch (e) { 
            setError((e as Error).message); 
        } finally { 
            setBusyId(null); 
        }
    }

    if (!w.user || (w.user.role !== 'reviewer' && w.user.role !== 'admin')) {
        return (
            <div className="min-h-screen bg-zinc-950 text-zinc-100 pt-24 pb-12 px-4 flex justify-center items-center">
                <div className="bg-red-500/10 border border-red-500/30 text-red-400 p-6 rounded-2xl flex flex-col items-center gap-4 max-w-md text-center">
                    <AlertTriangle className="w-12 h-12" />
                    <div>
                        <h2 className="text-xl font-bold text-white mb-2">Access Denied</h2>
                        <p>Only authorized independent validators (Role: Reviewer/Admin) can access this queue.</p>
                    </div>
                    <Link href="/dashboard" className="mt-4 bg-zinc-800 text-white px-6 py-2 rounded-xl hover:bg-zinc-700 transition-colors">
                        Return to Dashboard
                    </Link>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-zinc-950 text-zinc-100 pt-24 pb-12 px-4">
            <div className="max-w-6xl mx-auto space-y-8">
                <div className="text-center mb-12">
                    <h1 className="text-4xl md:text-5xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent mb-4">
                        Independent Evidence Review
                    </h1>
                    <p className="text-zinc-400 text-lg max-w-2xl mx-auto mb-6">
                        Approval records an evidence decision only. Carbon issuance requires a separately validated methodology result.
                    </p>
                </div>

                {error && (
                    <div className="bg-red-500/10 border border-red-500/30 text-red-400 p-4 rounded-xl flex items-center gap-3">
                        <AlertTriangle className="w-5 h-5 flex-shrink-0" />
                        <p>{error}</p>
                    </div>
                )}

                {!audits.length ? (
                    <div className="bg-zinc-900/50 border border-zinc-800 rounded-3xl p-12 text-center">
                        <div className="mx-auto w-16 h-16 bg-zinc-800 rounded-full flex items-center justify-center mb-4">
                            <CheckCircle className="w-8 h-8 text-emerald-500" />
                        </div>
                        <h2 className="text-xl font-bold mb-2">Review Queue Empty</h2>
                        <p className="text-zinc-400">All submitted evidence has been reviewed. Check back later.</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                        {/* Queue List */}
                        <div className="space-y-4">
                            <h2 className="text-2xl font-bold mb-4">Pending Audits ({audits.length})</h2>
                            {audits.map(a => (
                                <div 
                                    key={a.audit_id} 
                                    onClick={() => { setSelectedAudit(a); setReason(''); setError(''); }}
                                    className={`cursor-pointer border rounded-2xl p-5 transition-all ${selectedAudit?.audit_id === a.audit_id ? 'border-emerald-500 bg-emerald-500/5' : 'border-zinc-800 bg-zinc-900/50 hover:border-zinc-600'}`}
                                >
                                    <div className="flex justify-between items-start mb-2">
                                        <h3 className="font-bold text-lg">{a.project?.name || 'Unknown Project'}</h3>
                                        <span className="bg-amber-500/20 text-amber-300 text-xs px-2 py-1 rounded font-medium">NEEDS REVIEW</span>
                                    </div>
                                    <p className="text-zinc-400 text-sm mb-1">Evidence: <span className="font-mono text-emerald-300">{a.evidence_code || a.audit_id}</span></p>
                                    <p className="text-zinc-500 text-xs mb-3">Farm: {a.project?.farm_code || a.project?.project_code || 'Code unavailable'}</p>
                                    <div className="flex gap-4 text-sm">
                                        <div className="bg-zinc-800/50 px-3 py-1.5 rounded-lg border border-zinc-700">
                                            <span className="text-zinc-500">Score: </span>
                                            <span className="text-cyan-400 font-bold">{a.trust_score?.total_score || 'N/A'}/100</span>
                                        </div>
                                        <div className="bg-zinc-800/50 px-3 py-1.5 rounded-lg border border-zinc-700">
                                            <span className="text-zinc-500">Carbon status: </span>
                                            <span className="text-emerald-400 font-bold">{a.carbon_status || 'METHODOLOGY_REQUIRED'}</span>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>

                        {/* Selected Audit Details */}
                        {selectedAudit && (
                            <div className="bg-zinc-900/80 border border-zinc-800 rounded-3xl p-8 sticky top-24">
                                <h2 className="text-2xl font-bold mb-6">Review Audit</h2>
                                <div className="space-y-6">
                                    <div className="grid grid-cols-2 gap-4">
                                        <div>
                                            <p className="text-zinc-500 text-xs uppercase mb-1">Project</p>
                                            <p className="font-medium">{selectedAudit.project?.name}</p>
                                        </div>
                                        <div>
                                            <p className="text-zinc-500 text-xs uppercase mb-1">Evidence code</p>
                                            <p className="font-mono text-sm text-emerald-300">{selectedAudit.evidence_code || selectedAudit.audit_id}</p>
                                        </div>
                                        <div>
                                            <p className="text-zinc-500 text-xs uppercase mb-1">Submitted</p>
                                            <p className="font-medium">{new Date(selectedAudit.submitted_at || selectedAudit.created_at).toLocaleDateString()}</p>
                                        </div>
                                    </div>
                                    
                                    <div className="pt-4 border-t border-zinc-800">
                                        <details className="group border border-zinc-800 rounded-xl mb-6">
                                            <summary className="p-4 cursor-pointer font-medium text-sm text-zinc-300 hover:text-white flex justify-between items-center bg-zinc-800/30 rounded-xl group-open:rounded-b-none">
                                                <div className="flex items-center gap-2">
                                                    <FileText className="w-4 h-4 text-emerald-400" />
                                                    View Persisted Evidence Data
                                                </div>
                                                <span className="group-open:rotate-180 transition-transform">▼</span>
                                            </summary>
                                            <div className="p-4 border-t border-zinc-800 bg-black/30 overflow-x-auto max-h-64 overflow-y-auto">
                                                <pre className="text-xs text-zinc-400 whitespace-pre-wrap">
                                                    {JSON.stringify(selectedAudit, null, 2)}
                                                </pre>
                                            </div>
                                        </details>
                                    </div>

                                    <div className="space-y-3">
                                        <label className="block text-sm font-medium text-zinc-300">Decision Rationale</label>
                                        <textarea 
                                            className="w-full bg-zinc-950 border border-zinc-700 rounded-xl p-4 text-sm focus:outline-none focus:border-emerald-500 transition-colors" 
                                            rows={4}
                                            placeholder="Provide reasoning for your decision (min 10 characters)..."
                                            value={reason} 
                                            onChange={e => setReason(e.target.value)} 
                                        />
                                    </div>

                                    <div className="flex gap-4 pt-4">
                                        <button 
                                            className="flex-1 bg-red-600/20 text-red-400 border border-red-600/50 hover:bg-red-600/30 rounded-xl py-3 font-bold transition-all disabled:opacity-50 flex items-center justify-center gap-2"
                                            disabled={busyId === selectedAudit.audit_id || reason.length < 10}
                                            onClick={() => decide(selectedAudit.audit_id, 'REJECTED')}
                                        >
                                            {busyId === selectedAudit.audit_id ? <Loader2 className="w-5 h-5 animate-spin" /> : <XCircle className="w-5 h-5" />}
                                            Reject
                                        </button>
                                        <button 
                                            className="flex-1 bg-emerald-600 text-white rounded-xl py-3 font-bold hover:bg-emerald-500 transition-all shadow-lg shadow-emerald-900/20 disabled:opacity-50 disabled:grayscale flex items-center justify-center gap-2"
                                            disabled={busyId === selectedAudit.audit_id || reason.length < 10}
                                            onClick={() => decide(selectedAudit.audit_id, 'APPROVED')}
                                        >
                                            {busyId === selectedAudit.audit_id ? <Loader2 className="w-5 h-5 animate-spin" /> : <CheckCircle className="w-5 h-5" />}
                                            Approve
                                        </button>
                                    </div>
                                    <button
                                        className="w-full rounded-xl border border-amber-500/40 bg-amber-500/10 py-3 font-bold text-amber-300 hover:bg-amber-500/20 transition disabled:opacity-50"
                                        disabled={busyId === selectedAudit.audit_id || reason.length < 10}
                                        onClick={() => decide(selectedAudit.audit_id, 'REQUEST_MORE_EVIDENCE')}
                                    >
                                        Request more evidence
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
