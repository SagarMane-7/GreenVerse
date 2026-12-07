"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState, ReactNode } from 'react';

interface WalletContextType {
    address: string | null;
    isConnected: boolean;
    connectAsGuest: () => void;
    connectMetaMask: () => Promise<void>;
    disconnect: () => void;
    isConnecting: boolean;
    hasProvider: boolean;
}

const WalletContext = createContext<WalletContextType | undefined>(undefined);

export function WalletProvider({ children }: { children: ReactNode }) {
    const [address, setAddress] = useState<string | null>(null);
    const [isConnecting, setIsConnecting] = useState(false);
    const [hasProvider, setHasProvider] = useState(false);

    useEffect(() => {
        if (typeof window === 'undefined') return;
        const provider = (window as any).ethereum;
        if (!provider) return;

        setHasProvider(true);

        const syncAccount = async () => {
            try {
                const accounts = await provider.request({ method: 'eth_accounts' });
                setAddress(Array.isArray(accounts) && accounts[0] ? accounts[0] : null);
            } catch {
                setAddress(null);
            }
        };

        const handleAccountsChanged = (accounts: string[]) => {
            setAddress(accounts[0] || null);
        };

        void syncAccount();
        provider.on?.('accountsChanged', handleAccountsChanged);

        return () => provider.removeListener?.('accountsChanged', handleAccountsChanged);
    }, []);

    const connectAsGuest = useCallback(() => {
        setAddress(null);
    }, []);

    const connectMetaMask = useCallback(async () => {
        const provider = typeof window !== 'undefined' ? (window as any).ethereum : undefined;
        if (!provider) return;

        setIsConnecting(true);
        try {
            const accounts = await provider.request({ method: 'eth_requestAccounts' });
            setAddress(Array.isArray(accounts) && accounts[0] ? accounts[0] : null);
        } catch (error) {
            console.error('MetaMask connection failed', error);
        } finally {
            setIsConnecting(false);
        }
    }, []);

    const disconnect = useCallback(() => {
        setAddress(null);
    }, []);

    const value = useMemo<WalletContextType>(() => ({
        address,
        isConnected: !!address,
        connectAsGuest,
        connectMetaMask,
        disconnect,
        isConnecting,
        hasProvider,
    }), [address, connectAsGuest, connectMetaMask, disconnect, hasProvider, isConnecting]);

    return <WalletContext.Provider value={value}>{children}</WalletContext.Provider>;
}

export function useWallet() {
    const context = useContext(WalletContext);
    if (context === undefined) {
        throw new Error('useWallet must be used within a WalletProvider');
    }
    return context;
}
