"""Yahoo Finance data provider using yfinance."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import httpx
import yfinance as yf

from app.data.cache import cache

logger = logging.getLogger(__name__)

# Sector ETF tickers for broad market overview
SECTOR_ETFS = {
    "Technology": "XLK",
    "Healthcare": "XLV",
    "Financials": "XLF",
    "Consumer Discretionary": "XLY",
    "Consumer Staples": "XLP",
    "Energy": "XLE",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Materials": "XLB",
    "Industrials": "XLI",
    "Communication Services": "XLC",
}


async def get_quote(ticker: str) -> dict[str, Any]:
    """Fetch current quote data for a single ticker.

    Returns price, volume, market cap, P/E, and other fundamentals.
    """
    cache_key = f"quote:{ticker.upper()}"
    cached = await cache.get("yahoo", cache_key)
    if cached is not None:
        return cached

    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        result = {
            "ticker": ticker.upper(),
            "name": info.get("shortName", ""),
            "price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "previous_close": info.get("previousClose"),
            "open": info.get("open") or info.get("regularMarketOpen"),
            "day_high": info.get("dayHigh") or info.get("regularMarketDayHigh"),
            "day_low": info.get("dayLow") or info.get("regularMarketDayLow"),
            "volume": info.get("volume") or info.get("regularMarketVolume"),
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "eps": info.get("trailingEps"),
            "dividend_yield": info.get("dividendYield"),
            "52w_high": info.get("fiftyTwoWeekHigh"),
            "52w_low": info.get("fiftyTwoWeekLow"),
            "avg_volume": info.get("averageVolume"),
            "beta": info.get("beta"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "fetched_at": datetime.utcnow().isoformat(),
        }
        await cache.set("yahoo", cache_key, result, data_type="quotes")
        return result
    except Exception:
        logger.exception("Failed to fetch quote for %s", ticker)
        return {"ticker": ticker.upper(), "error": "Quote fetch failed"}


async def get_ohlcv(
    ticker: str,
    period: str = "6mo",
    interval: str = "1d",
) -> list[dict[str, Any]]:
    """Fetch OHLCV historical data.

    Args:
        ticker: Stock symbol.
        period: yfinance period string (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max).
        interval: yfinance interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo).
    """
    cache_key = f"ohlcv:{ticker.upper()}:{period}:{interval}"
    cached = await cache.get("yahoo", cache_key)
    if cached is not None:
        return cached

    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=interval)
        if df.empty:
            return []

        records: list[dict[str, Any]] = []
        for idx, row in df.iterrows():
            records.append(
                {
                    "date": idx.isoformat(),
                    "open": round(row["Open"], 4),
                    "high": round(row["High"], 4),
                    "low": round(row["Low"], 4),
                    "close": round(row["Close"], 4),
                    "volume": int(row["Volume"]),
                }
            )
        await cache.set("yahoo", cache_key, records, data_type="ohlcv")
        return records
    except Exception:
        logger.exception("Failed to fetch OHLCV for %s", ticker)
        return []


async def get_sector_performance() -> dict[str, Any]:
    """Fetch performance of sector ETFs for market breadth analysis."""
    cache_key = "sector_performance"
    cached = await cache.get("yahoo", cache_key)
    if cached is not None:
        return cached

    results: dict[str, Any] = {}
    for sector, etf in SECTOR_ETFS.items():
        try:
            stock = yf.Ticker(etf)
            info = stock.info
            results[sector] = {
                "etf": etf,
                "price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "change_pct": info.get("regularMarketChangePercent"),
                "ytd_return": info.get("ytdReturn"),
            }
        except Exception:
            logger.warning("Failed to fetch sector ETF %s (%s)", etf, sector)
            results[sector] = {"etf": etf, "error": "Fetch failed"}

    await cache.set("yahoo", cache_key, results, data_type="ohlcv")
    return results
