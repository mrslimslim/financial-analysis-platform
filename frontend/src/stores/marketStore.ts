import { create } from 'zustand';
import type { Quote, HeatmapTile, PricePoint } from '../api/market';

interface MarketState {
  livePrices: Map<string, Quote>;
  heatmapData: HeatmapTile[];
  priceHistory: Map<string, PricePoint[]>;
  selectedSymbol: string | null;

  updatePrice: (quote: Quote) => void;
  setHeatmapData: (data: HeatmapTile[]) => void;
  setPriceHistory: (symbol: string, data: PricePoint[]) => void;
  setSelectedSymbol: (symbol: string | null) => void;
}

export const useMarketStore = create<MarketState>((set) => ({
  livePrices: new Map(),
  heatmapData: [],
  priceHistory: new Map(),
  selectedSymbol: null,

  updatePrice: (quote) =>
    set((s) => {
      const next = new Map(s.livePrices);
      next.set(quote.symbol, quote);
      return { livePrices: next };
    }),

  setHeatmapData: (data) => set({ heatmapData: data }),

  setPriceHistory: (symbol, data) =>
    set((s) => {
      const next = new Map(s.priceHistory);
      next.set(symbol, data);
      return { priceHistory: next };
    }),

  setSelectedSymbol: (symbol) => set({ selectedSymbol: symbol }),
}));
