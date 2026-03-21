import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import { useMarketStore } from '../../stores/marketStore';
import { getHeatmap, type HeatmapTile } from '../../api/market';

const CATEGORY_ORDER = ['macro', 'currency', 'bond', 'commodity', 'stock', 'crypto'];

function getTileColor(changePercent: number): string {
  const abs = Math.min(Math.abs(changePercent), 5);
  const intensity = abs / 5;
  if (changePercent >= 0) {
    const r = Math.round(34 * (1 - intensity));
    const g = Math.round(197 * intensity + 50 * (1 - intensity));
    const b = Math.round(94 * intensity + 30 * (1 - intensity));
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    const r = Math.round(239 * intensity + 50 * (1 - intensity));
    const g = Math.round(68 * intensity + 30 * (1 - intensity));
    const b = Math.round(68 * intensity + 30 * (1 - intensity));
    return `rgb(${r}, ${g}, ${b})`;
  }
}

interface Props {
  className?: string;
}

export default function HeatMap({ className }: Props) {
  const { t } = useTranslation();
  const { heatmapData, setHeatmapData } = useMarketStore();
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    getHeatmap()
      .then((data) => {
        setHeatmapData(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [setHeatmapData]);

  // Group by category
  const grouped = CATEGORY_ORDER.map((cat) => ({
    category: cat,
    tiles: heatmapData.filter((t) => t.category === cat),
  })).filter((g) => g.tiles.length > 0);

  return (
    <div className={`rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm ${className ?? ''}`}>
      <div className="border-b border-gray-700/50 px-4 py-3">
        <h3 className="text-sm font-semibold text-slate-200">{t('dashboard.marketHeatmap')}</h3>
      </div>

      <div className="p-4">
        {loading ? (
          <div className="flex h-40 items-center justify-center text-sm text-slate-600">
            {t('common.loading')}
          </div>
        ) : grouped.length === 0 ? (
          <div className="flex h-40 items-center justify-center text-sm text-slate-600">
            {t('dashboard.noData')}
          </div>
        ) : (
          <div className="space-y-3">
            {grouped.map(({ category, tiles }) => (
              <div key={category}>
                <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                  {t(`graph.categories.${category}` as const)}
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {tiles.map((tile, i) => (
                    <HeatTile key={tile.symbol} tile={tile} index={i} />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function HeatTile({ tile, index }: { tile: HeatmapTile; index: number }) {
  const bg = getTileColor(tile.change_percent);
  const isPositive = tile.change_percent >= 0;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ delay: index * 0.02 }}
      className="flex flex-col items-center justify-center rounded-lg px-3 py-2 min-w-[72px] cursor-default"
      style={{ backgroundColor: `${bg}20`, border: `1px solid ${bg}40` }}
    >
      <span className="text-[10px] font-mono font-medium text-slate-300">{tile.symbol}</span>
      <span
        className={`text-xs font-mono font-semibold ${isPositive ? 'text-green-400' : 'text-red-400'}`}
      >
        {isPositive ? '+' : ''}
        {tile.change_percent.toFixed(2)}%
      </span>
    </motion.div>
  );
}
