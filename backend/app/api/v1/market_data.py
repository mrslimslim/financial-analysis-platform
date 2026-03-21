"""Market data API endpoints – quotes, OHLCV history, and heatmap.

使用 Tushare 作为主要数据源。
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.data.providers.tushare_provider import get_quote, get_ohlcv, get_sector_performance
from app.graph.engine import GraphEngine

logger = logging.getLogger(__name__)
router = APIRouter()

# 允许的时间范围映射
_PERIOD_MAP = {
    "1w": "1mo",   # 最近一周数据，使用 1 个月范围
    "1m": "1mo",
    "3m": "3mo",
    "6m": "6mo",
    "1y": "1y",
}


@router.get("/market/quote/{symbol}")
async def market_quote(symbol: str) -> dict[str, Any]:
    """获取指定股票/指数的实时行情。

    支持 A 股（如 000001.SZ, 600000.SH）和简单代码（自动识别交易所）。
    """
    result = await get_quote(symbol.upper())
    if result.get("error"):
        raise HTTPException(status_code=502, detail=result["error"])
    return result


@router.get("/market/history/{symbol}")
async def market_history(
    symbol: str,
    period: str = Query("1m", description="Period: 1w, 1m, 3m, 6m, 1y"),
) -> dict[str, Any]:
    """获取 OHLCV 历史 K 线数据。"""
    if period not in _PERIOD_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid period '{period}'. Valid: {list(_PERIOD_MAP.keys())}",
        )

    records = await get_ohlcv(symbol.upper(), period=_PERIOD_MAP[period])
    return {
        "symbol": symbol.upper(),
        "period": period,
        "count": len(records),
        "data": records,
    }


@router.get("/market/heatmap")
async def market_heatmap() -> dict[str, Any]:
    """返回行业板块热力图数据。"""
    sectors = await get_sector_performance()

    # 也尝试从图引擎获取更丰富的数据
    categories: dict[str, list[dict[str, Any]]] = {}
    try:
        from app.api.v1.graph import _get_graph_engine
        engine = _get_graph_engine()
        for node in engine.get_all_nodes():
            cat = node.category.value
            categories.setdefault(cat, []).append({
                "id": node.id,
                "name": node.name,
                "symbol": node.symbol,
                "current_price": node.current_price,
                "change_pct": node.change_pct,
            })
    except Exception:
        logger.debug("Graph engine not available for heatmap enrichment")

    return {
        "sectors": sectors,
        "categories": categories,
    }


@router.get("/market/news")
async def market_news(
    query: str = Query("", description="搜索关键词，为空则返回最新快讯"),
    page_size: int = Query(20, ge=1, le=50, description="返回条数"),
) -> dict[str, Any]:
    """获取金融新闻（来自华尔街见闻、金十数据、财联社）。"""
    from app.data.providers.news_crawler import search_news, get_headlines

    if query:
        return await search_news(query=query, page_size=page_size)
    else:
        return await get_headlines(page_size=page_size)
