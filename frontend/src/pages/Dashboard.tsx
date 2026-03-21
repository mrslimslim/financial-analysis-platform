import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Clock, ArrowRight, CheckCircle, Loader2, XCircle } from 'lucide-react';
import TickerBar from '../components/market/TickerBar';
import HeatMap from '../components/market/HeatMap';
import { getAnalysisHistory, type AnalysisResult } from '../api/analysis';
import { format } from 'date-fns';

const STATUS_ICON = {
  completed: <CheckCircle size={14} className="text-green-400" />,
  processing: <Loader2 size={14} className="text-blue-400 animate-spin" />,
  pending: <Clock size={14} className="text-yellow-400" />,
  failed: <XCircle size={14} className="text-red-400" />,
};

export default function Dashboard() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [recentAnalyses, setRecentAnalyses] = useState<AnalysisResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalysisHistory(1, 5)
      .then(({ items }) => setRecentAnalyses(items))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      {/* Title */}
      <div>
        <h1 className="text-xl font-bold text-slate-100">{t('dashboard.title')}</h1>
      </div>

      {/* Ticker bar */}
      <TickerBar />

      {/* Main grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Heatmap */}
        <HeatMap />

        {/* Recent analyses */}
        <div className="rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm">
          <div className="flex items-center justify-between border-b border-gray-700/50 px-4 py-3">
            <h3 className="text-sm font-semibold text-slate-200">
              {t('dashboard.recentAnalyses')}
            </h3>
            <button
              onClick={() => navigate('/history')}
              className="flex items-center gap-1 text-xs text-slate-400 hover:text-blue-400 transition-colors"
            >
              View all <ArrowRight size={12} />
            </button>
          </div>

          <div className="p-2">
            {loading ? (
              <div className="flex h-40 items-center justify-center text-sm text-slate-600">
                {t('common.loading')}
              </div>
            ) : recentAnalyses.length === 0 ? (
              <div className="flex h-40 items-center justify-center text-sm text-slate-600">
                {t('dashboard.noData')}
              </div>
            ) : (
              <div className="space-y-1">
                {recentAnalyses.map((a, i) => (
                  <motion.button
                    key={a.id}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    onClick={() => navigate(`/analysis?id=${a.id}`)}
                    className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left hover:bg-gray-800/50 transition-colors"
                  >
                    {STATUS_ICON[a.status]}
                    <div className="min-w-0 flex-1">
                      <div className="text-sm text-slate-200 truncate">
                        {a.event_description}
                      </div>
                      <div className="text-[10px] text-slate-500 font-mono">
                        {format(new Date(a.created_at), 'yyyy-MM-dd HH:mm')}
                      </div>
                    </div>
                    <ArrowRight size={14} className="shrink-0 text-slate-600" />
                  </motion.button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
