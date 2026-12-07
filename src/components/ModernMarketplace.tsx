"use client";
import { useEffect, useState } from 'react';
import Link from 'next/link';
import Reveal from './Reveal';
import CryptoPortfolio from './CryptoPortfolio';
import { API_BASE } from '@/lib/mrv';
import { ProjectCards, EmptyState, Notice, panel } from './PlatformUI';
import { Coins, ShoppingCart, MapPin, Leaf, TrendingUp, CheckCircle, Search, Star, Award, Globe, Clock, Shield, ArrowRight, Zap, Recycle, Factory, ExternalLink, TreePine } from 'lucide-react';
type Listing = { id: string; projectName: string; projectType: string; location: string; methodology: string; vintage: string; description: string; priceLabel: string; totalLabel: string; availableLabel: string; verificationStatus: string; rating: number | null; isToucanVerified: boolean; projectUrl?: string; verraId?: string; price: number | null; quantity: number | null };
function normalize(row: any): Listing {
 const price = typeof row.price_usd === 'number' && row.price_usd > 0 ? row.price_usd : null;
 const quantity = typeof row.available_quantity === 'number' ? row.available_quantity : null;
 return { id: String(row.id), projectName: row.name || row.project_name || row.projectName || 'Unnamed listing', projectType: row.project_type || row.projectType || 'Type unavailable', location: row.location || 'Location unavailable', methodology: row.methodology || 'Unavailable', vintage: row.vintage || 'Unavailable', description: row.description || 'No description recorded.', verificationStatus: row.status || 'Unavailable', rating: typeof row.rating === 'number' ? row.rating : null, isToucanVerified: false, price, quantity, priceLabel: price == null ? 'Unavailable' : new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(price), totalLabel: price == null || quantity == null ? 'Unavailable' : new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(price*quantity), availableLabel: quantity == null ? 'Inventory unavailable' : quantity.toLocaleString()+' credits in storage' };
}
export default function ModernMarketplace() {
 const [listings,setListings]=useState<Listing[]>([]); const [loading,setLoading]=useState(true); const [error,setError]=useState('');
 const [searchTerm,setSearchTerm]=useState(''); const [filterType,setFilterType]=useState('all'); const [sortBy,setSortBy]=useState('price');
 const [activeTab,setActiveTab]=useState<'marketplace'|'portfolio'|'mint'>('marketplace'); const [selectedListing,setSelectedListing]=useState<Listing|null>(null);
 async function loadListings() { setLoading(true); setError(''); try { const response=await fetch(API_BASE+'/api/credits/projects'); const body=await response.json(); if(!response.ok) throw new Error(body.error?.message || 'Listing service unavailable.'); setListings(body.projects.map(normalize)); } catch(e) { setListings([]); setError((e as Error).message); } finally {setLoading(false);} }
 useEffect(()=>{void loadListings();},[]);
 useEffect(()=>{ const escape=(e:KeyboardEvent)=>{if(e.key==='Escape')setSelectedListing(null);}; window.addEventListener('keydown',escape); return ()=>window.removeEventListener('keydown',escape);},[]);
 const sortedListings=listings.filter(l=>(l.projectName+' '+l.location).toLowerCase().includes(searchTerm.toLowerCase()) && (filterType==='all'||l.projectType.toLowerCase().includes(filterType))).sort((a,b)=>sortBy==='name'?a.projectName.localeCompare(b.projectName):sortBy==='amount'?(b.quantity??-1)-(a.quantity??-1):(a.price??Infinity)-(b.price??Infinity));
 const handlePurchase=(listing:Listing)=>setSelectedListing(listing);
 const getVerificationIcon=(_status:string)=><Clock className="h-4 w-4 text-zinc-400" />;
 const getProjectTypeIcon=(type:string)=>type.toLowerCase().includes('energy')?<Zap className="h-8 w-8 text-cyan-400" />:<Leaf className="h-8 w-8 text-emerald-400" />;
  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      {/* Hero Section */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-indigo-600/20 via-violet-600/10 to-fuchsia-600/20" />
        <div className="relative z-10 mx-auto max-w-7xl px-4 pt-16 pb-16">
          <Reveal className="text-center max-w-4xl mx-auto">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-indigo-700 text-xs mb-6 border-indigo-900 bg-indigo-900/30 text-indigo-300">
              <CheckCircle className="w-3 h-3" />
              Project-backed carbon marketplace
            </div>
            <h1 className="text-5xl md:text-6xl font-extrabold tracking-tight leading-[1.05]">
              Carbon Credit
              <br />
              <span className="bg-gradient-to-r from-indigo-300 via-violet-300 to-fuchsia-300 bg-clip-text text-transparent">
                Marketplace
              </span>
            </h1>
            <p className="mt-6 text-zinc-300 text-lg md:text-xl max-w-3xl mx-auto">
              Explore authoritative listing records and follow your own projects through evidence review.
              <br />
              <span className="text-sm text-indigo-400 mt-2 inline-block">
                Trading requires legitimate issuance, ownership and configured settlement.
              </span>
            </p>
          </Reveal>
        </div>
      </section>

      {/* Enhanced Navigation Tabs */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 pb-6">
        <Reveal delay={50}>
          <div className="bg-zinc-900/50 backdrop-blur-sm rounded-2xl border border-zinc-800 p-6">
            <div className="flex flex-wrap gap-2 mb-6">
              <button
                onClick={() => setActiveTab('marketplace')}
                className={`px-6 py-3 rounded-xl transition-all duration-200 flex items-center gap-2 ${activeTab === 'marketplace'
                  ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white'
                  : 'bg-zinc-800/50 text-zinc-300 hover:bg-zinc-700/50'
                  }`}
              >
                <ShoppingCart className="w-4 h-4" />
                Marketplace
              </button>
              <button
                onClick={() => setActiveTab('portfolio')}
                className={`px-6 py-3 rounded-xl transition-all duration-200 flex items-center gap-2 ${activeTab === 'portfolio'
                  ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white'
                  : 'bg-zinc-800/50 text-zinc-300 hover:bg-zinc-700/50'
                  }`}
              >
                <Coins className="w-4 h-4" />
                My Portfolio
              </button>
              <button
                onClick={() => setActiveTab('mint')}
                className={`px-6 py-3 rounded-xl transition-all duration-200 flex items-center gap-2 ${activeTab === 'mint'
                  ? 'bg-gradient-to-r from-indigo-600 to-violet-600 text-white'
                  : 'bg-zinc-800/50 text-zinc-300 hover:bg-zinc-700/50'
                  }`}
              >
                <Factory className="w-4 h-4" />
                Mint Credits
              </button>
            </div>

            {/* Stats Dashboard */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-zinc-800/30 rounded-xl p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-emerald-500/20 rounded-lg">
                    <TreePine className="w-5 h-5 text-emerald-400" />
                  </div>
                  <div>
                    <p className="text-zinc-400 text-sm">Stored listings</p>
                    <p className="text-xl font-bold text-zinc-100">{loading ? "Loading…" : error ? "Unavailable" : listings.length}</p>
                  </div>
                </div>
              </div>
              <div className="bg-zinc-800/30 rounded-xl p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-blue-500/20 rounded-lg">
                    <Recycle className="w-5 h-5 text-blue-400" />
                  </div>
                  <div>
                    <p className="text-zinc-400 text-sm">Credits Retired</p>
                    <p className="text-xl font-bold text-zinc-100">Unavailable</p>
                  </div>
                </div>
              </div>
              <div className="bg-zinc-800/30 rounded-xl p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-violet-500/20 rounded-lg">
                    <Shield className="w-5 h-5 text-violet-400" />
                  </div>
                  <div>
                    <p className="text-zinc-400 text-sm">Settlement</p>
                    <p className="text-xl font-bold text-zinc-100">Not configured</p>
                  </div>
                </div>
              </div>
              <div className="bg-zinc-800/30 rounded-xl p-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-orange-500/20 rounded-lg">
                    <TrendingUp className="w-5 h-5 text-orange-400" />
                  </div>
                  <div>
                    <p className="text-zinc-400 text-sm">Avg Price</p>
                    <p className="text-xl font-bold text-zinc-100">Unavailable</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </Reveal>
      </section>

      {/* Filters Section - Only show for marketplace */}
      {activeTab === 'marketplace' && (
        <section className="relative z-10 mx-auto max-w-7xl px-4 pb-8">
          <Reveal delay={100}>
            <div className="bg-zinc-900/50 backdrop-blur-sm rounded-2xl border border-zinc-800 p-6">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                {/* Search */}
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-zinc-400 w-4 h-4" />
                  <input
                    type="text"
                    placeholder="Search listings..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full bg-zinc-800/50 border border-zinc-700 rounded-xl pl-10 pr-4 py-3 text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                  />
                </div>

                {/* Filter by Type */}
                <select
                  value={filterType}
                  onChange={(e) => setFilterType(e.target.value)}
                  className="bg-zinc-800/50 border border-zinc-700 rounded-xl px-4 py-3 text-zinc-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="all">All Project Types</option>
                  <option value="forest">Forest Conservation</option>
                  <option value="renewable">Renewable Energy</option>
                  <option value="blue">Blue Carbon</option>
                  <option value="efficiency">Energy Efficiency</option>
                </select>

                {/* Sort By */}
                <select
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value)}
                  className="bg-zinc-800/50 border border-zinc-700 rounded-xl px-4 py-3 text-zinc-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="price">Sort by Price</option>
                  <option value="name">Sort by Name</option>
                  <option value="amount">Sort by Amount</option>
                </select>

                {/* Results Count */}
                <div className="flex items-center justify-center bg-gradient-to-r from-indigo-600/20 to-violet-600/20 rounded-xl px-4 py-3 border border-indigo-500/20">
                  <span className="text-zinc-300 font-medium">{sortedListings.length} matching listings</span>
                </div>
              </div>
            </div>
          </Reveal>
        </section>
      )}

      {error && <div className="mx-auto max-w-7xl px-4 pb-6"><Notice error>{error}<button onClick={loadListings} className="ml-4 underline">Retry</button></Notice></div>}
      {/* Marketplace Grid - Only show for marketplace tab */}
      {activeTab === 'marketplace' && (
        <section className="relative z-10 mx-auto max-w-7xl px-4 pb-16">
          {loading && <p className="py-8 text-zinc-400">Loading authoritative listings…</p>}
          {!loading && !error && !sortedListings.length && <EmptyState title={listings.length ? "No listings match your filters" : "No tradable listings yet"} description="Listings appear here only after legitimate issuance and authoritative registration. Explore projects under verification below or start your own evidence workflow." href="/projects" />}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {sortedListings.map((listing, index) => (
              <Reveal key={listing.id} delay={index * 50}>
                <div className="group bg-zinc-900/30 backdrop-blur-sm rounded-2xl border border-zinc-800 overflow-hidden hover:border-indigo-500/50 transition-all duration-300 hover:scale-[1.02] hover:shadow-xl hover:shadow-indigo-500/10">

                  {/* Project Header */}
                  <div className="relative h-48 bg-gradient-to-br from-indigo-600/10 via-violet-600/5 to-fuchsia-600/10 p-6 flex items-center justify-center">
                    <div className="text-center">
                      {getProjectTypeIcon(listing.projectType)}
                      <div className="mt-2 text-sm font-medium text-zinc-300">{listing.projectType}</div>
                    </div>

                    {/* Verification Badge */}
                    <div className="absolute top-4 right-4 flex items-center gap-2 bg-zinc-900/80 backdrop-blur-sm rounded-full px-3 py-1">
                      {getVerificationIcon(listing.verificationStatus)}
                      <span className="text-xs font-medium text-emerald-400 capitalize">
                        {listing.verificationStatus}
                      </span>
                    </div>

                    {/* Rating */}
                    <div className="absolute top-4 left-4 flex items-center gap-1 bg-zinc-900/80 backdrop-blur-sm rounded-full px-3 py-1">
                      <Star className="w-3 h-3 text-yellow-400 fill-current" />
                      <span className="text-xs font-medium text-yellow-400">{listing.rating ?? "Unrated"}</span>
                    </div>
                  </div>

                  {/* Project Details */}
                  <div className="p-6">
                    <div className="flex items-start justify-between mb-2">
                      <h3 className="text-lg font-bold text-zinc-100 line-clamp-2 group-hover:text-indigo-300 transition-colors flex-1">
                        {listing.projectName}
                      </h3>
                      {listing.isToucanVerified && (
                        <div className="ml-2 flex items-center gap-1 bg-gradient-to-r from-emerald-500/20 to-green-500/20 border border-emerald-500/30 rounded-full px-2 py-1">
                          <CheckCircle className="w-3 h-3 text-emerald-400" />
                          <span className="text-xs font-medium text-emerald-400">Toucan</span>
                        </div>
                      )}
                    </div>

                    <div className="space-y-2 mb-4">
                      <div className="flex items-center gap-2 text-sm text-zinc-400">
                        <MapPin className="w-4 h-4" />
                        {listing.location}
                      </div>
                      <div className="flex items-center gap-2 text-sm text-zinc-400">
                        <Award className="w-4 h-4" />
                        {listing.methodology} • Vintage {listing.vintage}
                        {listing.verraId && (
                          <span className="text-xs bg-zinc-800/50 px-2 py-0.5 rounded">
                            {listing.verraId}
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-2 text-sm text-zinc-400">
                        <Leaf className="w-4 h-4" />
                        {listing.availableLabel}
                      </div>
                    </div>

                    <p className="text-sm text-zinc-300 mb-4 line-clamp-2">
                      {listing.description}
                    </p>

                    {/* Pricing */}
                    <div className="bg-zinc-800/50 rounded-xl p-4 mb-4">
                      <div className="flex justify-between items-center">
                        <div>
                          <div className="text-2xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
                            {listing.priceLabel}
                          </div>
                          <div className="text-sm text-zinc-400">USD per tCO2e</div>
                        </div>
                        <div className="text-right">
                          <div className="text-lg font-semibold text-zinc-100">
                            {listing.totalLabel}
                          </div>
                          <div className="text-sm text-zinc-400">total value</div>
                        </div>
                      </div>
                    </div>

                    {/* Action Buttons */}
                    <div className="space-y-3">
                      {listing.projectUrl && (
                        <a
                          href={listing.projectUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="w-full bg-zinc-800/50 hover:bg-zinc-700/50 border border-zinc-700 hover:border-zinc-600 text-zinc-300 hover:text-zinc-100 font-medium py-2 px-4 rounded-xl transition-all duration-200 flex items-center justify-center gap-2"
                        >
                          <ExternalLink className="w-4 h-4" />
                          View on Registry
                        </a>
                      )}

                      {/* Purchase Button */}
                      <button
                        onClick={() => handlePurchase(listing)}
                        className="w-full bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold py-3 px-4 rounded-xl transition-all duration-200 flex items-center justify-center gap-2 group/btn"
                      >
                        <ShoppingCart className="w-4 h-4" />
                        View listing details
                        <ArrowRight className="w-4 h-4 group-hover/btn:translate-x-1 transition-transform" />
                      </button>
                    </div>
                  </div>
                </div>
              </Reveal>
            ))}
          </div>
        </section>
      )}


      {activeTab === 'portfolio' && <section className="mx-auto max-w-7xl px-4 pb-8"><CryptoPortfolio /></section>}
      {activeTab === 'mint' && <section className="mx-auto max-w-7xl px-4 pb-10"><div className="grid gap-6 md:grid-cols-2"><div className={panel}><Factory className="mb-4 h-9 w-9 text-emerald-400" /><h2 className="text-xl font-semibold">Project → Evidence → Independent review</h2><p className="my-4 text-zinc-400">Start with a real project and submit baseline/current evidence. Review approval is not carbon issuance.</p><Link href="/projects" className="btn-primary">Create or manage a project</Link></div><div className={panel}><h2 className="text-xl font-semibold">Mint carbon credits</h2><p className="my-4 text-zinc-400">A validated methodology, authorized issuer and configured contract are required. RGB evidence alone cannot quantify verified CO₂e.</p><button disabled className="w-full rounded-xl bg-zinc-800 p-3 text-zinc-500">Minting unavailable</button></div></div></section>}
      <section className="mx-auto max-w-7xl px-4 pb-16"><ProjectCards /></section>
      {selectedListing && <div role="dialog" aria-modal="true" aria-label="Listing details" className="fixed inset-0 z-[80] flex items-center justify-center bg-black/80 p-5" onClick={() => setSelectedListing(null)}><div className="w-full max-w-xl space-y-5 rounded-2xl border border-zinc-700 bg-zinc-900 p-8" onClick={e => e.stopPropagation()}><div className="flex items-start justify-between gap-4"><h2 className="text-2xl font-bold">{selectedListing.projectName}</h2><button aria-label="Close listing details" onClick={() => setSelectedListing(null)}>✕</button></div><p className="text-zinc-400">{selectedListing.description}</p><dl className="grid grid-cols-2 gap-4 text-sm"><div><dt>Location</dt><dd>{selectedListing.location}</dd></div><div><dt>Stored price</dt><dd>{selectedListing.priceLabel}</dd></div><div><dt>Methodology</dt><dd>{selectedListing.methodology}</dd></div><div><dt>Inventory</dt><dd>{selectedListing.availableLabel}</dd></div></dl><Notice>Trading unavailable until verified issuance and settlement are configured.</Notice><button disabled className="w-full rounded-xl bg-emerald-900 p-3 text-emerald-200 opacity-50">Purchase unavailable</button></div></div>}
    </div>
  );
}

