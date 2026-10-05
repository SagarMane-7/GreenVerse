import { createThirdwebClient } from "thirdweb";
import { ethereum } from "thirdweb/chains";

// Refer to https://portal.thirdweb.com/typescript/v5/client for obtaining a client ID
const clientId =
  process.env.NEXT_PUBLIC_THIRDWEB_CLIENT_ID ||
  process.env.NEXT_PUBLIC_TEMPLATE_CLIENT_ID ||
  process.env.NEXT_PUBLIC_CLIENT_ID ||
  "";

// A missing provider configuration is represented as unavailable. No
// placeholder client ID is sent to a third-party service.
export const client = clientId ? createThirdwebClient({ clientId }) : null;

export function getThirdwebClient() {
  return client;
}

// Trading Configuration
export const TRADING_CONFIG = {
  SUPPORTED_CHAINS: [ethereum],
  DEFAULT_CHAIN: ethereum,
  CARBON_TOKEN_ADDRESS: process.env.NEXT_PUBLIC_CARBON_CONTRACT_ADDRESS || "",
  USDC_ADDRESS: process.env.NEXT_PUBLIC_USDC_ADDRESS || "",
  TRADING_FEE: null,
  SLIPPAGE_TOLERANCE: null
};

// Market Data API endpoints
export const API_ENDPOINTS = {
  PRICE_FEED: "/api/trading/prices",
  ORDER_BOOK: "/api/trading/orderbook",
  TRADE_HISTORY: "/api/trading/history",
  USER_ORDERS: "/api/trading/orders",
  MARKET_STATS: "/api/trading/stats"
};
