import { create } from 'zustand';
import type { AnalysisResult, TransmissionStep, AnalysisReport } from '../api/analysis';
import type { SSEEvent } from '../api/sse';

export interface AgentThought {
  id: string;
  agent: string;
  content: string;
  type: 'thought' | 'tool_call';
  timestamp: string;
}

interface AnalysisState {
  currentAnalysisId: string | null;
  currentAnalysis: AnalysisResult | null;
  thoughts: AgentThought[];
  transmissionSteps: TransmissionStep[];
  report: AnalysisReport | null;
  isStreaming: boolean;
  isSubmitting: boolean;
  error: string | null;

  setCurrentAnalysis: (id: string, analysis?: AnalysisResult) => void;
  addThought: (thought: AgentThought) => void;
  addTransmissionStep: (step: TransmissionStep) => void;
  setReport: (report: AnalysisReport) => void;
  handleSSEEvent: (event: SSEEvent) => void;
  setStreaming: (streaming: boolean) => void;
  setSubmitting: (submitting: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useAnalysisStore = create<AnalysisState>((set, get) => ({
  currentAnalysisId: null,
  currentAnalysis: null,
  thoughts: [],
  transmissionSteps: [],
  report: null,
  isStreaming: false,
  isSubmitting: false,
  error: null,

  setCurrentAnalysis: (id, analysis) =>
    set({ currentAnalysisId: id, currentAnalysis: analysis ?? null }),

  addThought: (thought) =>
    set((s) => ({ thoughts: [...s.thoughts, thought] })),

  addTransmissionStep: (step) =>
    set((s) => ({ transmissionSteps: [...s.transmissionSteps, step] })),

  setReport: (report) => set({ report }),

  handleSSEEvent: (event) => {
    const state = get();
    switch (event.type) {
      case 'agent_thought':
        state.addThought({
          id: `${Date.now()}-${Math.random()}`,
          agent: event.agent ?? 'system',
          content: event.content,
          type: 'thought',
          timestamp: event.timestamp,
        });
        break;
      case 'tool_call':
        state.addThought({
          id: `${Date.now()}-${Math.random()}`,
          agent: event.agent ?? 'system',
          content: event.content,
          type: 'tool_call',
          timestamp: event.timestamp,
        });
        break;
      case 'transmission_step':
        if (event.metadata) {
          state.addTransmissionStep(event.metadata as unknown as TransmissionStep);
        }
        break;
      case 'report_chunk':
        // Accumulate report
        break;
      case 'error':
        state.setError(event.content);
        break;
      case 'done':
        state.setStreaming(false);
        break;
    }
  },

  setStreaming: (isStreaming) => set({ isStreaming }),
  setSubmitting: (isSubmitting) => set({ isSubmitting }),
  setError: (error) => set({ error }),
  reset: () =>
    set({
      currentAnalysisId: null,
      currentAnalysis: null,
      thoughts: [],
      transmissionSteps: [],
      report: null,
      isStreaming: false,
      isSubmitting: false,
      error: null,
    }),
}));
