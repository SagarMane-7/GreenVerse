"use client";

import Link from "next/link";
import { useState } from "react";
import { User } from "lucide-react";
import WalletConnectionButton from "@/components/WalletConnectionButton";

export default function NavBar() {
	const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

	return (
		<header className="sticky top-0 z-50 bg-zinc-950 border-b border-zinc-800">
			<div className="mx-auto max-w-7xl px-4 py-3 flex items-center justify-between gap-4">
				<Link href="/" className="group inline-flex items-center gap-2">
					<span className="relative inline-flex h-6 w-6 items-center justify-center rounded-md bg-gradient-to-br from-emerald-500/80 to-cyan-500/80">
						<span className="absolute inset-0 rounded-md blur-sm bg-emerald-400/50" />
						<span className="relative h-2 w-2 rounded-sm bg-white/95" />
					</span>
					<span className="font-semibold tracking-tight text-zinc-100">GreenTrade</span>
				</Link>

				{/* Desktop Navigation */}
				<div className="hidden lg:block text-xs text-zinc-500">Carbon &amp; Climate Platform</div>

				<div className="flex items-center gap-3">
					{/* Mobile hamburger menu */}
					<button
						onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
						className="lg:hidden p-2 rounded-lg hover:bg-emerald-900/20 transition-colors"
						aria-label="Toggle menu"
					>
						<svg className="w-5 h-5 text-zinc-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							{mobileMenuOpen ? (
								<path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
							) : (
								<path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
							)}
						</svg>
					</button>

					<Link href="/account" className="hidden sm:flex items-center gap-2 text-sm text-zinc-400 hover:text-white"><User className="h-4 w-4" />Account</Link>{/* Connect Button - Always visible */}
					<WalletConnectionButton />
				</div>
			</div>

			{/* Mobile Menu */}
			{mobileMenuOpen && (
				<div className="lg:hidden border-t border-zinc-800 bg-zinc-950 max-h-[70vh] overflow-y-auto ai-tools-scroll">
					<div className="px-4 py-4 space-y-2">
						{/* Mobile links mirror the primary sidebar without a second modal. */}
						<div className="py-2">
							<div className="text-xs font-medium text-emerald-500 uppercase tracking-wide px-3 py-1 mb-1">AI Tools</div>
							<Link
								href="/ai-calculator"
								onClick={() => setMobileMenuOpen(false)}
								className="block px-3 py-2 ml-3 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
							>
								🧮 AI Carbon Calculator
							</Link>
							<Link
								href="/plastic-calculator"
								onClick={() => setMobileMenuOpen(false)}
								className="block px-3 py-2 ml-3 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
							>
								♻️ AI Plastic Calculator
							</Link>
							<Link
								href="/water-calculator"
								onClick={() => setMobileMenuOpen(false)}
								className="block px-3 py-2 ml-3 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
							>
								💧 Water Footprint Calculator
							</Link>
							<Link
								href="/event-planner"
								onClick={() => setMobileMenuOpen(false)}
								className="block px-3 py-2 ml-3 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
							>
								📅 Event Planner
							</Link>
							<Link
								href="/plastic-tracker"
								onClick={() => setMobileMenuOpen(false)}
								className="block px-3 py-2 ml-3 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
							>
								🗑️ Plastic Tracker
							</Link>
							<Link
								href="/audit"
								onClick={() => setMobileMenuOpen(false)}
								className="block px-3 py-2 ml-3 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
							>
								🔍 Audit System
							</Link>
						</div>

						<Link
							href="#how-it-works"
							onClick={() => setMobileMenuOpen(false)}
							className="block px-3 py-2 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
						>
							How it works
						</Link>
						<Link
							href="/#why"
							onClick={() => setMobileMenuOpen(false)}
							className="block px-3 py-2 rounded-lg text-zinc-300 hover:bg-emerald-900/20 transition-colors"
						>
							Why GreenTrade
						</Link>
						<Link
							href="/dashboard"
							onClick={() => setMobileMenuOpen(false)}
							className="block px-3 py-2 rounded-lg text-white bg-gradient-to-r from-emerald-600 to-cyan-600 hover:opacity-90 transition text-center"
						>
							Dashboard
						</Link>
					</div>
				</div>
			)}

		</header>
	);
}
