"use client";

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { API_BASE } from '@/lib/mrv';
import { Notice } from './PlatformUI';

type DemoListing = {
  id: string;
  sandbox_batch_id: string;
  demo_quantity: number;
  demo_quantity_available: number;
  demo_price: number;
  demo_currency: 'USD' | 'INR';
  asset_type: 'SANDBOX_MRV_UNIT';
  is_sandbox: boolean;
  certified: boolean;
  network: string;
  evidence_code: string;
  blockchain_status: string;
  confirmation_status: string;
};

export default function SandboxMarketplace() {
  const [listings, setListings] = useState<DemoListing[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const response = await fetch(`${API_BASE}/api/sandbox/marketplace`);
        const body = await response.json();
        if (!response.ok) throw new Error(body.error?.message || 'Demo marketplace unavailable.');
        if (active) setListings(body.listings || []);
      } catch (cause) {
        if (active) setError((cause as Error).message);
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, []);

  return <main className="min-h-screen bg-zinc-950 px-4 py-16 text-zinc-100">
    <div className="mx-auto max-w-6xl space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase text-amber-300">TEST ASSETS ONLY</p>
          <h1 className="text-3xl font-bold">Demo Marketplace</h1>
          <p className="mt-2 max-w-2xl text-sm text-zinc-400">Sandbox MRV units for technical demonstrations. These are not carbon credits and are not part of the production marketplace.</p>
        </div>
        <Link href="/portfolio" className="rounded border border-zinc-700 px-3 py-2 text-sm hover:bg-zinc-900">Portfolio</Link>
      </header>

      <Notice>
        TEST ASSETS ONLY. Sandbox assets are for demonstration only and have no certified environmental or monetary value. Test price — no real carbon-credit valuation.
      </Notice>
      {error && <Notice error>{error}</Notice>}
      {loading && <p className="text-sm text-zinc-400">Loading demo listings…</p>}
      {!loading && !error && listings.length === 0 && <p className="rounded border border-dashed border-zinc-700 p-8 text-center text-sm text-zinc-400">No sandbox listings yet.</p>}
      <div className="grid gap-4 md:grid-cols-2">
        {listings.map((listing) => <article key={listing.id} className="space-y-4 rounded-lg border border-amber-900/50 bg-zinc-900/50 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="font-mono text-xs text-zinc-500">{listing.sandbox_batch_id}</p>
              <h2 className="mt-1 text-lg font-semibold">Demo MRV Unit</h2>
            </div>
            <span className="rounded border border-amber-800 px-2 py-1 text-xs font-semibold text-amber-300">NOT CERTIFIED</span>
          </div>
          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div><dt className="text-zinc-500">Asset type</dt><dd>{listing.asset_type}</dd></div>
            <div><dt className="text-zinc-500">Evidence code</dt><dd className="font-mono">{listing.evidence_code}</dd></div>
            <div><dt className="text-zinc-500">Demo quantity</dt><dd>{listing.demo_quantity} estimated tCO2e</dd></div>
            <div><dt className="text-zinc-500">Available demo quantity</dt><dd>{listing.demo_quantity_available}</dd></div>
            <div><dt className="text-zinc-500">Demo price</dt><dd>{new Intl.NumberFormat('en-US', { style: 'currency', currency: listing.demo_currency }).format(listing.demo_price)}</dd></div>
            <div><dt className="text-zinc-500">Price status</dt><dd>Test price — no real carbon-credit valuation</dd></div>
            <div><dt className="text-zinc-500">Network</dt><dd>{listing.network === 'SEPOLIA' ? 'Sepolia' : listing.network}</dd></div>
            <div><dt className="text-zinc-500">Blockchain status</dt><dd>{listing.blockchain_status} · {listing.confirmation_status}</dd></div>
            <div><dt className="text-zinc-500">Certification</dt><dd>NOT CERTIFIED</dd></div>
          </dl>
          <p className="border-t border-zinc-800 pt-3 text-sm font-medium text-amber-200">Demo MRV Unit — Not a certified carbon credit</p>
        </article>)}
      </div>
    </div>
  </main>;
}
