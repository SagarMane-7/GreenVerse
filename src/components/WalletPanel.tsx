"use client";

import SimpleMetaMaskConnect from "./SimpleMetaMaskConnect";

export default function WalletPanel() {
  return (
    <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-6">
      <h3 className="mb-4 text-xl font-semibold text-zinc-100">Wallet connection</h3>
      <SimpleMetaMaskConnect />
    </div>
  );
}
