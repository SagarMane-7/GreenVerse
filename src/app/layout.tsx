import type { Metadata } from "next";

import "./globals.css";

import NavBar from "../components/NavBar";
import Footer from "../components/Footer";
import AppShell from "../components/AppShell";

import { WalletProvider } from "../lib/walletContext";



export const metadata: Metadata = {
  title: "GreenVerse: AI-based Digital Carbon Credit Verification and Validation System",
  description: "GreenVerse: AI-based Digital Carbon Credit Verification and Validation System within GreenTrade.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className="font-sans">
        <WalletProvider>
          <AppShell>{children}</AppShell>
        </WalletProvider>
      </body>
    </html>
  );
}
