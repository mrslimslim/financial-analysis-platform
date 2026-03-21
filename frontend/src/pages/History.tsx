import { useEffect, useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Search, CheckCircle, Loader2, XCircle, Clock, ArrowRight, ChevronLeft, ChevronRight } from 'lucide-react';
import { getAnalysisHistory, type AnalysisResult } from '../api/analysis';
import { format } from 'date-fns';

const STATUS_CONFIG: Record<string, { icon: typeof CheckCircle; color: string; bg: string }> = {
  completed: { icon: CheckCircle, color: 'text-green-400', bg: 'bg-green-500/10' },
  processing: { icon: Loader2, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  pending: { icon: Clock, color: 'text-yellow-400', bg: 'bg-yellow-500/10' },
  failed: { icon: XCircle, color: 'text-red-400', bg: 'bg-red-500/10' },
};

const PAGE_SIZE = 20;

export default function History() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [items, setItems] = useState<AnalysisResult[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');

  const fetchData = useCallback((p: number) => {
    setLoading(true);
    getAnalysisHistory(p, PAGE_SIZE)
      .then(({ items: data, total: t }) => {
        setItems(data);
        setTotal(t);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  useEffect(() => {
    fetchData(page);
  }, [page, fetchData]);

  const totalPages = Math.ceil(total / PAGE_SIZE);

  const filtered = search
    ? items.filter((a) =>
        a.event_description.toLowerCase().includes(search.toLowerCase()),
      )
    : items;

  return (
    <div className="space-y-4">
      {/* Title */}
      <div>
        <h1 className="text-xl font-bold text-slate-100">{t('history.title')}</h1>
      </div>

      {/* Search */}
      <div className="relative">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={t('history.search')}
          className="w-full rounded-xl bg-gray-800/60 border border-gray-700/50 pl-10 pr-4 py-2.5 text-sm text-slate-200 placeholder-slate-500 focus:border-blue-500/50 focus:outline-none focus:ring-1 focus:ring-blue-500/30 transition-all"
        />
      </div>

      {/* Table */}
      <div className="rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm overflow-hidden">
        {loading ? (
          <div className="flex h-60 items-center justify-center text-sm text-slate-600">
            {t('common.loading')}
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex h-60 items-center justify-center text-sm text-slate-600">
            {t('history.noResults')}
          </div>
        ) : (
          <>
            {/* Header */}
            <div className="grid grid-cols-[1fr_120px_160px_40px] gap-4 border-b border-gray-700/50 px-4 py-2.5">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Event
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Status
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Date
              </span>
              <span />
            </div>

            {/* Rows */}
            {filtered.map((a, i) => {
              const statusConf = STATUS_CONFIG[a.status] ?? STATUS_CONFIG.pending;
              const StatusIcon = statusConf.icon;
              return (
                <motion.button
                  key={a.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.02 }}
                  onClick={() => navigate(`/analysis?id=${a.id}`)}
                  className="grid w-full grid-cols-[1fr_120px_160px_40px] gap-4 border-b border-gray-700/30 px-4 py-3 text-left hover:bg-gray-800/40 transition-colors last:border-b-0"
                >
                  <span className="text-sm text-slate-200 truncate">
                    {a.event_description}
                  </span>
                  <span
                    className={`inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${statusConf.color} ${statusConf.bg}`}
                  >
                    <StatusIcon size={12} className={a.status === 'processing' ? 'animate-spin' : ''} />
                    {t(`history.status.${a.status}` as const)}
                  </span>
                  <span className="text-xs font-mono text-slate-500">
                    {format(new Date(a.created_at), 'yyyy-MM-dd HH:mm:ss')}
                  </span>
                  <ArrowRight size={14} className="text-slate-600 self-center justify-self-end" />
                </motion.button>
              );
            })}
          </>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="rounded-lg p-2 text-slate-400 hover:bg-gray-800 hover:text-slate-200 transition-colors disabled:opacity-30"
          >
            <ChevronLeft size={16} />
          </button>
          <span className="text-xs font-mono text-slate-500">
            {page} / {totalPages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="rounded-lg p-2 text-slate-400 hover:bg-gray-800 hover:text-slate-200 transition-colors disabled:opacity-30"
          >
            <ChevronRight size={16} />
          </button>
        </div>
      )}
    </div>
  );
}
