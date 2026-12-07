"use client";

import { Wallet, LogOut } from "lucide-react";
import { useWallet } from "@/lib/walletContext";

export default function WalletConnectionButton() {
  const { address, isConnected, connectMetaMask, disconnect, isConnecting, hasProvider } = useWallet();

  if (isConnected && address) {
    return (
      <button
        type="button"
        onClick={disconnect}
        className="flex items-center gap-2 rounded-full border border-zinc-700 bg-zinc-800/60 px-3 py-1.5 text-sm text-zinc-200 transition-colors hover:bg-zinc-800"
      >
        <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
        {address.slice(0, 6)}...{address.slice(-4)}
        <LogOut className="h-3 w-3" />
      </button>
    );
  }

  if (!hasProvider) {
    return null;
  }

  return (
    <button
      type="button"
      onClick={connectMetaMask}
      className="flex items-center gap-2 rounded-full bg-gradient-to-r from-emerald-600 to-cyan-600 px-4 py-1.5 text-sm font-medium text-white shadow-lg shadow-emerald-900/20 transition-all hover:from-emerald-500 hover:to-cyan-500"
    >
      {isConnecting ? "Connecting..." : "Connect Wallet"}
      <Wallet className="h-3 w-3" />
    </button>
  );
}
