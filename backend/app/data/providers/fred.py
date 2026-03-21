"""FRED (Federal Reserve Economic Data) provider for macro indicators."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings
from app.data.cache import cache

logger = logging.getLogger(__name__)

FRED_BASE_URL = "https://api.stlouisfed.org/fred"

# Key macro series IDs
MACRO_SERIES = {
    "fed_funds_rate": "FEDFUNDS",
    "cpi_yoy": "CPIAUCSL",
    "unemployment": "UNRATE",
    "gdp_growth": "A191RL1Q225SBEA",
    "pce_inflation": "PCEPI",
    "10y_treasury": "DGS10",
    "2y_treasury": "DGS2",
    "3m_treasury": "DGS3MO",
    "vix": "VIXCLS",
    "sp500": "SP500",
    "industrial_production": "INDPRO",
    "consumer_sentiment": "UMCSENT",
    "housing_starts": "HOUST",
    "retail_sales": "RSXFS",
}

# Yield curve maturities for building the curve
YIELD_CURVE_SERIES = {
    "1M": "DGS1MO",
    "3M": "DGS3MO",
    "6M": "DGS6MO",
    "1Y": "DGS1",
    "2Y": "DGS2",
    "3Y": "DGS3",
    "5Y": "DGS5",
    "7Y": "DGS7",
    "10Y": "DGS10",
    "20Y": "DGS20",
    "30Y": "DGS30",
}


async def _fetch_series(
    series_id: str,
    limit: int = 60,
    sort_order: str = "desc",
) -> list[dict[str, Any]]:
    """Fetch observations for a FRED series."""
    settings = get_settings()
    if not settings.fred_api_key:
        logger.warning("FRED API key not configured")
        return []

    params = {
        "series_id": series_id,
        "api_key": settings.fred_api_key,
        "file_type": "json",
        "limit": limit,
        "sort_order": sort_order,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{FRED_BASE_URL}/series/observations", params=params)
        resp.raise_for_status()
        data = resp.json()
        observations = data.get("observations", [])
        return [
            {"date": obs["date"], "value": float(obs["value"])}
            for obs in observations
            if obs.get("value") and obs["value"] != "."
        ]


async def get_macro_indicator(indicator: str, limit: int = 60) -> dict[str, Any]:
    """Fetch a macro indicator by friendly name.

    Args:
        indicator: Key from MACRO_SERIES (e.g. 'fed_funds_rate', '10y_treasury').
        limit: Number of observations to return.
    """
    series_id = MACRO_SERIES.get(indicator)
    if not series_id:
        return {"indicator": indicator, "error": f"Unknown indicator: {indicator}"}

    cache_key = f"macro:{indicator}:{limit}"
    cached = await cache.get("fred", cache_key)
    if cached is not None:
        return cached

    try:
        observations = await _fetch_series(series_id, limit=limit)
        result = {
            "indicator": indicator,
            "series_id": series_id,
            "observations": observations,
            "latest": observations[0] if observations else None,
        }
        await cache.set("fred", cache_key, result, data_type="macro")
        return result
    except Exception:
        logger.exception("Failed to fetch FRED series %s", series_id)
        return {"indicator": indicator, "series_id": series_id, "error": "Fetch failed"}


async def get_yield_curve() -> dict[str, Any]:
    """Fetch the current US Treasury yield curve."""
    cache_key = "yield_curve"
    cached = await cache.get("fred", cache_key)
    if cached is not None:
        return cached

    curve: dict[str, float | None] = {}
    for maturity, series_id in YIELD_CURVE_SERIES.items():
        try:
            obs = await _fetch_series(series_id, limit=1)
            curve[maturity] = obs[0]["value"] if obs else None
        except Exception:
            logger.warning("Failed to fetch yield for %s", maturity)
            curve[maturity] = None

    # Compute spread
    spread_10y_2y = None
    if curve.get("10Y") is not None and curve.get("2Y") is not None:
        spread_10y_2y = round(curve["10Y"] - curve["2Y"], 4)

    result = {
        "curve": curve,
        "spread_10y_2y": spread_10y_2y,
        "inverted": spread_10y_2y is not None and spread_10y_2y < 0,
    }
    await cache.set("fred", cache_key, result, data_type="macro")
    return result
