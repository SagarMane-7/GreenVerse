"use client";
import { useEffect, useState } from 'react';
import { API_BASE, authenticatedFetch } from '@/lib/mrv';
import { getSupabase } from '@/lib/supabase';
export default function StoredMarket({ portfolio = false }: { portfolio?: boolean }) {
  const [records, setRecords] = useState<Record<string, unknown>[]>([]);
  const [message, setMessage] = useState('Loading stored records…');
  useEffect(() => { (async () => {
    try {
      let response: Response;
      if (portfolio) {
        const { data } = await getSupabase().auth.getUser();
        if (!data.user) throw new Error('Log in to view your portfolio.');
        response = await authenticatedFetch(`/api/credits/portfolio/${data.user.id}`);
      } else { response = await fetch(`${API_BASE}/api/credits/projects`); }
      if (!response.ok) throw new Error('Market storage unavailable.');
      const body = await response.json(); setRecords(body.projects || body.holdings || []);
      setMessage(body.message || 'No authoritative listings are available.');
    } catch (e) { setMessage((e as Error).message); }
  })(); }, [portfolio]);
  return <section className="max-w-5xl mx-auto px-6 py-28 space-y-6"><h1 className="text-3xl font-bold">{portfolio ? 'Portfolio' : 'Carbon marketplace'}</h1>
    <p>{message}</p>{records.map((record, i)=><pre key={i} className="border p-4 whitespace-pre-wrap">{JSON.stringify(record,null,2)}</pre>)}
    <p>Credit issuance, sale and retirement require verified ownership, an approved methodology and confirmed settlement. These operations are currently unavailable.</p>
  </section>;
}
