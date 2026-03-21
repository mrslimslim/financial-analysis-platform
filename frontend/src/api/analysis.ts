import client from './client';

export interface AnalysisRequest {
  event_description: string;
  language?: 'zh' | 'en' | 'bilingual';
}

export interface AnalysisResult {
  id: string;
  event_description: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  transmission_chain: TransmissionStep[];
  report: AnalysisReport | null;
  created_at: string;
  completed_at: string | null;
}

export interface TransmissionStep {
  step: number;
  source_node: string;
  target_node: string;
  impact_percent: number;
  direction: 'up' | 'down';
  mechanism: string;
  confidence: number;
}

export interface AnalysisReport {
  title: string;
  title_en: string;
  summary: string;
  summary_en: string;
  sections: ReportSection[];
  risk_level: 'low' | 'medium' | 'high' | 'critical';
}

export interface ReportSection {
  heading: string;
  heading_en: string;
  content: string;
  content_en: string;
}

export async function submitAnalysis(req: AnalysisRequest): Promise<{ analysis_id: string }> {
  const { data } = await client.post('/analysis', req);
  return data;
}

export async function getAnalysis(id: string): Promise<AnalysisResult> {
  const { data } = await client.get(`/analysis/${id}`);
  return data;
}

export async function getAnalysisHistory(
  page = 1,
  pageSize = 20,
): Promise<{ items: AnalysisResult[]; total: number }> {
  const { data } = await client.get('/analysis', { params: { page, page_size: pageSize } });
  return data;
}
