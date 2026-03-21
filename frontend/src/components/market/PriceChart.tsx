import { useEffect, useState } from 'react';
import ReactECharts from 'echarts-for-react';
import { useMarketStore } from '../../stores/marketStore';
import { getHistory, type PricePoint } from '../../api/market';

type Timeframe = '1D' | '1W' | '1M' | '3M' | '1Y';

const TIMEFRAMES: Timeframe[] = ['1D', '1W', '1M', '3M', '1Y'];

interface Props {
  symbol: string;
  className?: string;
}

export default function PriceChart({ symbol, className }: Props) {
  const [timeframe, setTimeframe] = useState<Timeframe>('1M');
  const [chartType, setChartType] = useState<'candlestick' | 'line'>('candlestick');
  const { priceHistory, setPriceHistory } = useMarketStore();
  const [loading, setLoading] = useState(false);

  const data = priceHistory.get(symbol) ?? [];

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    getHistory(symbol, timeframe)
      .then((d) => {
        if (!cancelled) {
          setPriceHistory(symbol, d);
          setLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [symbol, timeframe, setPriceHistory]);

  const option = {
    backgroundColor: 'transparent',
    animation: true,
    grid: {
      left: '8%',
      right: '4%',
      top: '8%',
      bottom: '15%',
    },
    xAxis: {
      type: 'category',
      data: data.map((d) => d.timestamp),
      axisLine: { lineStyle: { color: '#334155' } },
      axisLabel: { color: '#64748b', fontSize: 10 },
      splitLine: { show: false },
    },
    yAxis: {
      type: 'value',
      scale: true,
      axisLine: { show: false },
      axisLabel: { color: '#64748b', fontSize: 10 },
      splitLine: { lineStyle: { color: '#1e293b' } },
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#1e293b',
      borderColor: '#334155',
      textStyle: { color: '#e2e8f0', fontSize: 11 },
    },
    series: [
      chartType === 'candlestick'
        ? {
            type: 'candlestick',
            data: data.map((d) => [d.open, d.close, d.low, d.high]),
            itemStyle: {
              color: '#22c55e',
              color0: '#ef4444',
              borderColor: '#22c55e',
              borderColor0: '#ef4444',
            },
          }
        : {
            type: 'line',
            data: data.map((d) => d.close),
            smooth: true,
            lineStyle: { color: '#3b82f6', width: 2 },
            areaStyle: {
              color: {
                type: 'linear',
                x: 0,
                y: 0,
                x2: 0,
                y2: 1,
                colorStops: [
                  { offset: 0, color: 'rgba(59, 130, 246, 0.15)' },
                  { offset: 1, color: 'rgba(59, 130, 246, 0)' },
                ],
              },
            },
            symbol: 'none',
          },
    ],
    dataZoom: [
      {
        type: 'inside',
        start: 0,
        end: 100,
      },
    ],
  };

  return (
    <div className={`rounded-xl border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm ${className ?? ''}`}>
      {/* Controls */}
      <div className="flex items-center justify-between border-b border-gray-700/50 px-4 py-2">
        <div className="flex items-center gap-1">
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf}
              onClick={() => setTimeframe(tf)}
              className={`rounded-md px-2.5 py-1 text-xs font-medium transition-all ${
                timeframe === tf
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-gray-800'
              }`}
            >
              {tf}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setChartType('candlestick')}
            className={`rounded-md px-2 py-1 text-xs font-medium transition-all ${
              chartType === 'candlestick'
                ? 'bg-gray-700 text-slate-200'
                : 'text-slate-500 hover:text-slate-300'
            }`}
          >
            K
          </button>
          <button
            onClick={() => setChartType('line')}
            className={`rounded-md px-2 py-1 text-xs font-medium transition-all ${
              chartType === 'line'
                ? 'bg-gray-700 text-slate-200'
                : 'text-slate-500 hover:text-slate-300'
            }`}
          >
            L
          </button>
        </div>
      </div>

      {/* Chart */}
      <div className="p-2">
        {loading ? (
          <div className="flex h-64 items-center justify-center text-sm text-slate-600">
            Loading...
          </div>
        ) : (
          <ReactECharts option={option} style={{ height: 280 }} opts={{ renderer: 'svg' }} />
        )}
      </div>
    </div>
  );
}
