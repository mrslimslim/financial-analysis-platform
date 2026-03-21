import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence } from 'framer-motion';
import { X, ArrowRight, TrendingUp, TrendingDown } from 'lucide-react';
import { useGraphStore } from '../../stores/graphStore';
import { useUIStore } from '../../stores/uiStore';

const CATEGORY_COLORS: Record<string, string> = {
  macro: '#3b82f6',
  currency: '#22c55e',
  bond: '#a855f7',
  commodity: '#eab308',
  stock: '#ef4444',
  crypto: '#f97316',
  sector: '#ec4899',
  geo_event: '#6b7280',
};

export default function NodeDetail() {
  const { t } = useTranslation();
  const { nodes, edges, selectedNodeId, selectNode } = useGraphStore();
  const language = useUIStore((s) => s.language);

  const selectedNode = nodes.find((n) => n.id === selectedNodeId);
  const connectedEdges = edges.filter(
    (e) => e.source === selectedNodeId || e.target === selectedNodeId,
  );

  return (
    <AnimatePresence>
      {selectedNode && (
        <motion.div
          initial={{ x: 400, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: 400, opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 200 }}
          className="absolute right-0 top-0 h-full w-80 border-l border-gray-700/50 bg-gray-900/95 backdrop-blur-xl overflow-y-auto z-10"
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b border-gray-700/50 p-4">
            <h3 className="text-sm font-semibold text-slate-200">{t('graph.nodeDetail')}</h3>
            <button
              onClick={() => selectNode(null)}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-gray-800 hover:text-slate-200 transition-colors"
            >
              <X size={16} />
            </button>
          </div>

          {/* Node info */}
          <div className="p-4 space-y-4">
            {/* Name */}
            <div>
              <div className="text-lg font-semibold text-slate-100">
                {language === 'zh' ? selectedNode.name : selectedNode.name_en}
              </div>
              <div className="text-xs text-slate-500 mt-0.5">
                {language === 'zh' ? selectedNode.name_en : selectedNode.name}
              </div>
            </div>

            {/* Category badge */}
            <div className="flex items-center gap-2">
              <span
                className="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium"
                style={{
                  backgroundColor: `${CATEGORY_COLORS[selectedNode.category]}20`,
                  color: CATEGORY_COLORS[selectedNode.category],
                  border: `1px solid ${CATEGORY_COLORS[selectedNode.category]}40`,
                }}
              >
                {t(`graph.categories.${selectedNode.category}` as const)}
              </span>
            </div>

            {/* Price */}
            {selectedNode.current_price != null && (
              <div className="rounded-lg bg-gray-800/60 border border-gray-700/40 p-3">
                <div className="text-xs text-slate-500 mb-1">Price</div>
                <div className="flex items-center justify-between">
                  <span className="text-xl font-mono font-semibold text-slate-100">
                    {selectedNode.current_price.toLocaleString(undefined, {
                      minimumFractionDigits: 2,
                      maximumFractionDigits: 2,
                    })}
                  </span>
                  {selectedNode.change_percent != null && (
                    <span
                      className={`flex items-center gap-1 text-sm font-mono font-medium ${
                        selectedNode.change_percent >= 0 ? 'text-green-400' : 'text-red-400'
                      }`}
                    >
                      {selectedNode.change_percent >= 0 ? (
                        <TrendingUp size={14} />
                      ) : (
                        <TrendingDown size={14} />
                      )}
                      {selectedNode.change_percent >= 0 ? '+' : ''}
                      {selectedNode.change_percent.toFixed(2)}%
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* Connected edges */}
            <div>
              <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
                {t('graph.relatedEdges')} ({connectedEdges.length})
              </h4>
              <div className="space-y-1.5">
                {connectedEdges.map((edge, i) => {
                  const isSource = edge.source === selectedNodeId;
                  const otherNodeId = isSource ? edge.target : edge.source;
                  const otherNode = nodes.find((n) => n.id === otherNodeId);
                  if (!otherNode) return null;

                  return (
                    <button
                      key={i}
                      onClick={() => selectNode(otherNodeId)}
                      className="flex w-full items-center gap-2 rounded-lg bg-gray-800/40 border border-gray-700/30 px-3 py-2 text-left hover:bg-gray-800/70 transition-colors"
                    >
                      <ArrowRight
                        size={12}
                        className={`shrink-0 ${edge.weight >= 0 ? 'text-green-400' : 'text-red-400'}`}
                        style={{ transform: isSource ? 'none' : 'rotate(180deg)' }}
                      />
                      <span className="text-xs text-slate-300 truncate">
                        {language === 'zh' ? otherNode.name : otherNode.name_en}
                      </span>
                      <span className="ml-auto text-xs font-mono text-slate-500">
                        {edge.weight > 0 ? '+' : ''}
                        {edge.weight.toFixed(2)}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
