import { create } from 'zustand';
import type { GraphNode, GraphEdge, TransmissionResult } from '../api/graph';

interface GraphState {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId: string | null;
  categoryFilters: Set<string>;
  transmissionOverlay: TransmissionResult | null;
  isLoading: boolean;

  setGraphData: (nodes: GraphNode[], edges: GraphEdge[]) => void;
  selectNode: (id: string | null) => void;
  toggleCategoryFilter: (category: string) => void;
  setCategoryFilters: (filters: Set<string>) => void;
  setTransmissionOverlay: (overlay: TransmissionResult | null) => void;
  setLoading: (loading: boolean) => void;
}

const ALL_CATEGORIES = new Set(['macro', 'currency', 'bond', 'commodity', 'stock', 'crypto']);

export const useGraphStore = create<GraphState>((set) => ({
  nodes: [],
  edges: [],
  selectedNodeId: null,
  categoryFilters: ALL_CATEGORIES,
  transmissionOverlay: null,
  isLoading: false,

  setGraphData: (nodes, edges) => set({ nodes, edges }),

  selectNode: (id) => set({ selectedNodeId: id }),

  toggleCategoryFilter: (category) =>
    set((s) => {
      const next = new Set(s.categoryFilters);
      if (next.has(category)) {
        next.delete(category);
      } else {
        next.add(category);
      }
      return { categoryFilters: next };
    }),

  setCategoryFilters: (filters) => set({ categoryFilters: filters }),

  setTransmissionOverlay: (overlay) => set({ transmissionOverlay: overlay }),

  setLoading: (isLoading) => set({ isLoading }),
}));
