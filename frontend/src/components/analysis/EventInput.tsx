import { useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { Send, Loader2 } from 'lucide-react';
import { motion } from 'framer-motion';
import { useAnalysisStore } from '../../stores/analysisStore';
import { useUIStore } from '../../stores/uiStore';
import { submitAnalysis } from '../../api/analysis';
import { createSSEConnection } from '../../api/sse';

const EXAMPLE_CHIPS = [
  { zh: '美联储降息50bp', en: 'Fed cuts rates by 50bp' },
  { zh: '油价供应中断', en: 'Oil supply disruption' },
  { zh: '美国CPI超预期', en: 'US CPI beats expectations' },
  { zh: '中国GDP增速降至4%', en: 'China GDP growth falls to 4%' },
  { zh: '美元指数突破110', en: 'USD Index breaks above 110' },
];

export default function EventInput() {
  const { t } = useTranslation();
  const [input, setInput] = useState('');
  const language = useUIStore((s) => s.language);
  const {
    isSubmitting,
    isStreaming,
    setSubmitting,
    setStreaming,
    setCurrentAnalysis,
    handleSSEEvent,
    setError,
    reset,
  } = useAnalysisStore();

  const handleSubmit = useCallback(
    async (text?: string) => {
      const eventText = text ?? input.trim();
      if (!eventText || isSubmitting || isStreaming) return;

      reset();
      setSubmitting(true);

      try {
        const { analysis_id } = await submitAnalysis({
          event_description: eventText,
          language: 'bilingual',
        });

        setCurrentAnalysis(analysis_id);
        setStreaming(true);
        setSubmitting(false);

        createSSEConnection(
          analysis_id,
          (event) => handleSSEEvent(event),
          () => {
            setStreaming(false);
            setError('Connection lost');
          },
        );
      } catch (err) {
        setSubmitting(false);
        setError(err instanceof Error ? err.message : 'Failed to submit analysis');
      }
    },
    [input, isSubmitting, isStreaming, reset, setSubmitting, setStreaming, setCurrentAnalysis, handleSSEEvent, setError],
  );

  const handleChipClick = (chip: (typeof EXAMPLE_CHIPS)[0]) => {
    const text = language === 'zh' ? chip.zh : chip.en;
    setInput(text);
    handleSubmit(text);
  };

  const busy = isSubmitting || isStreaming;

  return (
    <div className="space-y-3">
      {/* Input bar */}
      <div className="flex gap-2">
        <div className="relative flex-1">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSubmit();
              }
            }}
            placeholder={t('analysis.inputPlaceholder')}
            disabled={busy}
            className="w-full rounded-xl bg-gray-800/60 border border-gray-700/50 px-4 py-3 pr-12 text-sm text-slate-200 placeholder-slate-500 backdrop-blur-sm focus:border-blue-500/50 focus:outline-none focus:ring-1 focus:ring-blue-500/30 transition-all disabled:opacity-50"
          />
        </div>
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => handleSubmit()}
          disabled={busy || !input.trim()}
          className="flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-medium text-white hover:bg-blue-500 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
        >
          {busy ? (
            <>
              <Loader2 size={16} className="animate-spin" />
              <span>{t('analysis.analyzing')}</span>
            </>
          ) : (
            <>
              <Send size={16} />
              <span>{t('analysis.submit')}</span>
            </>
          )}
        </motion.button>
      </div>

      {/* Example chips */}
      <div className="flex flex-wrap gap-2">
        {EXAMPLE_CHIPS.map((chip, i) => (
          <button
            key={i}
            onClick={() => handleChipClick(chip)}
            disabled={busy}
            className="rounded-full border border-gray-700/50 bg-gray-800/40 px-3 py-1.5 text-xs text-slate-400 hover:border-blue-500/40 hover:bg-blue-500/10 hover:text-blue-400 transition-all disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {language === 'zh' ? chip.zh : chip.en}
          </button>
        ))}
      </div>
    </div>
  );
}
