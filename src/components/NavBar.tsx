import Link from 'next/link';
export default function NavBar() {
 return <header className="border-b border-zinc-800 bg-zinc-950 p-4"><div className="max-w-6xl mx-auto flex flex-wrap items-center gap-5">
 <Link href="/" className="font-semibold text-emerald-400">GreenVerse</Link><span className="text-xs text-zinc-500">Digital MRV within GreenTrade</span>
 <nav className="flex flex-wrap gap-5 text-sm"><Link href="/audit">Audit workspace</Link><Link href="/review">Review</Link><Link href="/marketplace">Marketplace</Link><Link href="/portfolio">Portfolio</Link><Link href="/login">Account</Link></nav>
 </div></header>;
}
