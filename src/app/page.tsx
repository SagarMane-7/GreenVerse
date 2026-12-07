"use client";

import Link from "next/link";

import { useEffect, useState } from "react";
import Reveal from "../components/Reveal";
// CursorMascot removed
import dynamic from "next/dynamic";

const PresentationGrid = dynamic(() => import("@/components/PresentationGrid"), {
  loading: () => <div className="h-96 w-full animate-pulse bg-zinc-900/50 rounded-3xl" />
});
const SlidesSection = dynamic(() => import("@/components/SlidesSection"), {
  loading: () => <div className="h-32 w-full animate-pulse bg-zinc-900/50" />
});
const AutoSlideshow = dynamic(() => import("@/components/AutoSlideshow"), {
  loading: () => <div className="h-[500px] w-full animate-pulse bg-zinc-900/50 rounded-3xl" />
});

export default function Home() {
  return (
    <div className="relative overflow-hidden bg-zinc-950">
      {/* CursorMascot removed */}
      <AmbientBackground />

      {/* Hero - Redesigned */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 pt-20 pb-24 md:pt-32 md:pb-40 flex flex-col items-center text-center">
        <Reveal>
          <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 backdrop-blur-md px-4 py-1.5 text-emerald-400 text-sm font-medium mb-8">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            Digital Carbon Market & MRV Platform
          </div>

          <h1 className="text-6xl md:text-7xl lg:text-8xl font-bold tracking-tighter text-white mb-6">
            The Future of <br className="hidden md:block" />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-emerald-400 to-cyan-400">
              Carbon Trading
            </span>
          </h1>

          <p className="text-zinc-400 text-lg md:text-xl max-w-2xl mx-auto mb-10 leading-relaxed">
            Explore carbon markets and sustainability tools with <span className="text-white font-medium">GreenTrade</span>. Build reviewable project evidence with <span className="text-white font-medium">GreenVerse MRV</span>.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <CTA
              href="/dashboard"
              label="Explore the Platform"
            />
            <CTA href="#features" label="Learn More" variant="secondary" />
          </div>
        </Reveal>

        {/* Floating Abstract Visuals replacing the iframe for a cleaner look */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 -z-10 w-[800px] h-[800px] opacity-30 pointer-events-none">
          <div className="absolute inset-0 bg-gradient-to-tr from-emerald-500/20 to-cyan-500/20 rounded-full blur-[100px] animate-pulse" />
        </div>
      </section>

      <Reveal delay={250} className="relative z-20 pointer-events-auto max-w-5xl mx-auto -mt-12 mb-20">
        <StatsRow />
      </Reveal>

      {/* Features */}
      <section id="features" className="relative z-10 mx-auto max-w-7xl px-4 py-12 md:py-16">
        <Reveal className="text-center mb-10">
          <h2 className="text-3xl md:text-5xl font-bold text-zinc-900 dark:text-zinc-100">Built for a climate positive economy</h2>
          <p className="text-zinc-600 dark:text-zinc-400 mt-3">High-utility features that make carbon markets usable and trustworthy.</p>
        </Reveal>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <FeatureCard title="Carbon Marketplace" desc="Explore stored listings. Trading requires verified issuance and settlement." icon={
            <IconSpark />
          } />
          <FeatureCard title="Sustainability Tools" desc="Plan your inputs with carbon, plastic and water footprint tools." icon={<IconBrain />} />
          <FeatureCard title="Project Workspace" desc="Create owned projects and follow their evidence review progress." icon={<IconChart />} />
          <FeatureCard title="Evidence Screening" desc="Review metadata, image changes and warnings from actual submissions." icon={<IconShield />} />
          <FeatureCard title="Blockchain Evidence" desc="Inspect receipt evidence when a supported chain and contract are configured." icon={<IconBlock />} />
          <FeatureCard title="Portfolio Tools" desc="Follow your projects and audits. Issued holdings require an ownership ledger." icon={<IconWallet />} />
        </div>
      </section>

      {/* Auto-changing Slideshow for Main Features */}
      

      {/* How it works */}
      <section id="how-it-works" className="relative z-10 mx-auto max-w-7xl px-4 py-12 md:py-16">
        <Reveal className="text-center mb-10">
          <h2 className="text-3xl md:text-5xl font-bold">How GreenTrade works</h2>
          <p className="text-zinc-600 dark:text-zinc-400 mt-3">Three steps to climate positive action.</p>
        </Reveal>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <StepCard step="01" title="Connect wallet" desc="Use your wallet to access markets and tools securely." />
          <StepCard step="02" title="Trade & offset" desc="Buy, sell, and retire credits with one click." />
          <StepCard step="03" title="Track impact" desc="Monitor holdings, price trends, and offset progress." />
        </div>
      </section>

      {/* MetaMask-style presentation grid */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 py-12 md:py-16">
        
      </section>

      {/* Slide-band */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 py-8 md:py-10">
        
      </section>

      {/* Why */}
      <section id="why" className="relative z-10 mx-auto max-w-7xl px-4 py-12 md:py-20">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
          <Reveal>
            <div className="relative overflow-hidden rounded-3xl border border-zinc-200 bg-white p-8">
              <div className="absolute -top-24 -right-24 h-56 w-56 rounded-full bg-emerald-300/20 blur-3xl" />
              <h3 className="text-2xl md:text-3xl font-semibold mb-3 text-zinc-900">Carbon credits with purpose</h3>
              <p className="text-zinc-700">
                GreenTrade brings project evidence, sustainability planning and market interfaces together. GreenVerse supports pre-verification with traceable image analysis, secure reports and independent review.
              </p>
            </div>
          </Reveal>
          <Reveal delay={100}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <MiniCard title="Project Evidence" desc="Submit baseline and current images for reproducible analysis." />
              <MiniCard title="Transparency" desc="Stored hashes, audit history and independent reviewer decisions." />
              <MiniCard title="Intelligence" desc="Pixel-derived evidence with clear methodology limitations." />
              <MiniCard title="Impact" desc="Explore sustainability actions and review project evidence." />
            </div>
          </Reveal>
        </div>
      </section>

      {/* CTA */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 py-14">
        <div className="relative overflow-hidden rounded-3xl border border-emerald-300/40 bg-gradient-to-br from-emerald-100 via-white to-cyan-100 p-10 text-center">
          <div className="absolute -inset-24 -z-10 bg-[radial-gradient(circle_at_center,rgba(16,185,129,0.25),transparent_60%)]" />
          <h3 className="text-2xl md:text-3xl font-bold text-zinc-900">Ready to build a climate positive portfolio?</h3>
          <p className="text-zinc-700 mt-2">Create a project and begin your GreenVerse evidence workflow.</p>

        </div>
      </section>
    </div>
  );
}

function AmbientBackground() {
  return (
    <div className="pointer-events-none absolute inset-0 -z-10">
      <div className="absolute -top-32 -left-24 h-96 w-96 rounded-full bg-gradient-to-tr from-rose-400/20 to-pink-300/10 blur-3xl animate-pulse" />
      <div className="absolute -bottom-24 -right-16 h-[28rem] w-[28rem] rounded-full bg-gradient-to-tr from-rose-300/16 to-violet-300/10 blur-3xl animate-pulse [animation-delay:200ms]" />
      <div className="absolute top-1/3 left-1/2 -translate-x-1/2 h-80 w-80 rounded-full bg-gradient-to-tr from-pink-300/14 to-violet-300/8 blur-3xl animate-pulse [animation-delay:400ms]" />
    </div>
  );
}

// Removed grid overlay to prevent any light-mode bleed-through
function CTA({ href, label, variant = "primary", onClick }: { href: string; label: string; variant?: "primary" | "secondary"; onClick?: (e: React.MouseEvent) => void }) {
  const base =
    "group relative inline-flex items-center justify-center rounded-xl px-6 py-3 font-semibold transition-all duration-300";
  if (variant === "secondary") {
    return (
      <Link href={href} onClick={onClick} className={`btn-secondary ${base}`}>
        <span className="relative">{label}</span>
      </Link>
    );
  }
  return (
    <Link
      href={href}
      onClick={onClick}
      className={`${base} text-white bg-gradient-to-r from-indigo-600 via-violet-600 to-fuchsia-600 shadow-[0_10px_30px_-10px_rgba(99,102,241,0.6)] hover:shadow-[0_20px_40px_-12px_rgba(168,85,247,0.6)]`}
    >
      <span className="absolute -inset-px rounded-xl bg-gradient-to-r from-indigo-400/30 to-fuchsia-400/30 blur opacity-0 group-hover:opacity-100 transition-opacity" />
      <span className="relative">{label}</span>
    </Link>
  );
}

function FeatureCard({
  title,
  desc,
  icon,
}: {
  title: string;
  desc: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="group relative overflow-hidden rounded-2xl p-[1px] bg-gradient-to-br from-indigo-200 via-fuchsia-200 to-pink-100 transition-all duration-300 hover:scale-[1.02] hover:-translate-y-2 hover:shadow-[0_20px_40px_-12px_rgba(99,102,241,0.4)] cursor-pointer">
      <div className="relative rounded-2xl bg-white border border-zinc-200 p-6 dark:bg-zinc-900 dark:border-zinc-800 transition-all duration-300 group-hover:border-indigo-400 dark:group-hover:border-indigo-500">
        <div className="absolute -top-24 -right-24 h-48 w-48 rounded-full bg-emerald-300/20 blur-2xl transition-opacity duration-300 group-hover:bg-emerald-300/30" />


        <div className="mb-3 text-indigo-600 dark:text-indigo-300 transition-transform duration-300 group-hover:scale-110 group-hover:rotate-6">
          {icon}
        </div>


        <h3 className="text-xl font-semibold mb-1 text-zinc-900 dark:text-zinc-100 transition-colors duration-300 group-hover:text-indigo-600 dark:group-hover:text-indigo-400">
          {title}
        </h3>

        <p className="text-zinc-700 dark:text-zinc-300 text-sm">{desc}</p>


        <div className="absolute inset-0 bg-gradient-to-br from-indigo-500/5 via-fuchsia-500/5 to-pink-500/5 opacity-0 group-hover:opacity-100 transition-opacity duration-300 rounded-2xl pointer-events-none" />
      </div>
    </div>
  );
}

function StepCard({ step, title, desc }: { step: string; title: string; desc: string }) {
  return (
    <div className="relative overflow-hidden rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-900">
      <div className="absolute -top-24 -right-24 h-48 w-48 rounded-full bg-cyan-300/20 blur-2xl" />
      <span className="text-indigo-700 text-xs font-mono">{step}</span>
      <h4 className="text-xl font-semibold mt-1 text-zinc-900 dark:text-zinc-100">{title}</h4>
      <p className="text-zinc-700 dark:text-zinc-300 mt-1 text-sm">{desc}</p>
    </div>
  );
}

function MiniCard({ title, desc }: { title: string; desc: string }) {
  return (
    <div className="relative rounded-2xl border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
      <h5 className="font-semibold text-zinc-900 dark:text-zinc-100">{title}</h5>
      <p className="text-zinc-700 dark:text-zinc-300 text-sm mt-1">{desc}</p>
    </div>
  );
}

function StatsRow() {
  const stats = [
    { label: "Credits Listed", value: "Unavailable" },
    { label: "Avg. Spread", value: "Unavailable" },
    { label: "Carbon Retired", value: "Unavailable" },
  ];
  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
      {stats.map((s) => (
        <div key={s.label} className="rounded-xl border border-zinc-200 bg-white p-5 text-center dark:border-zinc-800 dark:bg-zinc-900">
          <div className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">{s.value}</div>
          <div className="text-xs text-zinc-600 dark:text-zinc-400 mt-1">{s.label}</div>
        </div>
      ))}
    </div>
  );
}

// Minimal inline icons 
function IconSpark() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-emerald-300">
      <path d="M12 2l2.2 6.2L20 10l-5.8 1.8L12 18l-2.2-6.2L4 10l5.8-1.8L12 2z" fill="currentColor" opacity="0.9" />
    </svg>
  );
}
function IconBrain() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-emerald-300">
      <path d="M8 6a4 4 0 0 0-4 4v1a3 3 0 0 0 3 3v2a3 3 0 1 0 6 0V7a3 3 0 0 0-5-1zM19 10a3 3 0 0 0-3-3h-1v9a3 3 0 1 0 6 0v-1a4 4 0 0 0-2-5z" fill="currentColor" />
    </svg>
  );
}
function IconChart() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-emerald-300">
      <path d="M4 19h16M7 16l3-3 3 2 4-5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
function IconShield() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-emerald-300">
      <path d="M12 3l7 4v5c0 5-3.5 7.5-7 9-3.5-1.5-7-4-7-9V7l7-4z" stroke="currentColor" strokeWidth="2" />
      <path d="M9.5 12.5l2 2 3-3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
function IconBlock() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-emerald-300">
      <path d="M4 7l8-4 8 4-8 4-8-4zM4 17l8 4 8-4M4 12l8 4 8-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
function IconWallet() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" className="text-emerald-300">
      <path d="M20 7H6a3 3 0 0 0-3 3v5a3 3 0 0 0 3 3h14V7z" stroke="currentColor" strokeWidth="2" />
      <path d="M16 12h3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
