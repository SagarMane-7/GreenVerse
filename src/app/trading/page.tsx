import { Metadata } from 'next';
import TradingInterface from '@/components/TradingInterface';

export const metadata: Metadata = {
  title: 'Settlement status | GreenVerse',
  description: 'Review authoritative listing and settlement availability within GreenVerse',
};

export default function TradingPage() {
  return <TradingInterface />;
}
