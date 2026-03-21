import client from './client';

export interface GraphNode {
  id: string;
  name: string;
  name_en: string;
  category: 'macro' | 'currency' | 'bond' | 'commodity' | 'stock' | 'crypto';
  importance: number;
  current_price?: number;
  change_percent?: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  weight: number;
  relationship: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface TransmissionResult {
  analysis_id: string;
  affected_nodes: Array<{
    node_id: string;
    impact_percent: number;
    direction: 'up' | 'down';
    depth: number;
  }>;
  affected_edges: Array<{
    source: string;
    target: string;
    flow_magnitude: number;
  }>;
}

export async function getFullGraph(): Promise<GraphData> {
  const { data } = await client.get('/graph');
  return data;
}

export async function getTransmission(analysisId: string): Promise<TransmissionResult> {
  const { data } = await client.get(`/graph/transmission/${analysisId}`);
  return data;
}
