import { useEffect, useRef, useState } from 'react';
import { useMarketStore } from '../../stores/marketStore';
import { priceWS } from '../../api/ws';
import type { Quote } from '../../api/market';

export default function TickerBar() {
  const { livePrices, updatePrice } = useMarketStore();
  const scrollRef = useRef<HTMLDivElement>(null);
  const [isPaused, setIsPaused] = useState(false);
  const animationRef = useRef<number>(0);
  const scrollPos = useRef(0);

  // Connect to WS for live prices
  useEffect(() => {
    priceWS.connect();
    const unsub = priceWS.onMessage((msg) => {
      if (msg.type === 'price_update' && msg.data) {
        updatePrice(msg.data as unknown as Quote);
      }
    });
    return () => {
      unsub();
    };
  }, [updatePrice]);

  // Auto-scroll animation
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;

    function animate() {
      if (!isPaused && el) {
        scrollPos.current += 0.5;
        if (scrollPos.current >= el.scrollWidth / 2) {
          scrollPos.current = 0;
        }
        el.scrollLeft = scrollPos.current;
      }
      animationRef.current = requestAnimationFrame(animate);
    }

    animationRef.current = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(animationRef.current);
  }, [isPaused]);

  const quotes = Array.from(livePrices.values());

  // Duplicate for seamless loop
  const displayQuotes = quotes.length > 0 ? [...quotes, ...quotes] : [];

  return (
    <div
      className="relative overflow-hidden rounded-lg border border-gray-700/50 bg-gray-900/60 backdrop-blur-sm"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
    >
      <div
        ref={scrollRef}
        className="flex items-center gap-6 overflow-hidden whitespace-nowrap px-4 py-2"
      >
        {displayQuotes.length > 0 ? (
          displayQuotes.map((q, i) => (
            <TickerItem key={`${q.symbol}-${i}`} quote={q} />
          ))
        ) : (
          <div className="flex items-center gap-6 py-0.5">
            {['SPX', 'DXY', 'UST10Y', 'GOLD', 'BTC', 'EUR/USD'].map((s) => (
              <span key={s} className="text-xs text-slate-600 font-mono">
                {s} ---
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function TickerItem({ quote }: { quote: Quote }) {
  const isPositive = quote.change_percent >= 0;

  return (
    <div className="flex items-center gap-2 shrink-0">
      <span className="text-xs font-mono font-medium text-slate-400">{quote.symbol}</span>
      <span className="text-xs font-mono text-slate-200">
        {quote.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
      </span>
      <span
        className={`text-xs font-mono font-medium ${isPositive ? 'text-green-400' : 'text-red-400'}`}
      >
        {isPositive ? '+' : ''}
        {quote.change_percent.toFixed(2)}%
      </span>
    </div>
  );
}
