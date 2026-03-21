"""News API provider for financial news search."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import get_settings
from app.data.cache import cache

logger = logging.getLogger(__name__)

NEWS_API_BASE = "https://newsapi.org/v2"


async def search_news(
    query: str,
    days_back: int = 7,
    page_size: int = 20,
    sort_by: str = "relevancy",
) -> dict[str, Any]:
    """Search for news articles relevant to a financial query.

    Args:
        query: Search keywords (e.g. 'AAPL earnings', 'Federal Reserve').
        days_back: How many days of history to search.
        page_size: Maximum articles to return.
        sort_by: 'relevancy', 'popularity', or 'publishedAt'.
    """
    settings = get_settings()
    if not settings.news_api_key:
        logger.warning("News API key not configured")
        return {"query": query, "articles": [], "error": "API key not configured"}

    cache_key = f"news:{query}:{days_back}:{sort_by}"
    cached = await cache.get("news", cache_key)
    if cached is not None:
        return cached

    from_date = (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    params = {
        "q": query,
        "from": from_date,
        "sortBy": sort_by,
        "pageSize": page_size,
        "language": "en",
        "apiKey": settings.news_api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{NEWS_API_BASE}/everything", params=params)
            resp.raise_for_status()
            data = resp.json()

        articles = [
            {
                "title": a.get("title", ""),
                "description": a.get("description", ""),
                "source": a.get("source", {}).get("name", ""),
                "url": a.get("url", ""),
                "published_at": a.get("publishedAt", ""),
                "image_url": a.get("urlToImage"),
            }
            for a in data.get("articles", [])
        ]
        result = {
            "query": query,
            "total_results": data.get("totalResults", 0),
            "articles": articles,
        }
        await cache.set("news", cache_key, result, data_type="news")
        return result
    except Exception:
        logger.exception("Failed to search news for '%s'", query)
        return {"query": query, "articles": [], "error": "News fetch failed"}


async def get_headlines(
    category: str = "business",
    country: str = "us",
    page_size: int = 10,
) -> dict[str, Any]:
    """Fetch top headlines for a given category.

    Args:
        category: 'business', 'technology', 'science', 'health', 'general'.
        country: ISO 3166-1 country code.
        page_size: Max headlines to return.
    """
    settings = get_settings()
    if not settings.news_api_key:
        return {"articles": [], "error": "API key not configured"}

    cache_key = f"headlines:{category}:{country}"
    cached = await cache.get("news", cache_key)
    if cached is not None:
        return cached

    params = {
        "category": category,
        "country": country,
        "pageSize": page_size,
        "apiKey": settings.news_api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{NEWS_API_BASE}/top-headlines", params=params)
            resp.raise_for_status()
            data = resp.json()

        articles = [
            {
                "title": a.get("title", ""),
                "description": a.get("description", ""),
                "source": a.get("source", {}).get("name", ""),
                "url": a.get("url", ""),
                "published_at": a.get("publishedAt", ""),
            }
            for a in data.get("articles", [])
        ]
        result = {"category": category, "articles": articles}
        await cache.set("news", cache_key, result, data_type="news")
        return result
    except Exception:
        logger.exception("Failed to fetch headlines for category '%s'", category)
        return {"category": category, "articles": [], "error": "Headlines fetch failed"}
