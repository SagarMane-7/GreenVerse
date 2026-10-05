"use client";

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

interface WalletContextType {
    address: string | null;
    isConnected: boolean;
    connectAsGuest: () => void;
    connectMetaMask: () => Promise<void>;
    disconnect: () => void;
    isConnecting: boolean;
}

const WalletContext = createContext<WalletContextType | undefined>(undefined);

export function WalletProvider({ children }: { children: ReactNode }) {
    const [address, setAddress] = useState<string | null>(null);
    const [isConnecting, setIsConnecting] = useState(false);

    useEffect(() => {
        const provider = (window as any).ethereum;
        if (!provider) return;
        const changed = (accounts: string[]) => setAddress(accounts[0] || null);
        provider.request({ method: 'eth_accounts' }).then(changed).catch(() => setAddress(null));
        provider.on?.('accountsChanged', changed);
        return () => provider.removeListener?.('accountsChanged', changed);
    }, []);
    const connectAsGuest = () => { setAddress(null); };

    const connectMetaMask = async () => {
        setIsConnecting(true);
        try {
            if (typeof window !== 'undefined' && (window as any).ethereum) {
                const accounts = await (window as any).ethereum.request({ method: 'eth_requestAccounts' });
                if (accounts.length > 0) {
                    setAddress(accounts[0]);

                }
            } else {
                alert("Wallet provider unavailable.");
                connectAsGuest();
            }
        } catch (error) {
            console.error("MetaMask connection failed", error);
            alert("Wallet connection failed.");
        } finally {
            setIsConnecting(false);
        }
    };

    const disconnect = () => {
        setAddress(null);

    };

    return (
        <WalletContext.Provider value={{
            address,
            isConnected: !!address,
            connectAsGuest,
            connectMetaMask,
            disconnect,
            isConnecting
        }}>
            {children}
        </WalletContext.Provider>
    );
}

export function useWallet() {
    const context = useContext(WalletContext);
    if (context === undefined) {
        throw new Error('useWallet must be used within a WalletProvider');
    }
    return context;
}
