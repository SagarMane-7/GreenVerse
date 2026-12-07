"use client";

import { useState, useEffect } from "react";
import Link from 'next/link';
import { useWorkspace } from "@/lib/workspace";
import { authenticatedFetch } from "@/lib/mrv";
import { SessionNotice, Notice } from "./PlatformUI";

interface Holding {
  credit_batch_id: string;
  project_id?: string;
  audit_id?: string;
  farm_name: string;
  farm_code: string;
  available_quantity: number;
  price_usd: number | null;
  issued_at?: string;
}

interface SandboxAsset {
  id: string;
  audit_id: string;
  estimate_id: string;
  evidence_code: string;
  demo_quantity: number;
  is_sandbox: boolean;
  asset_type: string;
  network: string;
  certified: boolean;
  status: string;
  blockchain_status: string;
  chain_id: number;
  contract_address: string | null;
  testnet_tx_hash: string | null;
  token_batch_reference: string;
  confirmation_status: string;
  created_at: string;
}

interface SandboxCandidate {
  estimate_id: string;
  audit_id: string;
  evidence_code: string;
  farm_name: string;
  farm_code: string;
  methodology_name: string;
  methodology_version: string;
  demo_quantity: number;
  validation_status: string;
  eligible_for_credit_issuance: boolean;
}

type Currency = "INR" | "USD" | "EUR" | "GBP";
interface IssuanceEligibility {
  eligible: boolean;
  reasons: string[];
  missing_requirements: string[];
  methodology_reference?: string | null;
  validation_status: string;
}
interface MethodologyRequirements {
  audit_id: string;
  evidence_code?: string;
  farm_name?: string;
  farm_code?: string;
  evidence_status: string;
  carbon_status: string;
  validation_status: string;
  issuance_status: string;
  issuance_eligibility: IssuanceEligibility;
  estimate?: MethodologyEstimate | null;
  project_inputs: Array<{ key: string; label: string; value: unknown; available: boolean }>;
  methodology: {
    selected: { id: string; name: string; version: string; crop_type?: string; region?: string; source_reference: string; effective_date: string } | null;
    compatible_active_methods: Array<{ id: string; name: string; version: string; crop_type?: string; region?: string; source_reference: string; effective_date: string }>;
  };
  measurements: Array<{ key: string; label: string; unit: string; value: unknown; available: boolean }>;
  missing_requirements: string[];
  eligible_for_credit_issuance: boolean;
}

interface MethodologyEstimate {
  status: string;
  methodology_id?: string;
  methodology_version?: string;
  methodology_reference?: string;
  inputs?: Record<string, unknown>;
  gross_tco2e?: number;
  project_emissions_tco2e?: number;
  leakage_tco2e?: number;
  uncertainty_deduction_tco2e?: number;
  buffer_deduction_tco2e?: number;
  net_tco2e?: number;
  estimated_tco2e?: number;
  eligible_for_credit_issuance: boolean;
  estimate_id?: string;
  validation_status?: string;
  validation?: { validator_user_id: string; decision: string; rationale: string; validated_at: string };
  issuance_eligibility?: IssuanceEligibility;
  missing_inputs?: string[];
}

interface AdminMethodology {
  id: string;
  name: string;
  version: string;
  crop_type: string;
  region: string;
  formula_type: 'measured_stock_difference';
  source_reference: string;
  effective_date: string;
  active: boolean;
}

interface MethodologyDraft {
  name: string;
  version: string;
  crop_type: string;
  region: string;
  formula_type: 'measured_stock_difference';
  source_reference: string;
  effective_date: string;
  active: boolean;
}

const emptyMethodologyDraft: MethodologyDraft = {
  name: '', version: '', crop_type: '', region: '', formula_type: 'measured_stock_difference',
  source_reference: '', effective_date: '', active: true,
};

const measurementFields = [
  ['baseline_carbon_tonnes', 'Baseline carbon stock (tonnes C)', 'number'],
  ['current_carbon_tonnes', 'Current carbon stock (tonnes C)', 'number'],
  ['project_emissions_tco2e', 'Project emissions (tCO2e)', 'number'],
  ['leakage_tco2e', 'Leakage (tCO2e)', 'number'],
  ['uncertainty_fraction', 'Uncertainty fraction (0 to <1)', 'number'],
  ['buffer_fraction', 'Buffer fraction (0 to <1)', 'number'],
  ['inventory_reference', 'Inventory reference', 'text'],
  ['period_start', 'Monitoring start date', 'date'],
  ['period_end', 'Monitoring end date', 'date'],
] as const;

