"""Alpha Vantage provider for forex and commodities data."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings
from app.data.cache import cache

logger = logging.getLogger(__name__)

AV_BASE_URL = "https://www.alphavantage.co/query"


async def _av_request(params: dict[str, str]) -> dict[str, Any]:
    """Execute an authenticated Alpha Vantage API request."""
    settings = get_settings()
    if not settings.alpha_vantage_api_key:
        logger.warning("Alpha Vantage API key not configured")
        return {"error": "API key not configured"}

    params["apikey"] = settings.alpha_vantage_api_key
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(AV_BASE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()
        if "Error Message" in data:
            raise ValueError(data["Error Message"])
        if "Note" in data:
            logger.warning("Alpha Vantage rate limit: %s", data["Note"])
        return data


async def get_forex_rate(from_currency: str, to_currency: str) -> dict[str, Any]:
    """Fetch real-time exchange rate between two currencies."""
    cache_key = f"forex:{from_currency}:{to_currency}"
    cached = await cache.get("alpha_vantage", cache_key)
    if cached is not None:
        return cached

    try:
        data = await _av_request(
            {
                "function": "CURRENCY_EXCHANGE_RATE",
                "from_currency": from_currency,
                "to_currency": to_currency,
            }
        )
        rate_data = data.get("Realtime Currency Exchange Rate", {})
        result = {
            "from": from_currency.upper(),
            "to": to_currency.upper(),
            "rate": float(rate_data.get("5. Exchange Rate", 0)),
            "bid": float(rate_data.get("8. Bid Price", 0)),
            "ask": float(rate_data.get("9. Ask Price", 0)),
            "last_refreshed": rate_data.get("6. Last Refreshed"),
        }
        await cache.set("alpha_vantage", cache_key, result, data_type="quotes")
        return result
    except Exception:
        logger.exception("Failed to fetch forex %s/%s", from_currency, to_currency)
        return {"from": from_currency, "to": to_currency, "error": "Fetch failed"}


async def get_commodity_price(symbol: str = "WTI") -> dict[str, Any]:
    """Fetch commodity prices (WTI oil, Brent, natural gas, copper, wheat).

    Args:
        symbol: One of WTI, BRENT, NATURAL_GAS, COPPER, WHEAT, CORN, COTTON, SUGAR, COFFEE.
    """
    cache_key = f"commodity:{symbol}"
    cached = await cache.get("alpha_vantage", cache_key)
    if cached is not None:
        return cached

    function_map = {
        "WTI": "WTI",
        "BRENT": "BRENT",
        "NATURAL_GAS": "NATURAL_GAS",
        "COPPER": "COPPER",
        "WHEAT": "WHEAT",
        "CORN": "CORN",
        "COTTON": "COTTON",
        "SUGAR": "SUGAR",
        "COFFEE": "COFFEE",
    }
    func_name = function_map.get(symbol.upper())
    if not func_name:
        return {"symbol": symbol, "error": f"Unknown commodity: {symbol}"}

    try:
        data = await _av_request({"function": func_name, "interval": "monthly"})
        records = data.get("data", [])
        observations = [
            {"date": r["date"], "value": float(r["value"])}
            for r in records[:24]
            if r.get("value") and r["value"] != "."
        ]
        result = {
            "symbol": symbol.upper(),
            "observations": observations,
            "latest": observations[0] if observations else None,
        }
        await cache.set("alpha_vantage", cache_key, result, data_type="macro")
        return result
    except Exception:
        logger.exception("Failed to fetch commodity %s", symbol)
        return {"symbol": symbol, "error": "Fetch failed"}


async def get_forex_daily(
    from_currency: str,
    to_currency: str,
    output_size: str = "compact",
) -> list[dict[str, Any]]:
    """Fetch daily forex OHLC time series."""
    cache_key = f"forex_daily:{from_currency}:{to_currency}:{output_size}"
    cached = await cache.get("alpha_vantage", cache_key)
    if cached is not None:
        return cached

    try:
        data = await _av_request(
            {
                "function": "FX_DAILY",
                "from_symbol": from_currency,
                "to_symbol": to_currency,
                "outputsize": output_size,
            }
        )
        ts = data.get("Time Series FX (Daily)", {})
        records = [
            {
                "date": date,
                "open": float(vals["1. open"]),
                "high": float(vals["2. high"]),
                "low": float(vals["3. low"]),
                "close": float(vals["4. close"]),
            }
            for date, vals in sorted(ts.items(), reverse=True)
        ]
        await cache.set("alpha_vantage", cache_key, records, data_type="ohlcv")
        return records
    except Exception:
        logger.exception("Failed to fetch forex daily %s/%s", from_currency, to_currency)
        return []
