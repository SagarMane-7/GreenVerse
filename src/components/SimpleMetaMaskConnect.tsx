"use client";
import { useWallet } from '@/lib/walletContext';
export default function SimpleMetaMaskConnect() {
 const { address, isConnecting, connectMetaMask, disconnect } = useWallet();
 return <section className="space-y-4"><p>{address || 'Wallet not connected'}</p><button disabled={isConnecting} onClick={address ? disconnect : connectMetaMask}>{isConnecting ? 'Awaiting wallet' : address ? 'Disconnect' : 'Connect injected wallet'}</button><p>A connected wallet is not application authentication or evidence of carbon credit ownership.</p></section>;
}
