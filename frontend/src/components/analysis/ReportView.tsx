import { useState } from 'react';
import { motion } from 'framer-motion';
import { FileText, Shield, AlertTriangle, AlertCircle, Info } from 'lucide-react';
import { useAnalysisStore } from '../../stores/analysisStore';
import { useUIStore } from '../../stores/uiStore';
import { useTranslation } from 'react-i18next';

const RISK_STYLES: Record<string, { icon: typeof Shield; color: string; bg: string }> = {
  low: { icon: Info, color: 'text-green-400', bg: 'bg-green-500/10' },
  medium: { icon: Shield, color: 'text-yellow-400', bg: 'bg-yellow-500/10' },
  high: { icon: AlertTriangle, color: 'text-orange-400', bg: 'bg-orange-500/10' },
  critical: { icon: AlertCircle, color: 'text-red-400', bg: 'bg-red-500/10' },
};

export default function ReportView() {
  const { t } = useTranslation();
  const { report } = useAnalysisStore();
  const globalLang = useUIStore((s) => s.language);
  const [reportLang, setReportLang] = useState<'zh' | 'en'>(globalLang);

  if (!report) return null;

  const riskStyle = RISK_STYLES[report.risk_level] ?? RISK_STYLES.medium;
  const RiskIcon = riskStyle.icon;
  const isZh = reportLang === 'zh';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm"
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b border-gray-700/50 px-4 py-3">
        <div className="flex items-center gap-2">
          <FileText size={16} className="text-amber-400" />
          <h3 className="text-sm font-semibold text-slate-200">{t('analysis.report')}</h3>
        </div>

        <div className="flex items-center gap-2">
          {/* Risk badge */}
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${riskStyle.color} ${riskStyle.bg}`}
          >
            <RiskIcon size={12} />
            {t('common.riskLevel')}: {report.risk_level.toUpperCase()}
          </span>

          {/* Language toggle */}
          <div className="flex rounded-lg border border-gray-700/50 bg-gray-800/50 p-0.5">
            <button
              onClick={() => setReportLang('zh')}
              className={`rounded-md px-2.5 py-1 text-xs font-medium transition-all ${
                reportLang === 'zh'
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              中
            </button>
            <button
              onClick={() => setReportLang('en')}
              className={`rounded-md px-2.5 py-1 text-xs font-medium transition-all ${
                reportLang === 'en'
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              EN
            </button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="p-6 space-y-6">
        {/* Title */}
        <h2 className="text-xl font-bold text-slate-100">
          {isZh ? report.title : report.title_en}
        </h2>

        {/* Summary */}
        <div className="rounded-lg bg-blue-500/5 border border-blue-500/20 p-4">
          <p className="text-sm text-slate-300 leading-relaxed">
            {isZh ? report.summary : report.summary_en}
          </p>
        </div>

        {/* Sections */}
        {report.sections.map((section, i) => (
          <div key={i} className="space-y-2">
            <h3 className="text-base font-semibold text-slate-200 flex items-center gap-2">
              <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-gray-800 text-[10px] font-mono text-slate-500 border border-gray-700/50">
                {i + 1}
              </span>
              {isZh ? section.heading : section.heading_en}
            </h3>
            <p className="text-sm text-slate-400 leading-relaxed pl-7 whitespace-pre-wrap">
              {isZh ? section.content : section.content_en}
            </p>
          </div>
        ))}
      </div>
    </motion.div>
  );
}
