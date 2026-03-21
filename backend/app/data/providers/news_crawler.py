"""新闻爬虫提供者 - 从华尔街见闻、金十数据、财联社实时抓取金融新闻。

本模块实现了稳定可靠的新闻爬虫系统，包含：
- 多源新闻抓取（华尔街见闻、金十数据、财联社）
- 反爬虫机制（随机延迟、UA 轮换、请求频率控制）
- 错误处理和重试机制
- 结果聚合和去重
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import re
import time
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import get_settings
from app.data.cache import cache

logger = logging.getLogger(__name__)

# ─── 反爬虫配置 ─────────────────────────────────────────────────────────

USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
]

# 请求频率控制
_last_request_time: dict[str, float] = {}


def _get_random_ua() -> str:
    """获取随机 User-Agent。"""
    return random.choice(USER_AGENTS)


def _get_headers(referer: str = "") -> dict[str, str]:
    """生成随机化的请求头。"""
    headers = {
        "User-Agent": _get_random_ua(),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }
    if referer:
        headers["Referer"] = referer
    return headers


async def _rate_limited_request(
    source: str,
    url: str,
    method: str = "GET",
    **kwargs: Any,
) -> httpx.Response:
    """带频率限制和重试机制的 HTTP 请求。

    Args:
        source: 数据源标识（用于独立的频率限制）。
        url: 请求 URL。
        method: HTTP 方法。
        **kwargs: 传递给 httpx 的额外参数。
    """
    settings = get_settings()
    min_interval = settings.news_crawl_interval / 10  # 实际间隔更短，完整间隔太保守
    max_retries = settings.news_crawl_max_retries
    timeout = settings.news_crawl_timeout

    # 频率限制
    now = time.time()
    last_time = _last_request_time.get(source, 0)
    if now - last_time < min_interval:
        wait_time = min_interval - (now - last_time) + random.uniform(0.5, 2.0)
        await asyncio.sleep(wait_time)

    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient(
                timeout=timeout,
                follow_redirects=True,
            ) as client:
                if method.upper() == "GET":
                    resp = await client.get(url, **kwargs)
                else:
                    resp = await client.post(url, **kwargs)

                _last_request_time[source] = time.time()
                resp.raise_for_status()
                return resp

        except httpx.TimeoutException as e:
            last_error = e
            logger.warning(
                "Request timeout for %s (attempt %d/%d): %s",
                source, attempt, max_retries, url,
            )
        except httpx.HTTPStatusError as e:
            last_error = e
            logger.warning(
                "HTTP %d for %s (attempt %d/%d): %s",
                e.response.status_code, source, attempt, max_retries, url,
            )
            # 如果是 403/429，增加延迟
            if e.response.status_code in (403, 429):
                await asyncio.sleep(random.uniform(5.0, 15.0))
        except Exception as e:
            last_error = e
            logger.warning(
                "Request error for %s (attempt %d/%d): %s",
                source, attempt, max_retries, e,
            )

        if attempt < max_retries:
            await asyncio.sleep(random.uniform(1.0, 3.0) * attempt)

    raise RuntimeError(
        f"All {max_retries} attempts failed for {source}: {last_error}"
    )


# ─── 华尔街见闻 ─────────────────────────────────────────────────────────


async def _crawl_wallstreetcn(
    query: str = "",
    limit: int = 20,
) -> list[dict[str, Any]]:
    """从华尔街见闻抓取新闻。

    华尔街见闻提供 JSON API，无需 HTML 解析。
    """
    articles: list[dict[str, Any]] = []

    try:
        if query:
            # 搜索接口
            url = "https://api-one.wallstcn.com/apiv1/search/content/article"
            params = {
                "query": query,
                "limit": limit,
                "cursor": 0,
            }
            resp = await _rate_limited_request(
                "wallstreetcn",
                url,
                headers=_get_headers(referer="https://wallstreetcn.com/"),
                params=params,
            )
        else:
            # 快讯/要闻接口
            url = "https://api-one.wallstcn.com/apiv1/content/lives"
            params = {
                "channel": "global-channel",
                "limit": limit,
            }
            resp = await _rate_limited_request(
                "wallstreetcn",
                url,
                headers=_get_headers(referer="https://wallstreetcn.com/"),
                params=params,
            )

        data = resp.json()

        if query:
            # 搜索结果格式
            items = data.get("data", {}).get("items", [])
            for item in items:
                articles.append({
                    "title": item.get("title", "").strip(),
                    "description": _clean_html(item.get("content_short", "")),
                    "source": "华尔街见闻",
                    "url": f"https://wallstreetcn.com/articles/{item.get('id', '')}",
                    "published_at": _format_timestamp(item.get("display_time")),
                    "category": "search",
                })
        else:
            # 快讯格式
            items = data.get("data", {}).get("items", [])
            for item in items:
                content = item.get(
                    "content_text", "") or item.get("content", "")
                title = item.get("title", "") or content[:60]
                articles.append({
                    "title": title.strip(),
                    "description": _clean_html(content),
                    "source": "华尔街见闻",
                    "url": f"https://wallstreetcn.com/live/{item.get('id', '')}",
                    "published_at": _format_timestamp(item.get("display_time")),
                    "category": "flash",
                })

    except Exception:
        logger.exception("Failed to crawl wallstreetcn")

    return articles[:limit]


# ─── 金十数据 ─────────────────────────────────────────────────────────


async def _crawl_jin10(
    query: str = "",
    limit: int = 20,
) -> list[dict[str, Any]]:
    """从金十数据抓取新闻快讯。

    金十数据的快讯通过其 Flash API 获取。
    """
    articles: list[dict[str, Any]] = []

    try:
        # 金十快讯 API
        url = "https://flash-api.jin10.com/get_flash_list"
        params = {
            "channel": "-8200",
            "max_time": "",
            "vip": 1,
        }

        resp = await _rate_limited_request(
            "jin10",
            url,
            headers={
                **_get_headers(referer="https://www.jin10.com/"),
                "x-app-id": "bVBF4FyRTn5NJF5n",
                "x-version": "1.0.0",
            },
            params=params,
        )
        data = resp.json()
        items = data.get("data", [])

        for item in items:
            if len(articles) >= limit:
                break

            content = item.get("data", {})
            # 金十的 content 可能是 HTML 或纯文本
            text = content.get("content", "") or content.get("pic", "")
            if not text:
                continue

            title = _clean_html(text)
            if not title:
                continue

            # 如果有搜索关键词，简单过滤
            if query and query.lower() not in title.lower():
                continue

            articles.append({
                "title": title[:200],
                "description": title,
                "source": "金十数据",
                "url": f"https://www.jin10.com/flash_detail/{item.get('id', '')}",
                "published_at": item.get("time", ""),
                "category": "flash",
                "important": item.get("important", 0) == 1,
            })

    except Exception:
        logger.exception("Failed to crawl jin10")

    return articles[:limit]


# ─── 财联社 ─────────────────────────────────────────────────────────


async def _crawl_cls(
    query: str = "",
    limit: int = 20,
) -> list[dict[str, Any]]:
    """从财联社抓取新闻。

    财联社提供电报（快讯）和深度文章两种类型。
    """
    articles: list[dict[str, Any]] = []

    try:
        # 财联社电报 API
        url = "https://www.cls.cn/nodeapi/updateTelegraph"
        params = {
            "app": "CailianpressWeb",
            "os": "web",
            "sv": "8.4.6",
            "rn": limit,
        }

        resp = await _rate_limited_request(
            "cls",
            url,
            headers=_get_headers(referer="https://www.cls.cn/telegraph"),
            params=params,
        )
        data = resp.json()
        items = data.get("data", {}).get("roll_data", [])

        for item in items:
            if len(articles) >= limit:
                break

            title = item.get("title", "") or ""
            content = item.get("content", "") or item.get("brief", "") or ""
            text = title or _clean_html(content)

            if not text:
                continue

            # 关键词过滤
            if query and query.lower() not in text.lower():
                continue

            ctime = item.get("ctime")
            published_at = (
                datetime.fromtimestamp(int(ctime)).isoformat()
                if ctime
                else ""
            )

            article_id = item.get("id", "")
            articles.append({
                "title": text[:200],
                "description": _clean_html(content) if content else text,
                "source": "财联社",
                "url": f"https://www.cls.cn/detail/{article_id}" if article_id else "",
                "published_at": published_at,
                "category": "telegraph",
                "level": item.get("level", ""),
            })

    except Exception:
        logger.exception("Failed to crawl cls")

    return articles[:limit]


# ─── 公共接口 ─────────────────────────────────────────────────────────


async def search_news(
    query: str,
    days_back: int = 7,
    page_size: int = 20,
    sources: list[str] | None = None,
) -> dict[str, Any]:
    """从多个来源搜索金融新闻。

    Args:
        query: 搜索关键词（如 '央行降息', 'A股大跌'）。
        days_back: 搜索时间范围（天）。
        page_size: 每个来源返回的最大条数。
        sources: 指定数据源列表，默认全部。可选值：
            'wallstreetcn', 'jin10', 'cls'。

    Returns:
        聚合的新闻结果。
    """
    cache_key = f"news_search:{query}:{days_back}:{page_size}"
    cached = await cache.get("news", cache_key)
    if cached is not None:
        return cached

    if sources is None:
        sources = ["wallstreetcn", "jin10", "cls"]

    # 并行抓取所有来源
    tasks = []
    source_names = []

    per_source_limit = max(page_size // len(sources), 5)

    if "wallstreetcn" in sources:
        tasks.append(_crawl_wallstreetcn(query=query, limit=per_source_limit))
        source_names.append("wallstreetcn")
    if "jin10" in sources:
        tasks.append(_crawl_jin10(query=query, limit=per_source_limit))
        source_names.append("jin10")
    if "cls" in sources:
        tasks.append(_crawl_cls(query=query, limit=per_source_limit))
        source_names.append("cls")

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 聚合结果
    all_articles: list[dict[str, Any]] = []
    errors: list[str] = []

    for i, result in enumerate(results):
        if isinstance(result, Exception):
            errors.append(f"{source_names[i]}: {result}")
            logger.warning("News crawl failed for %s: %s",
                           source_names[i], result)
        else:
            all_articles.extend(result)

    # 去重（基于标题相似度）
    all_articles = _deduplicate_articles(all_articles)

    # 按时间排序（最新在前）
    all_articles.sort(
        key=lambda x: x.get("published_at", ""),
        reverse=True,
    )

    # 限制总数
    all_articles = all_articles[:page_size]

    result = {
        "query": query,
        "total_results": len(all_articles),
        "articles": all_articles,
        "sources_queried": source_names,
        "errors": errors if errors else None,
    }

    await cache.set("news", cache_key, result, data_type="news")
    return result


async def get_headlines(
    category: str = "finance",
    page_size: int = 20,
) -> dict[str, Any]:
    """获取最新金融快讯/头条。

    Args:
        category: 类别（'finance', 'macro', 'stock'），目前统一获取金融类。
        page_size: 返回条数。
    """
    cache_key = f"headlines:{category}"
    cached = await cache.get("news", cache_key)
    if cached is not None:
        return cached

    per_source = max(page_size // 3, 5)

    # 并行获取三个来源的快讯
    tasks = [
        _crawl_wallstreetcn(limit=per_source),
        _crawl_jin10(limit=per_source),
        _crawl_cls(limit=per_source),
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_articles: list[dict[str, Any]] = []
    for result in results:
        if not isinstance(result, Exception):
            all_articles.extend(result)

    # 去重和排序
    all_articles = _deduplicate_articles(all_articles)
    all_articles.sort(
        key=lambda x: x.get("published_at", ""),
        reverse=True,
    )
    all_articles = all_articles[:page_size]

    result = {
        "category": category,
        "total_results": len(all_articles),
        "articles": all_articles,
    }

    await cache.set("news", cache_key, result, data_type="news")
    return result


# ─── 工具函数 ───────────────────────────────────────────────────────


def _clean_html(text: str) -> str:
    """清理 HTML 标签，返回纯文本。"""
    if not text:
        return ""
    # 移除 HTML 标签
    text = re.sub(r"<[^>]+>", "", text)
    # 移除多余空白
    text = re.sub(r"\s+", " ", text).strip()
    # HTML 实体解码
    text = text.replace("&nbsp;", " ")
    text = text.replace("&amp;", "&")
    text = text.replace("&lt;", "<")
    text = text.replace("&gt;", ">")
    text = text.replace("&quot;", '"')
    return text


def _format_timestamp(ts: Any) -> str:
    """将时间戳转换为 ISO 格式字符串。"""
    if not ts:
        return ""
    try:
        if isinstance(ts, (int, float)):
            return datetime.fromtimestamp(ts).isoformat()
        return str(ts)
    except (ValueError, OSError):
        return str(ts)


def _deduplicate_articles(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """基于标题的简单去重。"""
    seen_hashes: set[str] = set()
    unique: list[dict[str, Any]] = []

    for article in articles:
        title = article.get("title", "")
        if not title:
            continue
        # 使用标题前 30 个字符的 hash 做粗去重
        title_key = hashlib.md5(title[:30].encode()).hexdigest()
        if title_key not in seen_hashes:
            seen_hashes.add(title_key)
            unique.append(article)

    return unique
