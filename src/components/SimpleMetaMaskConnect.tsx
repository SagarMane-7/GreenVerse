"use client";
import { useState, useEffect } from "react";
import { useConnect, useDisconnect, useActiveAccount, useActiveWalletChain, useSwitchActiveWalletChain, useActiveWallet } from "thirdweb/react";
import { createWallet } from "thirdweb/wallets";
import { sepolia } from "thirdweb/chains";
import { client } from "@/app/client";

export default function SimpleMetaMaskConnect() {
  const { connect, isConnecting } = useConnect();
  const { disconnect } = useDisconnect();
  const account = useActiveAccount();
  const wallet = useActiveWallet();
  const chain = useActiveWalletChain();
  const switchChain = useSwitchActiveWalletChain();
  const [errorMsg, setErrorMsg] = useState("");
  const [hasMetamask, setHasMetamask] = useState(true);

  useEffect(() => {
    if (typeof window !== "undefined") {
      setHasMetamask(!!(window as any).ethereum);
    }
  }, []);

  if (!client) {
    return <p className="text-sm text-amber-500">Wallet testing not configured</p>;
  }

  if (!hasMetamask) {
    return <p className="text-sm text-amber-500">MetaMask not detected</p>;
  }

  const handleConnect = async () => {
    setErrorMsg("");
    try {
      const metamask = createWallet("io.metamask");
      await connect(async () => {
        await metamask.connect({ client: client! });
        return metamask;
      });
    } catch (error: any) {
      const msg = error?.message?.toLowerCase() || "";
      if (msg.includes("rejected") || msg.includes("cancelled") || msg.includes("user rejected") || error?.code === 4001) {
        setErrorMsg("Wallet connection cancelled");
      } else {
        setErrorMsg("Failed to connect wallet");
      }
    }
  };

  const handleDisconnect = () => {
    if (wallet) {
      disconnect(wallet);
    }
  };

  if (account) {
    const isWrongNetwork = chain?.id !== sepolia.id;
    return (
      <div className="space-y-4">
        {isWrongNetwork ? (
          <div>
            <p className="text-red-400 font-semibold mb-2">Wrong network</p>
            <button 
              onClick={() => switchChain(sepolia)}
              className="px-4 py-2 bg-amber-600 text-white rounded-lg hover:bg-amber-500 transition"
            >
              Switch to Sepolia
            </button>
          </div>
        ) : (
          <div>
            <p className="text-emerald-400 font-semibold">Wallet connected</p>
            <p className="font-mono text-sm text-zinc-300 mt-1">{account.address}</p>
            <p className="text-sm text-zinc-400">Network: Sepolia</p>
          </div>
        )}
        <button 
          onClick={handleDisconnect}
          className="px-4 py-2 border border-zinc-700 bg-zinc-800 text-zinc-300 rounded-lg hover:bg-zinc-700 transition block mt-4"
        >
          Disconnect Wallet
        </button>
        {errorMsg && <p className="text-red-400 text-sm mt-2">{errorMsg}</p>}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <button 
        disabled={isConnecting}
        onClick={handleConnect}
        className="px-4 py-2 bg-cyan-600 text-white rounded-lg hover:bg-cyan-500 transition disabled:opacity-50"
      >
        {isConnecting ? "Connecting..." : "Connect Wallet"}
      </button>
      {errorMsg && <p className="text-red-400 text-sm inline-block ml-4">{errorMsg}</p>}
    </div>
  );
}