function CarbonMethodologyForm({ item, onSaved }: { item: MethodologyRequirements; onSaved: () => void }) {
  const savedInputs = item.estimate?.inputs || {};
  const [methodologyId, setMethodologyId] = useState(item.estimate?.methodology_id || '');
  const [values, setValues] = useState<Record<string, string>>(() => Object.fromEntries(
    measurementFields.map(([key]) => [key, savedInputs[key] == null ? '' : String(savedInputs[key])]),
  ));
  const [result, setResult] = useState<MethodologyEstimate | null>(item.estimate || null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const selectedMethod = item.methodology.compatible_active_methods.find((method) => method.id === methodologyId);

  useEffect(() => {
    const persistedInputs = item.estimate?.inputs || {};
    setResult(item.estimate || null);
    setMethodologyId(item.estimate?.methodology_id || '');
    setValues(Object.fromEntries(measurementFields.map(([key]) => [
      key, persistedInputs[key] == null ? '' : String(persistedInputs[key]),
    ])));
  }, [item.estimate]);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!methodologyId || !selectedMethod) return;
    setBusy(true);
    setError('');
    try {
      const inputs: Record<string, string | number> = {};
      for (const [key, , type] of measurementFields) {
        const value = values[key]?.trim();
        if (!value) continue;
        inputs[key] = type === 'number' ? Number(value) : value;
      }
      const response = await authenticatedFetch('/api/methodologies/estimate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ audit_id: item.audit_id, methodology_id: methodologyId, inputs }),
      });
      const body = await response.json();
      setResult(body.estimate);
      onSaved();
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const show = (value: number | undefined) => value == null ? 'Unavailable' : `${value} tCO2e`;

  return <div className="mt-4 space-y-4 rounded-md border border-emerald-900/60 bg-zinc-950/60 p-4">
    <h4 className="font-semibold">Carbon Methodology Inputs</h4>
    <dl className="grid gap-x-5 gap-y-2 text-sm sm:grid-cols-2 lg:grid-cols-3">
      <div><dt className="text-zinc-500">Farm</dt><dd>{item.farm_name || 'Unavailable'}</dd></div>
      <div><dt className="text-zinc-500">Farm Code</dt><dd className="font-mono">{item.farm_code || 'Unavailable'}</dd></div>
      <div><dt className="text-zinc-500">Crop Type</dt><dd>{String(item.project_inputs.find((field) => field.key === 'crop_type')?.value ?? 'Unavailable')}</dd></div>
      <div><dt className="text-zinc-500">Country</dt><dd>{String(item.project_inputs.find((field) => field.key === 'country')?.value ?? 'Unavailable')}</dd></div>
      <div><dt className="text-zinc-500">Area (ha)</dt><dd>{String(item.project_inputs.find((field) => field.key === 'area_hectares')?.value ?? 'Unavailable')}</dd></div>
      <div><dt className="text-zinc-500">Evidence Code</dt><dd className="font-mono">{item.evidence_code || item.audit_id}</dd></div>
      <div><dt className="text-zinc-500">Evidence Status</dt><dd>{item.evidence_status}</dd></div>
    </dl>

    {!item.methodology.compatible_active_methods.length ? <p className="text-sm text-amber-300">No applicable registered methodology is available.</p> : <form onSubmit={submit} className="space-y-4">
      <label className="block text-sm text-zinc-300">Methodology
        <select required value={methodologyId} onChange={(event) => setMethodologyId(event.target.value)} className="mt-1 w-full rounded-md border border-zinc-700 bg-zinc-900 px-3 py-2 text-zinc-100">
          <option value="" disabled>Select an applicable registered methodology</option>
          {item.methodology.compatible_active_methods.map((method) => <option key={method.id} value={method.id}>{method.name} v{method.version}</option>)}
        </select>
      </label>
      {selectedMethod && <dl className="grid gap-x-5 gap-y-1 text-xs sm:grid-cols-2">
        <div><dt className="text-zinc-500">Crop</dt><dd>{selectedMethod.crop_type}</dd></div>
        <div><dt className="text-zinc-500">Region</dt><dd>{selectedMethod.region}</dd></div>
        <div><dt className="text-zinc-500">Effective date</dt><dd>{selectedMethod.effective_date}</dd></div>
        <div><dt className="text-zinc-500">Cited source/reference</dt><dd><a href={selectedMethod.source_reference} target="_blank" rel="noreferrer" className="break-all text-emerald-300 underline">{selectedMethod.source_reference}</a></dd></div>
      </dl>}
      <div className="grid gap-3 sm:grid-cols-2">
        {measurementFields.map(([key, label, type]) => <label key={key} className="block text-sm text-zinc-300">{label}
          <input type={type} min={type === 'number' ? '0' : undefined} step={type === 'number' ? 'any' : undefined}
            value={values[key] || ''} onChange={(event) => setValues((current) => ({ ...current, [key]: event.target.value }))}
            className="mt-1 w-full rounded-md border border-zinc-700 bg-zinc-900 px-3 py-2 text-zinc-100" />
        </label>)}
      </div>
      <p className="text-xs text-zinc-500">Uncertainty and buffer must each be less than 1. Inventory reference and both monitoring dates are required. RGB and NDVI are not carbon-stock measurements.</p>
      {error && <Notice error>{error}</Notice>}
      <button type="submit" disabled={busy || !selectedMethod} className="rounded-md bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-600 disabled:opacity-50">
        {busy ? 'Calculating…' : 'Save inputs and calculate estimate'}
      </button>
    </form>}

    {result && <div className="space-y-3 border-t border-zinc-800 pt-4" aria-live="polite">
      <div className="flex flex-wrap justify-between gap-2"><h5 className="font-semibold">Methodology estimate</h5><span className="text-sm text-amber-300">{result.status}</span></div>
      {result.status === 'METHODOLOGY_REQUIRED' ? <p className="text-sm text-amber-200">Required methodology inputs are still missing.</p> : <>
        <dl className="grid gap-x-5 gap-y-2 text-sm sm:grid-cols-2">
          <div><dt className="text-zinc-500">Methodology</dt><dd>{selectedMethod?.name || result.methodology_version}</dd></div>
          <div><dt className="text-zinc-500">Reference</dt><dd className="break-all">{result.methodology_reference}</dd></div>
          <div><dt className="text-zinc-500">Monitoring period</dt><dd>{String(result.inputs?.period_start)} to {String(result.inputs?.period_end)}</dd></div>
          <div><dt className="text-zinc-500">Baseline carbon</dt><dd>{String(result.inputs?.baseline_carbon_tonnes)} tonnes C</dd></div>
          <div><dt className="text-zinc-500">Current carbon</dt><dd>{String(result.inputs?.current_carbon_tonnes)} tonnes C</dd></div>
          <div><dt className="text-zinc-500">Gross change</dt><dd>{show(result.gross_tco2e)}</dd></div>
          <div><dt className="text-zinc-500">Project emissions</dt><dd>{show(result.project_emissions_tco2e)}</dd></div>
          <div><dt className="text-zinc-500">Leakage</dt><dd>{show(result.leakage_tco2e)}</dd></div>
          <div><dt className="text-zinc-500">Uncertainty deduction</dt><dd>{show(result.uncertainty_deduction_tco2e)}</dd></div>
          <div><dt className="text-zinc-500">Buffer deduction</dt><dd>{show(result.buffer_deduction_tco2e)}</dd></div>
          <div><dt className="text-zinc-500">Net estimated tCO2e</dt><dd className="font-semibold">{show(result.net_tco2e ?? result.estimated_tco2e)}</dd></div>
          <div><dt className="text-zinc-500">Methodology status</dt><dd>{result.status}</dd></div>
        </dl>
        <p className="text-sm font-medium text-amber-200">{result.eligible_for_credit_issuance ? 'Eligible for issuance review' : 'Calculated — Independent validation required'}</p>
        <p className="text-sm text-zinc-300">Validation: {result.validation_status === 'VALIDATED' ? 'VALIDATED' : result.validation_status === 'VALIDATION_REJECTED' ? 'REJECTED' : 'PENDING'}</p>
        {result.validation && <p className="text-xs text-zinc-400">{result.validation.decision} by {result.validation.validator_user_id} on {new Date(result.validation.validated_at).toLocaleString()}: {result.validation.rationale}</p>}
        {result.issuance_eligibility && <div className="space-y-1 text-xs text-amber-200">
          <p>Credit Issuance: {result.issuance_eligibility.eligible ? 'READY FOR ISSUANCE' : 'NOT ELIGIBLE'}</p>
          {result.issuance_eligibility.reasons.map((reason) => <p key={reason}>- {reason}</p>)}
          {result.issuance_eligibility.missing_requirements.map((requirement) => <p key={requirement}>- Missing: {requirement}</p>)}
        </div>}
        {!result.eligible_for_credit_issuance && <p className="text-sm text-zinc-400">Not eligible for issuance. This estimate is not a credit.</p>}
      </>}
    </div>}
  </div>;
}

