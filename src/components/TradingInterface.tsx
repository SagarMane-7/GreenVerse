"use client";

import { useState, useEffect, useCallback } from "react";
import { Notice, Metric } from "./PlatformUI";

// ---------- Types ----------
interface MarketData {
  symbol: string;
  name: string;
  price: number;
  change24h: number;
  volume24h: number;
  high24h: number;
  low24h: number;
  marketCap: number;
  category: "crypto" | "carbon" | "token";
  contractAddress?: string;
  chainId?: string;
  icon?: string;
}

interface OrderBookEntry {
  price: number;
  quantity: number;
  total: number;
}

interface TradeRow {
  id: string;
  user_address: string;
  symbol: string;
  side: "buy" | "sell" | string;
  price: number;
  quantity: number;
  created_at: string;
}

interface OrderRow {
  id: string;
  user_address: string;
  symbol: string;
  side: "buy" | "sell" | string;
  price: number;
  quantity: number;
  filled: number | null;
  status: "open" | "partial" | "filled" | "cancelled" | string;
  created_at: string;
}

interface Candle {
  symbol: string;
  bucket: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

// ---------- Simple SVG Candlestick Chart ----------
function CandlestickChart({ data }: { data: Candle[] }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex min-h-[240px] flex-col items-center justify-center rounded-xl border border-zinc-800 bg-[linear-gradient(rgba(63,63,70,.15)_1px,transparent_1px),linear-gradient(90deg,rgba(63,63,70,.15)_1px,transparent_1px)] bg-[size:40px_40px]"><span className="rounded-full border border-zinc-700 bg-zinc-900 px-4 py-2 text-sm text-zinc-400">Market history unavailable</span><p className="mt-3 text-xs text-zinc-500">Candles require an authoritative trade feed.</p></div>
    );
  }

  const width = 800;
  const height = 300;
  const padding = 20;

  const highs = data.map((d) => Number(d.high));
  const lows = data.map((d) => Number(d.low));
  const maxHigh = Math.max(...highs);
  const minLow = Math.min(...lows);

  const priceToY = (price: number) => {
    if (maxHigh === minLow) return height / 2;
    const ratio = (price - minLow) / (maxHigh - minLow);
    return height - padding - ratio * (height - 2 * padding);
  };

  const candleWidth = Math.max(4, (width - 2 * padding) / data.length - 4);

  return (
    <div className="w-full overflow-x-auto">
      <svg
        width={width}
        height={height}
        className="bg-zinc-950 rounded-lg border border-zinc-800"
      >
        {/* Price range label */}
        <text
          x={padding}
          y={padding}
          fill="#9ca3af"
          fontSize={10}
        >{`High: ₹${maxHigh.toFixed(2)}  Low: ₹${minLow.toFixed(2)}`}</text>

        {data.map((candle, index) => {
          const xCenter =
            padding + index * ((width - 2 * padding) / data.length) +
            ((width - 2 * padding) / data.length) / 2;

          const open = Number(candle.open);
          const close = Number(candle.close);
          const high = Number(candle.high);
          const low = Number(candle.low);

          const isBull = close >= open;
          const top = isBull ? open : close;
          const bottom = isBull ? close : open;

          const yHigh = priceToY(high);
          const yLow = priceToY(low);
          const yTop = priceToY(top);
          const yBottom = priceToY(bottom);

          const color = isBull ? "#22c55e" : "#ef4444";

          return (
            <g key={candle.bucket + index}>
              {/* Wick */}
              <line
                x1={xCenter}
                y1={yHigh}
                x2={xCenter}
                y2={yLow}
                stroke={color}
                strokeWidth={1}
              />
              {/* Body */}
              <rect
                x={xCenter - candleWidth / 2}
                y={Math.min(yTop, yBottom)}
                width={candleWidth}
                height={Math.max(2, Math.abs(yBottom - yTop))}
                fill={color}
              />
            </g>
          );
        })}
      </svg>
    </div>
  );
}

