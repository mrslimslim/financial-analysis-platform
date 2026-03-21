"""Multi-source data aggregator with fallback logic.

使用 Tushare 作为主要金融数据源，新闻爬虫作为新闻来源。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.data.providers import tushare_provider, fred, news_crawler

logger = logging.getLogger(__name__)


class DataAggregator:
    """Orchestrates data fetching across multiple providers with fallback and parallelism."""

    async def get_stock_overview(self, ticker: str) -> dict[str, Any]:
        """综合股票概览：报价 + 近期 K 线 + 相关新闻。"""
        quote_task = asyncio.create_task(tushare_provider.get_quote(ticker))
        ohlcv_task = asyncio.create_task(
            tushare_provider.get_ohlcv(ticker, period="3mo")
        )
        news_task = asyncio.create_task(
            news_crawler.search_news(ticker, days_back=7, page_size=5)
        )

        quote, ohlcv, news = await asyncio.gather(
            quote_task, ohlcv_task, news_task, return_exceptions=True
        )

        return {
            "ticker": ticker.upper(),
            "quote": quote if not isinstance(quote, Exception) else {"error": str(quote)},
            "ohlcv": ohlcv if not isinstance(ohlcv, Exception) else [],
            "news": news if not isinstance(news, Exception) else {"articles": []},
        }

    async def get_macro_snapshot(self) -> dict[str, Any]:
        """获取关键宏观指标快照。

        同时从 Tushare（中国宏观数据）和 FRED（美国宏观数据，如果配置了的话）获取。
        """
        # 中国宏观指标
        cn_indicators = ["cn_gdp", "cn_cpi", "cn_ppi", "cn_money", "shibor"]
        tasks = {
            name: asyncio.create_task(
                tushare_provider.get_macro_indicator(name, limit=6)
            )
            for name in cn_indicators
        }

        results: dict[str, Any] = {}
        for name, task in tasks.items():
            try:
                results[name] = await task
            except Exception as exc:
                logger.warning(
                    "Failed to fetch macro indicator %s: %s", name, exc)
                results[name] = {"indicator": name, "error": str(exc)}

        # 尝试从 FRED 获取美国数据（如果配置了 API Key）
        from app.config import get_settings
        settings = get_settings()
        if settings.fred_api_key:
            us_indicators = [
                "fed_funds_rate", "cpi_yoy", "unemployment",
                "10y_treasury", "2y_treasury", "vix",
            ]
            us_tasks = {
                name: asyncio.create_task(
                    fred.get_macro_indicator(name, limit=6))
                for name in us_indicators
            }
            for name, task in us_tasks.items():
                try:
                    results[f"us_{name}"] = await task
                except Exception as exc:
                    logger.warning(
                        "Failed to fetch US macro indicator %s: %s", name, exc)
                    results[f"us_{name}"] = {
                        "indicator": name, "error": str(exc)}

            try:
                results["us_yield_curve"] = await fred.get_yield_curve()
            except Exception as exc:
                results["us_yield_curve"] = {"error": str(exc)}

        return results

    async def get_market_overview(self) -> dict[str, Any]:
        """市场总览：行业板块表现 + 宏观快照 + 主要指数。"""
        sector_task = asyncio.create_task(
            tushare_provider.get_sector_performance())
        macro_task = asyncio.create_task(self.get_macro_snapshot())

        # 主要指数行情
        major_indices = ["000001.SH", "399001.SZ", "399006.SZ", "000300.SH"]
        index_tasks = {
            idx: asyncio.create_task(tushare_provider.get_quote(idx))
            for idx in major_indices
        }

        sectors, macro = await asyncio.gather(
            sector_task, macro_task, return_exceptions=True
        )

        indices: dict[str, Any] = {}
        for idx, task in index_tasks.items():
            try:
                indices[idx] = await task
            except Exception as exc:
                indices[idx] = {"error": str(exc)}

        return {
            "sectors": sectors if not isinstance(sectors, Exception) else {"error": str(sectors)},
            "macro": macro if not isinstance(macro, Exception) else {"error": str(macro)},
            "indices": indices,
        }

    async def get_forex_overview(
        self, pairs: list[tuple[str, str]] | None = None
    ) -> dict[str, Any]:
        """获取主要外汇对的汇率。"""
        if pairs is None:
            pairs = [("USD", "CNY"), ("EUR", "CNY"),
                     ("JPY", "CNY"), ("GBP", "CNY")]

        tasks = {
            f"{f}/{t}": asyncio.create_task(tushare_provider.get_forex_rate(f, t))
            for f, t in pairs
        }
        results: dict[str, Any] = {}
        for pair, task in tasks.items():
            try:
                results[pair] = await task
            except Exception as exc:
                results[pair] = {"error": str(exc)}
        return results

    async def get_full_analysis_data(
        self,
        tickers: list[str],
        include_macro: bool = True,
        include_news: bool = True,
    ) -> dict[str, Any]:
        """获取完整分析所需的所有数据。

        这是 agent 系统调用的主要入口。
        """
        # 并行获取股票数据
        stock_tasks = {
            t: asyncio.create_task(self.get_stock_overview(t)) for t in tickers
        }
        macro_task = (
            asyncio.create_task(self.get_macro_snapshot()
                                ) if include_macro else None
        )

        stocks: dict[str, Any] = {}
        for ticker, task in stock_tasks.items():
            try:
                stocks[ticker] = await task
            except Exception as exc:
                logger.error("Failed overview for %s: %s", ticker, exc)
                stocks[ticker] = {"ticker": ticker, "error": str(exc)}

        result: dict[str, Any] = {"stocks": stocks}

        if macro_task:
            try:
                result["macro"] = await macro_task
            except Exception as exc:
                result["macro"] = {"error": str(exc)}

        return result

    async def search_financial_news(
        self,
        query: str,
        page_size: int = 20,
        sources: list[str] | None = None,
    ) -> dict[str, Any]:
        """搜索金融新闻（新增方法）。"""
        return await news_crawler.search_news(
            query=query,
            page_size=page_size,
            sources=sources,
        )

    async def get_financial_headlines(
        self,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """获取金融快讯（新增方法）。"""
        return await news_crawler.get_headlines(page_size=page_size)


# Module-level singleton
aggregator = DataAggregator()
