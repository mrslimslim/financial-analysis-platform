import client from './client';

export interface Quote {
  symbol: string;
  name: string;
  price: number;
  change: number;
  change_percent: number;
  volume?: number;
  timestamp: string;
}

export interface PricePoint {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface HeatmapTile {
  symbol: string;
  name: string;
  category: string;
  change_percent: number;
  market_cap?: number;
}

export async function getQuote(symbol: string): Promise<Quote> {
  const { data } = await client.get(`/market/quote/${symbol}`);
  return data;
}

export async function getHistory(
  symbol: string,
  timeframe: '1D' | '1W' | '1M' | '3M' | '1Y' = '1M',
): Promise<PricePoint[]> {
  const { data } = await client.get(`/market/history/${symbol}`, { params: { timeframe } });
  return data;
}

export async function getHeatmap(): Promise<HeatmapTile[]> {
  const { data } = await client.get('/market/heatmap');
  return data;
}
