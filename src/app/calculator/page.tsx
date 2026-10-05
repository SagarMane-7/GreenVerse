import Link from "next/link";

export default function CalculatorPage() {
  return (
    <main className="min-h-[calc(100vh-4rem)] mx-auto max-w-3xl px-6 py-24">
      <h1 className="text-3xl font-semibold text-zinc-100">
        Carbon calculator unavailable
      </h1>
      <p className="mt-4 text-zinc-400">
        GreenVerse does not display carbon quantities or prices from default
        assumptions. Carbon estimation requires measured project evidence, an
        identified methodology, and a configured authoritative data source.
      </p>
      <Link
        href="/audit"
        className="mt-8 inline-flex rounded-lg bg-emerald-600 px-4 py-2 font-medium text-white hover:bg-emerald-500"
      >
        Open project evidence analysis
      </Link>
    </main>
  );
}
