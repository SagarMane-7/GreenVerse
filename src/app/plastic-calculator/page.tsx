export const metadata = {
  title: "Plastic footprint unavailable | GreenVerse",
  description: "Plastic estimates require measured inputs and a configured methodology.",
};

export default function PlasticCalculatorPage() {
  return (
    <main className="min-h-screen bg-zinc-950 px-6 py-24 text-zinc-100">
      <div className="mx-auto max-w-3xl">
        <h1 className="text-3xl font-semibold">Plastic footprint unavailable</h1>
        <p className="mt-4 text-zinc-400">
          No sample quantities or environmental impact values are shown. A
          measured-input provider and documented methodology must be configured
          before this feature can return an estimate.
      </p>
      </div>
    </main>
  );
}
