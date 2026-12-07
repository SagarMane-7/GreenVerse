"use client";
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { LayoutDashboard, ShoppingCart, CandlestickChart, Briefcase, Calculator, Recycle, Droplets, Calendar, Leaf, ScanLine, FolderOpen, ShieldCheck, UserRound, PanelLeftClose, PanelLeftOpen, Menu, X, ArrowUpRight } from 'lucide-react';
import NavBar from './NavBar';
import Footer from './Footer';
import { WorkspaceProvider, useWorkspace } from '@/lib/workspace';
const groups = [
  { label: 'Platform', items: [['Dashboard','/dashboard',LayoutDashboard],['Marketplace','/marketplace',ShoppingCart],['Trading','/trading',CandlestickChart],['Portfolio','/portfolio',Briefcase]] },
  { label: 'AI / Sustainability tools', items: [['AI Carbon Calculator','/ai-calculator',Calculator],['Plastic Footprint','/plastic-calculator',Recycle],['Plastic Tracker','/plastic-tracker',Recycle],['Water Footprint','/water-calculator',Droplets],['Event Planner','/event-planner',Calendar],['Alternatives','/sustainable-alternatives',Leaf]] },
  { label: 'GreenVerse MRV', items: [['Audit System','/audit',ScanLine],['Projects','/projects',FolderOpen],['Evidence Review','/review',ShieldCheck],['Account','/account',UserRound]] },
] as const;
function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname(); const w = useWorkspace(); const router = useRouter();
  const isPublic = path === '/' || path === '/login' || path === '/signup' || path.startsWith('/auth/');
  const [collapsed, setCollapsed] = useState(false); const [mobile, setMobile] = useState(false);
  useEffect(() => {
    if (!w.initializingAuth && !w.user && !isPublic) router.replace(`/login?next=${encodeURIComponent(path || '/')}`);
    if (!w.initializingAuth && w.user && (path === '/login' || path === '/signup')) router.replace('/dashboard');
  }, [w.initializingAuth, w.user, isPublic, path, router]);
  useEffect(() => { setMobile(false); }, [path]);
  useEffect(() => { const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setMobile(false); }; window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey); }, []);
  if (isPublic) return <>{children}</>;
  if (w.initializingAuth) return <div className="grid min-h-screen place-items-center bg-zinc-950 text-sm text-zinc-400">Restoring your secure session…</div>;
  if (!w.user) return null;
  return <div className="min-h-screen bg-zinc-950 text-zinc-100">
    {mobile && <button className="fixed inset-0 z-[65] bg-black/70 lg:hidden" aria-label="Close navigation overlay" onClick={() => setMobile(false)} />}
    <aside aria-label="Main navigation" className={`fixed inset-y-0 left-0 z-[70] flex flex-col border-r border-zinc-800 bg-[#0c0f0e] transition-[width,transform] duration-200 ${collapsed ? 'lg:w-20' : 'lg:w-64'} w-64 ${mobile ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}`}>
      <div className="flex h-[73px] shrink-0 items-center justify-between gap-2 border-b border-zinc-800 px-5"><Link href="/" className="flex items-center gap-3" title="GreenTrade home"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-emerald-500 to-cyan-600 shadow-lg shadow-emerald-900/30"><Leaf className="h-5 w-5 text-white" /></span><span className={collapsed ? 'lg:hidden' : ''}><span className="block text-lg font-bold tracking-tight">GreenTrade</span><span className="text-[10px] uppercase tracking-widest text-zinc-500">Carbon & climate</span></span></Link><button aria-label="Close mobile navigation" className="lg:hidden" onClick={() => setMobile(false)}><X size={18} /></button></div>
      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-6 custom-scrollbar">{groups.map(g => <div key={g.label}><p className={`mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-zinc-500 ${collapsed ? 'lg:hidden' : ''}`}>{g.label}</p><div className="space-y-1">{g.items.map(([label,href,Icon]) => <Link key={href} href={href} title={label} aria-current={path===href ? 'page' : undefined} className={`flex min-h-10 items-center gap-3 rounded-xl px-3 py-2 text-[13px] transition-colors ${path===href ? 'border border-emerald-500/25 bg-gradient-to-r from-emerald-500/15 to-cyan-500/5 text-emerald-300' : 'border border-transparent text-zinc-400 hover:bg-zinc-800/60 hover:text-white'}`}><Icon className="h-[18px] w-[18px] shrink-0" /><span className={collapsed ? 'lg:hidden' : ''}>{label}</span></Link>)}</div></div>)}</nav>
      <div className="shrink-0 space-y-3 border-t border-zinc-800 p-3"><Link href="/account" className="flex items-center gap-3 rounded-xl bg-zinc-900 p-3"><UserRound className="h-5 w-5 shrink-0 text-emerald-400" /><div className={`min-w-0 flex-1 ${collapsed ? 'lg:hidden' : ''}`}><p className="truncate text-xs font-medium">{w.user?.user_metadata?.name || w.user?.email || 'Your workspace'}</p><p className="mt-1 text-[10px] capitalize text-zinc-500">{w.user?.role || 'Authenticated user'}</p></div><ArrowUpRight className={`h-3 w-3 ${collapsed ? 'lg:hidden' : ''}`} /></Link><button onClick={async () => { await w.logout(); router.replace('/'); }} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs text-zinc-500 hover:bg-zinc-900 hover:text-white">Log out</button><button aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} onClick={() => setCollapsed(!collapsed)} className="hidden w-full items-center gap-3 px-3 py-2 text-xs text-zinc-500 hover:text-white lg:flex">{collapsed ? <PanelLeftOpen size={18} /> : <><PanelLeftClose size={18} />Collapse sidebar</>}</button></div>
    </aside>
    <div className={`min-w-0 transition-[margin] duration-200 ${collapsed ? 'lg:ml-20' : 'lg:ml-64'}`}><div className="sticky top-0 z-50"><div className="flex items-center gap-3 border-b border-zinc-800 bg-zinc-950 px-4 py-2 lg:hidden"><button aria-label="Open sidebar" onClick={() => setMobile(true)} className="rounded-lg border border-zinc-700 p-2"><Menu size={18} /></button><span className="text-xs text-zinc-400">Explore GreenTrade</span></div><NavBar /></div><div id="main-content" className="min-h-[80vh]">{children}</div><Footer /></div>
  </div>;
}
export default function AppShell({ children }: { children: React.ReactNode }) { return <WorkspaceProvider><Shell>{children}</Shell></WorkspaceProvider>; }
