import Link from "next/link";

export const metadata = {
  title: "AI carbon calculator unavailable | GreenVerse",
  description: "Carbon estimates require a configured provider and accounting methodology.",
};

export default function AICalculatorPage() {
  return (
    <main className="min-h-screen bg-zinc-950 px-6 py-24 text-zinc-100">
      <div className="mx-auto max-w-3xl">
        <h1 className="text-3xl font-semibold">AI carbon calculator unavailable</h1>
        <p className="mt-4 text-zinc-400">
          GreenVerse does not substitute industry averages, prices, credits, or
          confidence values when a provider is unavailable. Use the evidence
          workflow for project images, or configure a reviewed accounting
          provider and methodology before displaying an estimate.
        </p>
        <Link href="/audit" className="mt-8 inline-flex rounded-lg bg-emerald-600 px-4 py-2 font-medium text-white">
          Open project evidence analysis
        </Link>
      </div>
    </main>
  );
}
