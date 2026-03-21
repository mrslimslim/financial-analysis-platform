import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import EventInput from '../components/analysis/EventInput';
import AgentTrace from '../components/analysis/AgentTrace';
import TransmissionChain from '../components/analysis/TransmissionChain';
import ReportView from '../components/analysis/ReportView';
import KnowledgeGraph from '../components/graph/KnowledgeGraph';
import { useAnalysisStore } from '../stores/analysisStore';
import { useGraphStore } from '../stores/graphStore';
import { getAnalysis } from '../api/analysis';
import { getFullGraph, getTransmission } from '../api/graph';

export default function Analysis() {
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();
  const analysisId = searchParams.get('id');
  const { currentAnalysisId, setCurrentAnalysis, setReport } = useAnalysisStore();
  const { setGraphData, setTransmissionOverlay, setLoading } = useGraphStore();

  // Load graph data on mount
  useEffect(() => {
    setLoading(true);
    getFullGraph()
      .then(({ nodes, edges }) => {
        setGraphData(nodes, edges);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [setGraphData, setLoading]);

  // Load existing analysis if URL has id
  useEffect(() => {
    if (analysisId && analysisId !== currentAnalysisId) {
      getAnalysis(analysisId)
        .then((result) => {
          setCurrentAnalysis(result.id, result);
          if (result.report) setReport(result.report);
          // Load transmission overlay
          getTransmission(result.id)
            .then((overlay) => setTransmissionOverlay(overlay))
            .catch(() => {});
        })
        .catch(() => {});
    }
  }, [analysisId, currentAnalysisId, setCurrentAnalysis, setReport, setTransmissionOverlay]);

  return (
    <div className="flex h-full flex-col gap-4">
      {/* Title */}
      <div>
        <h1 className="text-xl font-bold text-slate-100">{t('analysis.title')}</h1>
      </div>

      {/* Event input */}
      <EventInput />

      {/* Split view: AgentTrace left, Graph + Transmission right */}
      <div className="flex-1 grid grid-cols-1 gap-4 lg:grid-cols-2 min-h-0">
        {/* Left: Agent trace */}
        <div className="min-h-[400px]">
          <AgentTrace />
        </div>

        {/* Right: Graph + TransmissionChain */}
        <div className="flex flex-col gap-4 min-h-[400px]">
          <div className="flex-1 rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm overflow-hidden">
            <KnowledgeGraph />
          </div>
          <TransmissionChain />
        </div>
      </div>

      {/* Bottom: Report */}
      <ReportView />
    </div>
  );
}
