import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useGraphStore } from '../stores/graphStore';
import { getFullGraph } from '../api/graph';
import KnowledgeGraph from '../components/graph/KnowledgeGraph';
import NodeDetail from '../components/graph/NodeDetail';

const ALL_CATEGORIES = ['macro', 'currency', 'bond', 'commodity', 'stock', 'crypto', 'sector', 'geo_event'];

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

export default function GraphExplorer() {
  const { t } = useTranslation();
  const { setGraphData, setLoading, categoryFilters, toggleCategoryFilter } = useGraphStore();

  useEffect(() => {
    setLoading(true);
    getFullGraph()
      .then(({ nodes, edges }) => {
        setGraphData(nodes, edges);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [setGraphData, setLoading]);

  return (
    <div className="flex h-full gap-0 -m-4 lg:-m-6">
      {/* Filter sidebar */}
      <div className="w-56 shrink-0 border-r border-gray-700/50 bg-gray-950/60 backdrop-blur-sm p-4">
        <h2 className="text-sm font-semibold text-slate-200 mb-4">{t('graph.filters')}</h2>
        <div className="space-y-1.5">
          {ALL_CATEGORIES.map((cat) => {
            const isActive = categoryFilters.has(cat);
            const color = CATEGORY_COLORS[cat];
            return (
              <button
                key={cat}
                onClick={() => toggleCategoryFilter(cat)}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-gray-800/80 text-slate-200'
                    : 'text-slate-500 hover:bg-gray-800/40 hover:text-slate-400'
                }`}
              >
                <span
                  className="h-2.5 w-2.5 rounded-full shrink-0"
                  style={{
                    backgroundColor: isActive ? color : '#475569',
                    boxShadow: isActive ? `0 0 6px ${color}60` : 'none',
                  }}
                />
                {t(`graph.categories.${cat}` as const)}
              </button>
            );
          })}
        </div>
      </div>

      {/* Graph area */}
      <div className="relative flex-1">
        <KnowledgeGraph className="absolute inset-0" />
        <NodeDetail />
      </div>
    </div>
  );
}
