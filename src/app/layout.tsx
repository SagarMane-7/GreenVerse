import type { Metadata } from "next";

import "./globals.css";

import NavBar from "../components/NavBar";
import Footer from "../components/Footer";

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
            <div className="min-h-screen flex flex-col bg-zinc-950 text-zinc-100">
              <NavBar />
              <main className="flex-1">{children}</main>
              <Footer />
            </div>
          </WalletProvider>

      </body>
    </html>
  );
}
