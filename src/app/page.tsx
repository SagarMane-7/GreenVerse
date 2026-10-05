import Link from 'next/link';
export default function Home() {
 return <section className="max-w-5xl mx-auto px-6 py-32 space-y-8">
 <h1 className="text-4xl font-bold">GreenVerse: AI-based Digital Carbon Credit Verification and Validation System</h1>
 <p className="text-xl text-zinc-300">Digital MRV, audit and carbon pre-verification within the wider GreenTrade platform.</p>
 <p>Submit baseline and current images for calculated vegetation coverage, structural comparison, metadata checks and an independent evidence review. Missing evidence remains unavailable. Carbon credits require a validated methodology and confirmed issuance.</p>
 <div className="flex gap-6"><Link href="/audit" className="bg-emerald-700 p-4 rounded">Open audit workspace</Link><Link href="/marketplace" className="border p-4 rounded">Stored marketplace</Link><Link href="/login" className="border p-4 rounded">Log in</Link></div>
 </section>;
}