// ---------- Main Trading Interface ----------
export default function TradingInterface() {
 const [selectedAsset,setSelectedAsset]=useState("Carbon credits");
 const marketData: MarketData[]=[];
 const orderBook: {bids:OrderBookEntry[];asks:OrderBookEntry[];spread:number}|null=null as {bids:OrderBookEntry[];asks:OrderBookEntry[];spread:number}|null;
 const recentTrades:TradeRow[]=[]; const candles:Candle[]=[];
 const [orderType,setOrderType]=useState<"market"|"limit">("limit");
 const [side,setSide]=useState<"buy"|"sell">("buy"); const [price,setPrice]=useState(""); const [quantity,setQuantity]=useState("");
 const orderLoading=false; const executeTrade=()=>{};
 const selectedMarketData = marketData.find(
    (asset) => asset.symbol === selectedAsset
  );

  const totalValue =
    (orderType === "limit" ? Number(price || 0) : selectedMarketData?.price || 0) *
    Number(quantity || 0);

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-3xl font-bold mb-2">
            Trading Terminal
          </h1>
          <p className="text-zinc-400">
            Explore the trading workspace. No orders are submitted or filled while settlement is unavailable.
          </p>
        </div>

        <Notice>Trading unavailable until verified issuance and settlement are configured.</Notice><div className="my-6 grid gap-4 sm:grid-cols-3"><Metric label="Market price" value="Unavailable" /><Metric label="24h volume" value="Unavailable" /><Metric label="Spread" value="Unavailable" /></div>{/* Market Chart */}
        <div className="bg-zinc-900/50 border border-zinc-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4">
            Market Chart · {selectedAsset}
          </h2>
          <CandlestickChart data={candles} />
        </div>

        {/* Market Overview */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 mb-6">
          {marketData.slice(0, 12).map((asset) => (
            <div
              key={asset.symbol}
              onClick={() => setSelectedAsset(asset.symbol)}
              className={`p-4 rounded-lg border cursor-pointer transition-colors ${selectedAsset === asset.symbol
                ? "border-blue-500 bg-blue-500/10"
                : "border-zinc-800 bg-zinc-900/50 hover:border-zinc-700"
                }`}
            >
              <div className="flex justify-between items-start mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-lg">{asset.icon}</span>
                  <div>
                    <h3 className="font-semibold">{asset.symbol}</h3>
                    <p className="text-xs text-zinc-500">{asset.name}</p>
                  </div>
                </div>
                <div className="flex flex-col items-end">
                  <div
                    className={`px-2 py-1 rounded text-xs mb-1 ${asset.category === "crypto"
                      ? "bg-blue-500/20 text-blue-400"
                      : asset.category === "carbon"
                        ? "bg-green-500/20 text-green-400"
                        : "bg-purple-500/20 text-purple-400"
                      }`}
                  >
                    {asset.category}
                  </div>
                  <span
                    className={`text-sm px-2 py-1 rounded ${asset.change24h >= 0
                      ? "bg-green-500/20 text-green-400"
                      : "bg-red-500/20 text-red-400"
                      }`}
                  >
                    {asset.change24h >= 0 ? "+" : ""}
                    {asset.change24h.toFixed(2)}%
                  </span>
                </div>
              </div>
              <div className="text-xl font-bold mb-1">
                ₹
                {asset.price < 1
                  ? asset.price.toFixed(4)
                  : asset.price.toFixed(2)}
              </div>
              <div className="text-xs text-zinc-400">
                Vol: {(asset.volume24h / 1_000_000).toFixed(2)}M
              </div>
              <div className="text-xs text-zinc-500">
                MCap: {(asset.marketCap / 1_000_000).toFixed(1)}M
              </div>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Trading Panel */}
          <div className="lg:col-span-1">
            <div className="bg-zinc-900/50 border border-zinc-800 rounded-lg p-6">
              <h2 className="text-xl font-semibold mb-4">
                Trade {selectedAsset}
              </h2>

              {/* Order Type */}
              <div className="mb-4">
                <div className="flex border border-zinc-700 rounded-lg p-1">
                  <button
                    onClick={() => setOrderType("limit")}
                    className={`flex-1 py-2 px-4 rounded text-sm font-medium transition-colors ${orderType === "limit"
                      ? "bg-blue-600 text-white"
                      : "text-zinc-400 hover:text-zinc-200"
                      }`}
                  >
                    Limit Order
                  </button>
                  <button
                    onClick={() => setOrderType("market")}
                    className={`flex-1 py-2 px-4 rounded text-sm font-medium transition-colors ${orderType === "market"
                      ? "bg-blue-600 text-white"
                      : "text-zinc-400 hover:text-zinc-200"
                      }`}
                  >
                    Market Order
                  </button>
                </div>
              </div>

              {/* Buy/Sell Toggle */}
              <div className="mb-4">
                <div className="flex border border-zinc-700 rounded-lg p-1">
                  <button
                    onClick={() => setSide("buy")}
                    className={`flex-1 py-2 px-4 rounded text-sm font-medium transition-colors ${side === "buy"
                      ? "bg-green-600 text-white"
                      : "text-zinc-400 hover:text-zinc-200"
                      }`}
                  >
                    Buy
                  </button>
                  <button
                    onClick={() => setSide("sell")}
                    className={`flex-1 py-2 px-4 rounded text-sm font-medium transition-colors ${side === "sell"
                      ? "bg-red-600 text-white"
                      : "text-zinc-400 hover:text-zinc-200"
                      }`}
                  >
                    Sell
                  </button>
                </div>
              </div>

              {/* Price Input */}
              {orderType === "limit" && (
                <div className="mb-4">
                  <label className="block text-sm text-zinc-400 mb-1">
                    Price (INR)
                  </label>
                  <div className="relative">
                    <input
                      type="number"
                      value={price}
                      onChange={(e) => setPrice(e.target.value)}
                      placeholder="0.00"
                      className="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-2 text-white placeholder-zinc-500 focus:border-blue-500 focus:outline-none"
                    />
                    {selectedMarketData && (
                      <button
                        onClick={() =>
                          setPrice(selectedMarketData.price.toString())
                        }
                        className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-blue-400 hover:text-blue-300"
                      >
                        Mkt
                      </button>
                    )}
                  </div>
                </div>
              )}

              {/* Quantity Input */}
              <div className="mb-4">
                <label className="block text-sm text-zinc-400 mb-1">
                  Quantity
                </label>
                <input
                  type="number"
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  placeholder="0.00"
                  className="w-full bg-zinc-800 border border-zinc-700 rounded-lg px-3 py-2 text-white placeholder-zinc-500 focus:border-blue-500 focus:outline-none"
                />
              </div>

              {/* Total */}
              {totalValue > 0 && (
                <div className="mb-4 p-3 bg-zinc-800 rounded-lg">
                  <div className="flex justify-between">
                    <span className="text-zinc-400">Total:</span>
                    <span className="font-semibold">
                      ₹{totalValue.toFixed(2)} (draft only)
                    </span>
                  </div>
                </div>
              )}

              {/* Submit Button */}
              <button
                onClick={executeTrade}
                disabled={
                  true || orderLoading ||
                  !quantity ||
                  (orderType === "limit" && !price)
                }
                className={`w-full py-3 rounded-lg font-semibold transition-colors ${side === "buy"
                  ? "bg-green-600 hover:bg-green-700 text-white"
                  : "bg-red-600 hover:bg-red-700 text-white"
                  } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                {orderLoading
                  ? "Processing..."
                  : `${side === "buy" ? "Buy" : "Sell"} ${selectedAsset}`}
              </button>
            </div>
          </div>

          {/* Order Book & Recent Trades */}
          <div className="lg:col-span-2 space-y-6">
            {/* Order Book */}
            <div className="bg-zinc-900/50 border border-zinc-800 rounded-lg p-6">
              <h3 className="text-lg font-semibold mb-4">Order Book</h3>{!orderBook && <div className="grid min-h-32 grid-cols-2 gap-6 text-sm"><div><p className="mb-4 text-red-400">Asks (Sell)</p><p className="text-zinc-500">Unavailable</p></div><div><p className="mb-4 text-green-400">Bids (Buy)</p><p className="text-zinc-500">Unavailable</p></div></div>}
              {orderBook && (
                <div className="grid grid-cols-2 gap-4">
                  {/* Asks */}
                  <div>
                    <h4 className="text-sm text-red-400 mb-2">Asks (Sell)</h4>
                    <div className="space-y-1">
                      {orderBook.asks
                        .slice(0, 8)
                        .reverse()
                        .map((ask, idx) => (
                          <div
                            key={idx}
                            className="flex justify-between text-sm"
                          >
                            <span className="text-red-400">
                              ₹{ask.price.toFixed(2)}
                            </span>
                            <span className="text-zinc-400">
                              {ask.quantity.toFixed(2)}
                            </span>
                          </div>
                        ))}
                    </div>
                  </div>
                  {/* Bids */}
                  <div>
                    <h4 className="text-sm text-green-400 mb-2">
                      Bids (Buy)
                    </h4>
                    <div className="space-y-1">
                      {orderBook.bids.slice(0, 8).map((bid, idx) => (
                        <div
                          key={idx}
                          className="flex justify-between text-sm"
                        >
                          <span className="text-green-400">
                            ₹{bid.price.toFixed(2)}
                          </span>
                          <span className="text-zinc-400">
                            {bid.quantity.toFixed(2)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
              {orderBook && (
                <div className="mt-4 pt-4 border-t border-zinc-800">
                  <div className="flex justify-between text-sm">
                    <span className="text-zinc-400">Spread:</span>
                    <span className="text-zinc-200">
                      â‚¹{orderBook.spread.toFixed(2)}
                    </span>
                  </div>
                </div>
              )}
            </div>

            {/* Recent Trades */}
            <div className="bg-zinc-900/50 border border-zinc-800 rounded-lg p-6">
              <h3 className="text-lg font-semibold mb-4">
                Recent Trades ({selectedAsset})
              </h3>
              <div className="space-y-2">
                {recentTrades.length === 0 && (
                  <p className="text-zinc-400 text-sm">
                    Trade history unavailable. No simulated fills or activity are displayed.
                  </p>
                )}
                {recentTrades.map((trade) => (
                  <div
                    key={trade.id}
                    className="flex justify-between items-center text-sm py-2 border-b border-zinc-800 last:border-b-0"
                  >
                    <div className="flex items-center space-x-3">
                      <span
                        className={`px-2 py-1 rounded text-xs ${trade.side === "buy"
                          ? "bg-green-500/20 text-green-400"
                          : "bg-red-500/20 text-red-400"
                          }`}
                      >
                        {trade.side.toUpperCase()}
                      </span>
                      <span className="text-zinc-200">
                        â‚¹{Number(trade.price).toFixed(2)}
                      </span>
                      <span className="text-zinc-400">
                        {Number(trade.quantity).toFixed(2)}
                      </span>
                    </div>
                    <div className="text-xs text-zinc-500">
                      {new Date(trade.created_at).toLocaleTimeString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