function AdminMethodologyPanel({ onUpdated }: { onUpdated: () => void }) {
  const account = useWorkspace().user;
  const canManage = account?.role === 'admin';
  const [methods, setMethods] = useState<AdminMethodology[]>([]);
  const [draft, setDraft] = useState<MethodologyDraft>(emptyMethodologyDraft);
  const [editingId, setEditingId] = useState('');
  const [queue, setQueue] = useState<Array<any>>([]);
  const [rationales, setRationales] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function load() {
    setError('');
    try {
      if (canManage) {
        const [queueResponse, methodsResponse] = await Promise.all([
          authenticatedFetch('/api/methodologies/validation-queue'),
          authenticatedFetch('/api/methodologies/admin')
        ]);
        const queueBody = await queueResponse.json();
        const methodsBody = await methodsResponse.json();
        setMethods(methodsBody.methodologies || []);
        setQueue(queueBody.estimates || []);
      } else {
        const queueResponse = await authenticatedFetch('/api/methodologies/validation-queue');
        const queueBody = await queueResponse.json();
        setMethods([]);
        setQueue(queueBody.estimates || []);
      }
    } catch (cause) {
      setError((cause as Error).message);
    }
  }

  useEffect(() => { void load(); }, [canManage]);

  function editMethod(method: AdminMethodology) {
    setEditingId(method.id);
    setDraft({
      name: method.name,
      version: method.version,
      crop_type: method.crop_type,
      region: method.region,
      formula_type: method.formula_type,
      source_reference: method.source_reference,
      effective_date: method.effective_date,
      active: method.active,
    });
  }

  async function saveMethod(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      await authenticatedFetch(editingId ? `/api/methodologies/${editingId}` : '/api/methodologies', {
        method: editingId ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(draft),
      });
      setDraft(emptyMethodologyDraft);
      setEditingId('');
      await load();
      onUpdated();
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function deactivateMethod(methodId: string) {
    setBusy(true);
    setError('');
    try {
      await authenticatedFetch(`/api/methodologies/${methodId}`, { method: 'DELETE' });
      if (editingId === methodId) {
        setEditingId('');
        setDraft(emptyMethodologyDraft);
      }
      await load();
      onUpdated();
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function decide(estimateId: string, decision: 'VALIDATED' | 'REJECTED') {
    setBusy(true);
    setError('');
    try {
      await authenticatedFetch(`/api/methodologies/estimates/${estimateId}/validate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, rationale: rationales[estimateId] || '' }),
      });
      await load();
      onUpdated();
    } catch (cause) {
      setError((cause as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return <section className="space-y-6 rounded-lg border border-amber-900/50 bg-zinc-900/40 p-5" aria-labelledby="admin-methodology-heading">
    <div>
      <h2 id="admin-methodology-heading" className="text-xl font-semibold">Admin methodology governance</h2>
      <p className="mt-1 text-sm text-zinc-400">Registry edits and independent estimate validation are server-authorized. Validation does not make an ineligible result issuable.</p>
    </div>
    {error && <Notice error>{error}</Notice>}
    <div className={`grid gap-6 ${canManage ? 'lg:grid-cols-2' : 'grid-cols-1'}`}>
      {canManage && <div className="space-y-4">
        <h3 className="font-semibold">Registered methodologies</h3>
        {!methods.length && <p className="text-sm text-zinc-400">No methodologies registered.</p>}
        <ul className="space-y-2">{methods.map((method) => <li key={method.id} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-zinc-800 p-3 text-sm">
          <div><p className="font-medium">{method.name} v{method.version} <span className={method.active ? 'text-emerald-300' : 'text-zinc-500'}>{method.active ? 'ACTIVE' : 'INACTIVE'}</span></p>
            <p className="text-xs text-zinc-500">{method.crop_type} · {method.region} · {method.formula_type}</p></div>
          <div className="flex gap-2"><button type="button" onClick={() => editMethod(method)} className="rounded border border-zinc-700 px-2 py-1 hover:bg-zinc-800">Edit</button>
            {method.active && <button type="button" disabled={busy} onClick={() => void deactivateMethod(method.id)} className="rounded border border-amber-800 px-2 py-1 text-amber-300 hover:bg-amber-950">Deactivate</button>}</div>
        </li>)}</ul>
        <form onSubmit={saveMethod} className="grid gap-3 rounded-md border border-zinc-800 p-4 sm:grid-cols-2">
          <h4 className="font-medium sm:col-span-2">{editingId ? 'Edit methodology' : 'Register methodology'}</h4>
          {([['name','Name','text'],['version','Version','text'],['crop_type','Crop / vegetation type','text'],['region','Country / region','text'],['source_reference','Cited source/reference','url'],['effective_date','Effective date','date']] as const).map(([key,label,type]) => <label key={key} className="text-sm text-zinc-300">{label}
            <input required type={type} value={draft[key]} onChange={(event) => setDraft((current) => ({ ...current, [key]: event.target.value }))} className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-2" />
          </label>)}
          <label className="text-sm text-zinc-300">Formula type
            <select value={draft.formula_type} onChange={(event) => setDraft((current) => ({ ...current, formula_type: event.target.value as MethodologyDraft['formula_type'] }))} className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-3 py-2">
              <option value="measured_stock_difference">Measured stock difference</option>
            </select>
          </label>
          <label className="flex items-center gap-2 self-end pb-2 text-sm text-zinc-300"><input type="checkbox" checked={draft.active} onChange={(event) => setDraft((current) => ({ ...current, active: event.target.checked }))} />Active</label>
          <div className="flex gap-2 sm:col-span-2"><button disabled={busy} className="rounded bg-emerald-800 px-3 py-2 text-sm font-semibold disabled:opacity-50">{busy ? 'Saving…' : editingId ? 'Save changes' : 'Register'}</button>
            {editingId && <button type="button" onClick={() => { setEditingId(''); setDraft(emptyMethodologyDraft); }} className="rounded border border-zinc-700 px-3 py-2 text-sm">Cancel edit</button>}</div>
        </form>
      </div>}
      <div className="space-y-4">
        <h3 className="font-semibold">Independent validation queue</h3>
        <p className="text-xs text-zinc-500">Only pending estimates for farms not owned by this admin are shown.</p>
        {!queue.length && <p className="text-sm text-zinc-400">No estimates pending validation.</p>}
        {queue.map((item) => <article key={item.id} className="space-y-3 rounded-md border border-zinc-800 p-4">
          <div><p className="font-medium">{item.farm_name} <span className="font-mono text-xs text-emerald-300">{item.evidence_code}</span></p>
            <p className="text-xs text-zinc-500">{item.methodology_name} v{item.methodology_version} · {item.result?.status} · Net {item.result?.net_tco2e ?? 'Unavailable'} tCO2e</p>
            <p className="text-xs text-amber-300">Eligible for issuance: {item.result?.eligible_for_credit_issuance ? 'Yes' : 'No'}</p></div>
          <label className="block text-sm text-zinc-300">Validation rationale
            <textarea value={rationales[item.id] || ''} onChange={(event) => setRationales((current) => ({ ...current, [item.id]: event.target.value }))} rows={3} className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 p-2" />
          </label>
          <div className="flex gap-2"><button type="button" disabled={busy || (rationales[item.id] || '').trim().length < 10} onClick={() => void decide(item.id, 'VALIDATED')} className="rounded bg-emerald-800 px-3 py-2 text-sm disabled:opacity-50">Validate calculation</button>
            <button type="button" disabled={busy || (rationales[item.id] || '').trim().length < 10} onClick={() => void decide(item.id, 'REJECTED')} className="rounded border border-red-800 px-3 py-2 text-sm text-red-300 disabled:opacity-50">Reject calculation</button></div>
        </article>)}
      </div>
    </div>
  </section>;
}

export default function CryptoPortfolio() {
  const workspace = useWorkspace();
  const [holdings, setHoldings] = useState<Holding[]>([]);
  const [valuation, setValuation] = useState<{ status: string; value: number | null; currency: Currency }>({ status: 'LOADING', value: null, currency: 'INR' });
  const [methodologyRequirements, setMethodologyRequirements] = useState<MethodologyRequirements[]>([]);
  const [sandboxAssets, setSandboxAssets] = useState<SandboxAsset[]>([]);
  const [sandboxCandidates, setSandboxCandidates] = useState<SandboxCandidate[]>([]);
  const [sandboxError, setSandboxError] = useState('');
  const [sandboxBusyId, setSandboxBusyId] = useState('');
  const [requirementsError, setRequirementsError] = useState('');
  const [currency, setCurrency] = useState<Currency>('INR');
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    async function load() {
      if (!workspace.user) return;
      setLoaded(false);
      setError('');
      try {
        const response = await authenticatedFetch(`/api/credits/portfolio/${workspace.user.id}?currency=${currency}`);
        const body = await response.json();
        if (!active) return;
        setHoldings(body.holdings || []);
        setValuation(body.valuation || { status: 'UNAVAILABLE', value: null, currency });
        setLoaded(true);
      } catch (cause) {
        if (active) setError((cause as Error).message);
      }
    }
    void load();
    return () => { active = false; };
  }, [currency, reload, workspace.user]);

  useEffect(() => {
    let active = true;
    async function loadRequirements() {
      if (!workspace.user) return;
      try {
        const response = await authenticatedFetch('/api/methodologies/requirements');
        const body = await response.json();
        if (active) {
          setMethodologyRequirements(body.audits || []);
          setRequirementsError('');
        }
      } catch (cause) {
        if (active) setRequirementsError((cause as Error).message);
      }
    }
    void loadRequirements();
    return () => { active = false; };
  }, [workspace.audits.length, workspace.user]);

  useEffect(() => {
    let active = true;
    async function loadSandbox() {
      if (!workspace.user) return;
      setSandboxError('');
      try {
        const response = await authenticatedFetch('/api/sandbox/portfolio');
        const body = await response.json();
        if (active) setSandboxAssets(body.assets || []);
      } catch (cause) {
        if (active) setSandboxError((cause as Error).message);
      }
      if (active && workspace.user.role === 'admin') {
        try {
          const response = await authenticatedFetch('/api/sandbox/candidates');
          const body = await response.json();
          if (active) setSandboxCandidates(body.candidates || []);
        } catch (cause) {
          if (active) setSandboxError((cause as Error).message);
        }
      } else if (active) {
        setSandboxCandidates([]);
      }
    }
    void loadSandbox();
    return () => { active = false; };
  }, [reload, workspace.user]);

  async function createSandboxUnit(auditId: string) {
    if (!window.confirm('This creates a sandbox demonstration asset only. It is not a certified carbon credit.')) return;
    setSandboxBusyId(auditId);
    setSandboxError('');
    try {
      await authenticatedFetch(`/api/sandbox/issue/${auditId}`, { method: 'POST' });
      setReload((value) => value + 1);
      workspace.refresh();
    } catch (cause) {
      setSandboxError((cause as Error).message);
    } finally {
      setSandboxBusyId('');
    }
  }

  const formatMoney = (value: number, selected: Currency) => new Intl.NumberFormat('en-IN', {
    style: 'currency', currency: selected, minimumFractionDigits: 2, maximumFractionDigits: 2,
  }).format(value);
  const projects = workspace.projects as Array<any>;
  const audits = workspace.audits as Array<any>;
  const evidenceRows = audits.map((audit) => ({
    project: projects.find((item) => item.project_id === audit.project_id) || audit.project || {},
    audit,
  }));
  const auditedIds = new Set(evidenceRows.map((row) => row.audit.project_id || row.audit.project?.project_id));
  const rowsWithoutEvidence = projects.filter((project) => !auditedIds.has(project.project_id));
  const totalCredits = holdings.reduce((sum, holding) => sum + holding.available_quantity, 0);
  return (
    <div className="w-full max-w-[1920px] mx-auto px-4 md:px-6 space-y-10 text-zinc-100">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-zinc-800 pb-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Portfolio</h1>
          <p className="mt-1 text-sm text-zinc-400">Persisted project evidence and issued credit ownership.</p>
        </div>
        <button onClick={() => { workspace.refresh(); setReload((value) => value + 1); }}
          className="rounded-md border border-zinc-700 bg-zinc-900/50 px-4 py-2 text-sm font-medium hover:bg-zinc-800 transition">
          Refresh
        </button>
      </header>

      <SessionNotice />
      {error && <Notice error>{error}</Notice>}

      <section className="space-y-5" aria-labelledby="evidence-portfolio-heading">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="evidence-portfolio-heading" className="text-lg font-semibold tracking-tight">Project &amp; Evidence Portfolio</h2>
            <p className="mt-1 text-sm text-zinc-400">Farm records and persisted evidence remain visible before credit issuance.</p>
          </div>
          <Link href="/projects" className="text-sm font-medium text-emerald-400 hover:text-emerald-300">Manage projects</Link>
        </div>
        
        {workspace.user && !workspace.loading && !workspace.error && !evidenceRows.length && !rowsWithoutEvidence.length &&
          <div className="rounded-xl border border-dashed border-zinc-800 py-10 text-center"><p className="text-sm text-zinc-400">No persisted projects or evidence yet.</p></div>}
        
        <div className="grid gap-5" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))' }}>
          {evidenceRows.map(({ project, audit }) => {
            const change = audit.vegetation_change || {};
            const quality = audit.evidence_quality?.quality_score ?? audit.trust_score?.total_score;
            const reviewStatus = audit.status === 'EVIDENCE_APPROVED' ? 'EVIDENCE_APPROVED'
              : audit.status === 'EVIDENCE_REJECTED' ? 'EVIDENCE_REJECTED'
              : audit.status === 'MORE_EVIDENCE_REQUESTED' ? 'MORE_EVIDENCE_REQUESTED'
              : audit.status === 'NEEDS_REVIEW' ? 'NEEDS_REVIEW' : 'NOT_SUBMITTED';
            const carbonStatus = audit.carbon_status || (audit.carbon_estimation?.eligible_for_credit_issuance ? 'VALID_METHODOLOGY_RESULT' : 'METHODOLOGY_REQUIRED');
            const estimate = audit.methodology_estimate;
            const analysisType = audit.spectral_analysis?.baseline?.analysis_type || audit.spectral_analysis?.current?.analysis_type || 'Unavailable';
            
            return (
              <div key={audit.audit_id} className="flex flex-col space-y-4 rounded-xl border border-zinc-800 bg-zinc-950/40 p-5 transition hover:border-emerald-500/30">
                <div className="flex items-start justify-between gap-3 border-b border-zinc-800/60 pb-3">
                  <div>
                    <h3 className="font-semibold text-zinc-100">{project.name || 'Unnamed project'}</h3>
                    <p className="font-mono text-xs text-zinc-500">{project.farm_code || project.project_code || 'Unavailable'}</p>
                  </div>
                  <span className="shrink-0 rounded bg-zinc-900 border border-zinc-800 px-2 py-1 text-[10px] font-bold tracking-wide text-zinc-300">
                    {reviewStatus}
                  </span>
                </div>
                
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Evidence Code</p>
                    <p className="mt-0.5 break-all font-mono text-sm text-emerald-400">{audit.evidence_code || audit.audit_id}</p>
                  </div>
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Submitted</p>
                    <p className="mt-0.5 text-sm text-zinc-300">{audit.submitted_at ? new Date(audit.submitted_at).toLocaleDateString() : 'Not submitted'}</p>
                  </div>
                </div>

                <div className="grid gap-4 rounded-lg border border-zinc-800/60 bg-zinc-900/30 p-3 sm:grid-cols-2">
                  <div>
                    <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Vegetation</p>
                    <div className="space-y-1.5 text-xs text-zinc-300">
                      <div className="flex justify-between"><span className="text-zinc-500">Before</span> <span>{change.baseline_vegetation_percent == null ? 'Unavailable' : `${change.baseline_vegetation_percent}%`}</span></div>
                      <div className="flex justify-between"><span className="text-zinc-500">After</span> <span>{change.current_vegetation_percent == null ? 'Unavailable' : `${change.current_vegetation_percent}%`}</span></div>
                      <div className="flex justify-between font-medium"><span className="text-zinc-500">Change</span> <span>{change.vegetation_change_percent == null ? 'Unavailable' : `${change.vegetation_change_percent > 0 ? '+' : ''}${change.vegetation_change_percent} pp`}</span></div>
                    </div>
                  </div>
                  <div>
                    <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Analysis</p>
                    <p className="text-xs text-zinc-300 break-words">{analysisType}</p>
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2 pt-2 border-t border-zinc-800/60">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Evidence Quality</p>
                    <p className="mt-1 text-sm font-semibold text-zinc-200">{quality == null ? 'Unavailable' : `${quality} / 100`}</p>
                  </div>
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Carbon</p>
                    <p className="text-xs font-semibold text-amber-400 mt-1.5 break-words">{estimate?.status || carbonStatus}</p>
                  </div>
                </div>
              </div>
            );
          })}
          
          {rowsWithoutEvidence.map((project) => (
            <div key={project.project_id} className="flex flex-col space-y-4 rounded-xl border border-zinc-800 border-dashed bg-zinc-950/20 p-5 opacity-70 grayscale">
              <div className="flex items-start justify-between gap-3 border-b border-zinc-800/60 pb-3">
                <div>
                  <h3 className="font-semibold text-zinc-100">{project.name || 'Unnamed project'}</h3>
                  <p className="font-mono text-xs text-zinc-500">{project.farm_code || project.project_code || 'Unavailable'}</p>
                </div>
                <span className="shrink-0 rounded border border-zinc-800 bg-zinc-900 px-2 py-1 text-[10px] font-bold tracking-wide text-zinc-500">
                  NO_EVIDENCE
                </span>
              </div>
              <p className="text-sm text-zinc-500">Not submitted</p>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-5" aria-labelledby="carbon-portfolio-heading">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="carbon-portfolio-heading" className="text-lg font-semibold tracking-tight">Certified Carbon Assets</h2>
            <p className="mt-1 text-sm text-zinc-400">Only issued batches owned in the application ledger are shown.</p>
          </div>
          <label className="flex items-center gap-2 text-sm text-zinc-400">Currency
            <select value={currency} onChange={(event) => setCurrency(event.target.value as Currency)} className="rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-zinc-100 outline-none focus:border-emerald-500">
              {(['INR', 'USD', 'EUR', 'GBP'] as Currency[]).map((item) => <option key={item}>{item}</option>)}
            </select>
          </label>
        </div>
        
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4 flex flex-col justify-center">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Credits</p>
            <div className="mt-1 flex items-center gap-2">
              <span className="text-2xl font-bold">{loaded ? totalCredits : <span className="text-lg font-normal text-zinc-500 inline-block animate-pulse">Loading...</span>}</span>
            </div>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-4 flex flex-col justify-center">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Portfolio value</p>
            <div className="mt-1 flex items-center gap-2">
              <span className="text-2xl font-bold text-emerald-400">
                {loaded && valuation.status === 'SUCCESS' && valuation.value != null ? formatMoney(valuation.value, currency) : loaded ? 'Unavailable' : <span className="text-lg font-normal text-zinc-500 inline-block animate-pulse">Loading...</span>}
              </span>
            </div>
            {loaded && valuation.status === 'FX_UNAVAILABLE' && <p className="text-[10px] font-medium text-amber-400 mt-1">Converted value unavailable</p>}
          </div>
        </div>

        {loaded && holdings.length === 0 && <div className="rounded-xl border border-zinc-800/60 bg-zinc-900/30 p-4"><p className="text-sm text-zinc-400">No certified carbon assets have been issued yet.</p></div>}
        
        {loaded && holdings.length > 0 && <div className="overflow-x-auto rounded-xl border border-zinc-800 bg-zinc-950/40">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-zinc-800 bg-zinc-900/50 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
              <tr>{['Farm', 'Farm Code', 'Credit Batch', 'Available credits', 'Listing price (USD/tCO2e)', 'Issued'].map((heading) => <th key={heading} className="px-4 py-3">{heading}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/60">
              {holdings.map((holding) => <tr key={holding.credit_batch_id} className="hover:bg-zinc-900/20 transition">
                <td className="px-4 py-3 font-medium">{holding.farm_name}</td>
                <td className="px-4 py-3 font-mono text-xs text-zinc-400">{holding.farm_code}</td>
                <td className="px-4 py-3 font-mono text-xs text-emerald-400">{holding.credit_batch_id}</td>
                <td className="px-4 py-3 font-medium">{holding.available_quantity}</td>
                <td className="px-4 py-3">{holding.price_usd == null ? 'Unavailable' : `$${holding.price_usd.toFixed(2)}`}</td>
                <td className="px-4 py-3 text-zinc-400">{holding.issued_at ? new Date(holding.issued_at).toLocaleDateString() : 'Unavailable'}</td>
              </tr>)}
            </tbody>
          </table>
        </div>}
        {loaded && valuation.status === 'UNAVAILABLE' && <p className="text-xs text-amber-400/80 mt-2">Value: Unavailable. No active authoritative listing price exists for every owned batch.</p>}
      </section>

      <section className="space-y-5" aria-labelledby="methodology-requirements-heading">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="methodology-requirements-heading" className="text-lg font-semibold tracking-tight">Carbon Methodology</h2>
            <p className="mt-1 text-sm text-zinc-400">Vegetation percentages are evidence indicators only and do not measure carbon stocks.</p>
          </div>
        </div>
        
        {requirementsError && <Notice error>{requirementsError}</Notice>}
        
        {!requirementsError && !methodologyRequirements.length && (
          <div className="rounded-xl border border-zinc-800/60 bg-zinc-900/30 p-4">
            <p className="text-sm text-zinc-400">No approved evidence currently requires methodology input.</p>
          </div>
        )}

        {methodologyRequirements.length > 0 && <div className="space-y-6">
          {methodologyRequirements.map((item) => (
            <div key={item.audit_id} className="rounded-xl border border-zinc-800 bg-zinc-950/40 p-5 space-y-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-zinc-800/60 pb-3">
                <p className="font-semibold">{item.farm_name || 'Farm'} <span className="ml-2 font-mono text-xs text-emerald-400">{item.evidence_code || item.audit_id}</span></p>
                <span className="rounded bg-zinc-900 border border-zinc-800 px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-amber-400">{item.carbon_status}</span>
              </div>
              
              <div className="rounded-lg border border-amber-900/30 bg-amber-950/10 p-3">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-amber-500">Credit Issuance: {item.issuance_status}</p>
                <div className="mt-1.5 space-y-0.5">
                  {[...item.issuance_eligibility.reasons, ...item.issuance_eligibility.missing_requirements.map((req) => `Missing: ${req}`)].map((reason, i) => (
                    <p key={i} className="text-xs text-amber-300/80">• {reason}</p>
                  ))}
                </div>
              </div>

              <div className="grid gap-6 md:grid-cols-2">
                <div>
                  <h4 className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Farm inputs on record</h4>
                  <dl className="mt-3 space-y-2 text-xs">
                    {item.project_inputs.map((input) => (
                      <div key={input.key} className="flex justify-between gap-3 border-b border-zinc-800/40 pb-1">
                        <dt className="text-zinc-400">{input.label}</dt>
                        <dd className="font-medium">{input.available ? String(input.value) : <span className="text-amber-400/80">Missing</span>}</dd>
                      </div>
                    ))}
                  </dl>
                </div>
                <div>
                  <h4 className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Methodology</h4>
                  {item.methodology.selected ? (
                    <div className="mt-3 rounded-lg border border-zinc-800/60 bg-zinc-900/30 p-3 text-xs">
                      <p className="font-medium text-zinc-200">{item.methodology.selected.name} v{item.methodology.selected.version}</p>
                      <a className="mt-1 inline-block break-all text-emerald-400 hover:text-emerald-300 hover:underline" href={item.methodology.selected.source_reference} target="_blank" rel="noreferrer">Source reference</a>
                      <p className="mt-1 text-zinc-500">Effective {item.methodology.selected.effective_date}</p>
                    </div>
                  ) : (
                    <p className="mt-3 text-xs text-amber-400/90 bg-amber-950/10 p-3 rounded-lg border border-amber-900/30">
                      Select an active measured-stock methodology matching this farm’s crop and country, with a source reference and effective date.
                    </p>
                  )}
                  {item.methodology.compatible_active_methods.length > 0 && (
                    <ul className="mt-3 space-y-1 text-[11px] text-zinc-400">
                      {item.methodology.compatible_active_methods.map((method) => (
                        <li key={method.id} className="bg-zinc-900/20 p-2 rounded">
                          <span className="font-medium">{method.name} v{method.version}</span> ({method.crop_type || 'any crop'}, {method.region || 'any region'}), effective {method.effective_date}: <a className="text-emerald-400 hover:underline" href={method.source_reference} target="_blank" rel="noreferrer">ref</a>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>

              <div className="pt-2">
                <h4 className="text-[10px] font-semibold uppercase tracking-wider text-zinc-500">Required measured inputs</h4>
                <div className="mt-3 grid gap-x-8 gap-y-2 text-xs sm:grid-cols-2">
                  {item.measurements.map((input) => (
                    <div key={input.key} className="flex justify-between gap-3 border-b border-zinc-800/40 pb-1">
                      <span className="text-zinc-400">{input.label} <span className="text-[10px] text-zinc-600">({input.unit})</span></span>
                      <span className={input.available ? 'font-medium text-zinc-200' : 'font-medium text-amber-400'}>{input.available ? String(input.value) : 'Missing'}</span>
                    </div>
                  ))}
                </div>
              </div>
              
              {item.missing_requirements.length > 0 && <p className="text-xs font-medium text-amber-400">Still required: {item.missing_requirements.join('; ')}</p>}
              
              {item.evidence_status === 'EVIDENCE_APPROVED' && (
                <div className="pt-2">
                  <CarbonMethodologyForm item={item} onSaved={() => { workspace.refresh(); setReload((value) => value + 1); }} />
                </div>
              )}
            </div>
          ))}
        </div>}
      </section>

      <section className="space-y-5 pt-4" aria-labelledby="sandbox-assets-heading">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="sandbox-assets-heading" className="text-lg font-semibold tracking-tight text-amber-500">Sandbox / Demo Assets</h2>
          </div>
          <Link href="/demo-marketplace" className="rounded-md border border-amber-900/60 bg-amber-950/20 px-4 py-2 text-sm font-medium text-amber-400 hover:bg-amber-900/40 transition">
            Demo Marketplace
          </Link>
        </div>
        
        <p className="text-xs font-medium text-amber-400 bg-amber-950/20 border border-amber-900/30 p-3 rounded-lg inline-block">
          Sandbox assets are for technical demonstration only and are not certified carbon credits.
        </p>
        
        {sandboxError && <Notice error>{sandboxError}</Notice>}
        
        {!sandboxAssets.length && (
          <div className="rounded-xl border border-zinc-800/60 bg-zinc-900/30 p-4">
            <p className="text-sm text-zinc-400">No sandbox assets yet.</p>
          </div>
        )}
        
        {sandboxAssets.length > 0 && <div className="grid gap-5" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))' }}>
          {sandboxAssets.map((asset) => (
            <article key={asset.id} className="flex flex-col rounded-xl border border-amber-900/30 bg-amber-950/10 p-5 space-y-4 transition hover:border-amber-900/60">
              <div className="flex justify-between items-start">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-600/80">Sandbox Batch</p>
                  <p className="mt-0.5 font-mono text-sm text-amber-400 break-all">{asset.id}</p>
                </div>
                <span className="rounded bg-amber-950/50 border border-amber-900/50 px-2 py-1 text-[10px] font-bold tracking-wide text-amber-400">
                  {asset.certified ? 'CERTIFIED' : 'NOT CERTIFIED'}
                </span>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-600/80">Evidence</p>
                  <p className="mt-0.5 font-mono text-xs text-amber-200">{asset.evidence_code}</p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-600/80">Network</p>
                  <p className="mt-0.5 text-xs text-amber-200">{asset.network === 'SEPOLIA' ? 'Sepolia' : asset.network}</p>
                </div>
              </div>

              <div>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-600/80">Demo Quantity</p>
                <p className="mt-1 font-medium text-amber-100">{asset.demo_quantity} <span className="text-xs text-amber-400/80">est tCO2e</span></p>
              </div>

              <div className="border-t border-amber-900/30 pt-3">
                <p className="text-[10px] font-semibold uppercase tracking-wider text-amber-600/80">Status</p>
                <p className="mt-1 text-xs text-amber-200">{asset.status} · {asset.confirmation_status}</p>
                <p className="mt-0.5 text-[10px] text-amber-500 uppercase">{asset.blockchain_status}</p>
                {asset.testnet_tx_hash && <a href={`https://sepolia.etherscan.io/tx/${asset.testnet_tx_hash}`} target="_blank" rel="noreferrer" className="mt-1.5 block break-all font-mono text-[10px] text-amber-400/60 hover:text-amber-400 hover:underline">{asset.testnet_tx_hash}</a>}
              </div>
            </article>
          ))}
        </div>}

        {workspace.user?.role === 'admin' && (
          <div className="space-y-4 rounded-xl border border-amber-900/40 bg-amber-950/20 p-5 mt-6">
            <div>
              <h3 className="font-semibold text-amber-400">Admin sandbox issuance</h3>
              <p className="text-xs text-amber-500/80">This creates a sandbox demonstration asset only. It is not a certified carbon credit.</p>
            </div>
            {!sandboxCandidates.length && <p className="text-sm text-amber-600/70 italic">No validated positive estimates available for sandbox demonstration.</p>}
            {sandboxCandidates.map((candidate) => (
              <div key={candidate.estimate_id} className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-amber-900/40 bg-amber-950/30 p-4">
                <div>
                  <p className="font-medium text-amber-100">{candidate.farm_name} <span className="text-amber-400/60 mx-1">•</span> <span className="font-mono text-amber-400">{candidate.evidence_code}</span></p>
                  <p className="mt-1 text-[11px] text-amber-500/80">{candidate.methodology_name} v{candidate.methodology_version} • Validation {candidate.validation_status} • Demo {candidate.demo_quantity} est tCO2e • Real eligibility {candidate.eligible_for_credit_issuance ? 'true' : 'false'}</p>
                </div>
                <button type="button" disabled={!!sandboxBusyId} onClick={() => void createSandboxUnit(candidate.audit_id)} className="rounded-md bg-amber-600/20 border border-amber-600/40 px-4 py-2 text-xs font-semibold text-amber-400 hover:bg-amber-600/30 disabled:opacity-50 transition">
                  {sandboxBusyId === candidate.audit_id ? 'Creating…' : 'Create Demo MRV Unit'}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
      {(workspace.user?.role === 'admin' || workspace.user?.role === 'methodology_validator') && <AdminMethodologyPanel onUpdated={() => { workspace.refresh(); setReload((value) => value + 1); }} />}
    </div>
  );
}
