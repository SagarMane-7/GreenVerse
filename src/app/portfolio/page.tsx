import { Metadata } from 'next';
import CryptoPortfolio from '@/components/CryptoPortfolio';

export const metadata: Metadata = {
  title: 'Portfolio | GreenVerse',
  description: 'Authoritative holdings and honest settlement availability for GreenVerse',
};

export default function CryptoPortfolioPage() {
  return <CryptoPortfolio />;
}
