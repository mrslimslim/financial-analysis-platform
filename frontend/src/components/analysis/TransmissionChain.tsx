import { motion, AnimatePresence } from 'framer-motion';
import { ArrowRight, TrendingUp, TrendingDown } from 'lucide-react';
import { useAnalysisStore } from '../../stores/analysisStore';
import { useTranslation } from 'react-i18next';

export default function TransmissionChain() {
  const { t } = useTranslation();
  const { transmissionSteps } = useAnalysisStore();

  if (transmissionSteps.length === 0) return null;

  return (
    <div className="rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm">
      <div className="flex items-center gap-2 border-b border-gray-700/50 px-4 py-3">
        <ArrowRight size={16} className="text-purple-400" />
        <h3 className="text-sm font-semibold text-slate-200">{t('analysis.transmissionChain')}</h3>
      </div>

      <div className="p-4">
        <div className="flex flex-wrap items-center gap-2">
          <AnimatePresence mode="popLayout">
            {transmissionSteps.map((step, i) => (
              <motion.div
                key={`${step.source_node}-${step.target_node}-${step.step}`}
                initial={{ opacity: 0, scale: 0.8 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: i * 0.1, type: 'spring', damping: 20 }}
                className="flex items-center gap-2"
              >
                {/* Source card (first step only) */}
                {i === 0 && (
                  <StepCard name={step.source_node} impact={null} direction={null} />
                )}

                {/* Arrow */}
                <div className="flex flex-col items-center gap-0.5">
                  <ArrowRight
                    size={14}
                    className={step.direction === 'up' ? 'text-green-400' : 'text-red-400'}
                  />
                  <span className="text-[9px] font-mono text-slate-500">
                    {step.confidence > 0 ? `${(step.confidence * 100).toFixed(0)}%` : ''}
                  </span>
                </div>

                {/* Target card */}
                <StepCard
                  name={step.target_node}
                  impact={step.impact_percent}
                  direction={step.direction}
                  mechanism={step.mechanism}
                />
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

function StepCard({
  name,
  impact,
  direction,
  mechanism,
}: {
  name: string;
  impact: number | null;
  direction: 'up' | 'down' | null;
  mechanism?: string;
}) {
  const isUp = direction === 'up';
  const borderColor = direction
    ? isUp
      ? 'border-green-500/40'
      : 'border-red-500/40'
    : 'border-gray-700/50';

  return (
    <div className={`rounded-lg border ${borderColor} bg-gray-800/50 px-3 py-2 min-w-[100px]`}>
      <div className="text-xs font-medium text-slate-200 truncate">{name}</div>
      {impact != null && direction && (
        <div className="mt-1 flex items-center gap-1">
          {isUp ? (
            <TrendingUp size={12} className="text-green-400" />
          ) : (
            <TrendingDown size={12} className="text-red-400" />
          )}
          <span
            className={`text-xs font-mono font-medium ${isUp ? 'text-green-400' : 'text-red-400'}`}
          >
            {isUp ? '+' : ''}
            {impact.toFixed(1)}%
          </span>
        </div>
      )}
      {mechanism && <div className="mt-1 text-[10px] text-slate-500 truncate">{mechanism}</div>}
    </div>
  );
}
