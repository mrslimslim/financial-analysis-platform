"""Tushare Pro 数据提供者 - 提供 A 股、港股、指数、基金、期货等金融数据。

Tushare Pro 是国内领先的金融数据接口平台，提供丰富的行情、财务、宏观经济等数据。
文档：https://tushare.pro/document/2

本模块通过 Tushare Pro API 获取以下数据：
- 股票行情（实时报价、历史 K 线）
- 指数行情（上证、深证、沪深300 等）
- 宏观经济数据（GDP、CPI、PMI、M2 等）
- 外汇数据
- 期货数据
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import get_settings
from app.data.cache import cache

logger = logging.getLogger(__name__)

TUSHARE_API_URL = "http://api.tushare.pro"


async def _tushare_request(
    api_name: str,
    params: dict[str, Any] | None = None,
    fields: str = "",
) -> dict[str, Any]:
    """执行 Tushare Pro API 请求。

    Args:
        api_name: 接口名称，如 'daily', 'stock_basic' 等。
        params: 请求参数字典。
        fields: 需要返回的字段列表，逗号分隔。

    Returns:
        Tushare API 返回的数据字典。
    """
    settings = get_settings()
    if not settings.tushare_api_token:
        logger.warning("Tushare API token not configured")
        return {"error": "Tushare API token not configured"}

    payload = {
        "api_name": api_name,
        "token": settings.tushare_api_token,
        "params": params or {},
        "fields": fields,
    }

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(TUSHARE_API_URL, json=payload)
        resp.raise_for_status()
        data = resp.json()

        if data.get("code") != 0:
            error_msg = data.get("msg", "Unknown Tushare API error")
            logger.error("Tushare API error: %s (api: %s)",
                         error_msg, api_name)
            return {"error": error_msg}

        return data


def _parse_tushare_dataframe(data: dict[str, Any]) -> list[dict[str, Any]]:
    """将 Tushare 返回的 {fields: [...], items: [[...]]} 格式转换为字典列表。"""
    result_data = data.get("data", {})
    fields = result_data.get("fields", [])
    items = result_data.get("items", [])

    if not fields or not items:
        return []

    return [dict(zip(fields, row)) for row in items]


# ─── 股票行情 ─────────────────────────────────────────────────────────


async def get_stock_basic(
    ts_code: str = "",
    exchange: str = "",
    list_status: str = "L",
) -> list[dict[str, Any]]:
    """获取股票基本信息列表。

    Args:
        ts_code: 股票代码（如 '000001.SZ'），为空则返回全部。
        exchange: 交易所（SSE=上交所, SZSE=深交所）。
        list_status: L=上市, D=退市, P=暂停上市。
    """
    cache_key = f"stock_basic:{ts_code}:{exchange}:{list_status}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        params: dict[str, Any] = {"list_status": list_status}
        if ts_code:
            params["ts_code"] = ts_code
        if exchange:
            params["exchange"] = exchange

        data = await _tushare_request(
            "stock_basic",
            params=params,
            fields="ts_code,symbol,name,area,industry,market,list_date",
        )
        records = _parse_tushare_dataframe(data)
        await cache.set("tushare", cache_key, records, data_type="ohlcv")
        return records
    except Exception:
        logger.exception("Failed to fetch stock basic info")
        return []


async def get_quote(ticker: str) -> dict[str, Any]:
    """获取股票/指数实时行情（通过日线数据模拟）。

    Args:
        ticker: 股票代码，支持以下格式：
            - A 股代码如 '000001.SZ', '600000.SH'
            - 简单代码如 '000001'（自动补全为 .SZ 或 .SH）
    """
    ts_code = _normalize_ts_code(ticker)
    cache_key = f"quote:{ts_code}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        # 使用日线数据获取最新行情
        today = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=10)).strftime("%Y%m%d")

        data = await _tushare_request(
            "daily",
            params={
                "ts_code": ts_code,
                "start_date": start_date,
                "end_date": today,
            },
            fields="ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount",
        )
        records = _parse_tushare_dataframe(data)

        if not records:
            return {"ticker": ts_code, "error": "No data available"}

        latest = records[0]  # Tushare 返回最新日期在前
        result = {
            "ticker": ts_code,
            "name": "",  # 名称需要通过 stock_basic 获取
            "price": latest.get("close"),
            "previous_close": latest.get("pre_close"),
            "open": latest.get("open"),
            "day_high": latest.get("high"),
            "day_low": latest.get("low"),
            "volume": latest.get("vol"),
            "amount": latest.get("amount"),
            "change": latest.get("change"),
            "change_pct": latest.get("pct_chg"),
            "trade_date": latest.get("trade_date"),
            "fetched_at": datetime.now().isoformat(),
        }

        # 尝试补充股票名称
        try:
            basic = await get_stock_basic(ts_code=ts_code)
            if basic:
                result["name"] = basic[0].get("name", "")
                result["industry"] = basic[0].get("industry", "")
        except Exception:
            pass

        await cache.set("tushare", cache_key, result, data_type="quotes")
        return result
    except Exception:
        logger.exception("Failed to fetch quote for %s", ts_code)
        return {"ticker": ts_code, "error": "Quote fetch failed"}


async def get_ohlcv(
    ticker: str,
    start_date: str = "",
    end_date: str = "",
    period: str = "6mo",
) -> list[dict[str, Any]]:
    """获取 OHLCV 历史 K 线数据。

    Args:
        ticker: 股票/指数代码。
        start_date: 开始日期（YYYYMMDD）。
        end_date: 结束日期（YYYYMMDD）。
        period: 如果未指定 start_date，则使用预定义的时间范围（1mo, 3mo, 6mo, 1y）。
    """
    ts_code = _normalize_ts_code(ticker)

    if not end_date:
        end_date = datetime.now().strftime("%Y%m%d")
    if not start_date:
        period_map = {
            "1mo": 30,
            "3mo": 90,
            "6mo": 180,
            "1y": 365,
            "2y": 730,
        }
        days = period_map.get(period, 180)
        start_date = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")

    cache_key = f"ohlcv:{ts_code}:{start_date}:{end_date}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        # 判断是否为指数
        if _is_index_code(ts_code):
            data = await _tushare_request(
                "index_daily",
                params={
                    "ts_code": ts_code,
                    "start_date": start_date,
                    "end_date": end_date,
                },
                fields="ts_code,trade_date,open,high,low,close,vol,amount",
            )
        else:
            data = await _tushare_request(
                "daily",
                params={
                    "ts_code": ts_code,
                    "start_date": start_date,
                    "end_date": end_date,
                },
                fields="ts_code,trade_date,open,high,low,close,vol,amount",
            )

        raw_records = _parse_tushare_dataframe(data)

        records = [
            {
                "date": r["trade_date"],
                "open": round(float(r["open"]), 4) if r.get("open") else None,
                "high": round(float(r["high"]), 4) if r.get("high") else None,
                "low": round(float(r["low"]), 4) if r.get("low") else None,
                "close": round(float(r["close"]), 4) if r.get("close") else None,
                "volume": int(float(r["vol"])) if r.get("vol") else 0,
                "amount": round(float(r["amount"]), 4) if r.get("amount") else 0,
            }
            for r in raw_records
        ]

        # 按日期升序排列
        records.sort(key=lambda x: x["date"])
        await cache.set("tushare", cache_key, records, data_type="ohlcv")
        return records
    except Exception:
        logger.exception("Failed to fetch OHLCV for %s", ts_code)
        return []


async def get_index_daily(
    ts_code: str = "000001.SH",
    start_date: str = "",
    end_date: str = "",
) -> list[dict[str, Any]]:
    """获取指数日线行情。

    常用指数代码：
        000001.SH = 上证综指
        399001.SZ = 深证成指
        399006.SZ = 创业板指
        000300.SH = 沪深300
        000016.SH = 上证50
        000905.SH = 中证500
    """
    return await get_ohlcv(ts_code, start_date, end_date)


# ─── 板块/行业 ─────────────────────────────────────────────────────────


async def get_sector_performance() -> dict[str, Any]:
    """获取行业板块涨跌排行（通过申万行业指数）。"""
    cache_key = "sector_performance"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        # 获取申万一级行业指数的日线数据
        today = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=5)).strftime("%Y%m%d")

        data = await _tushare_request(
            "index_daily",
            params={
                "ts_code": "",
                "start_date": start_date,
                "end_date": today,
            },
            fields="ts_code,trade_date,close,pct_chg",
        )

        # 获取主要行业指数的表现
        # 申万行业指数代码映射
        sw_indices = {
            "农林牧渔": "801010.SI",
            "采掘": "801020.SI",
            "化工": "801030.SI",
            "钢铁": "801040.SI",
            "有色金属": "801050.SI",
            "电子": "801080.SI",
            "汽车": "801880.SI",
            "家用电器": "801110.SI",
            "食品饮料": "801120.SI",
            "纺织服装": "801130.SI",
            "医药生物": "801150.SI",
            "公用事业": "801160.SI",
            "交通运输": "801170.SI",
            "房地产": "801180.SI",
            "商业贸易": "801200.SI",
            "银行": "801780.SI",
            "非银金融": "801790.SI",
            "计算机": "801750.SI",
            "传媒": "801760.SI",
            "通信": "801770.SI",
            "国防军工": "801740.SI",
            "电气设备": "801730.SI",
        }

        results: dict[str, Any] = {}
        for sector_name, index_code in sw_indices.items():
            try:
                idx_data = await _tushare_request(
                    "index_daily",
                    params={
                        "ts_code": index_code,
                        "start_date": start_date,
                        "end_date": today,
                    },
                    fields="ts_code,trade_date,close,pct_chg",
                )
                idx_records = _parse_tushare_dataframe(idx_data)
                if idx_records:
                    latest = idx_records[0]
                    results[sector_name] = {
                        "index_code": index_code,
                        "price": latest.get("close"),
                        "change_pct": latest.get("pct_chg"),
                        "trade_date": latest.get("trade_date"),
                    }
                else:
                    results[sector_name] = {
                        "index_code": index_code, "error": "No data"}
            except Exception:
                results[sector_name] = {
                    "index_code": index_code, "error": "Fetch failed"}

        await cache.set("tushare", cache_key, results, data_type="ohlcv")
        return results
    except Exception:
        logger.exception("Failed to fetch sector performance")
        return {}


# ─── 宏观经济数据 ───────────────────────────────────────────────────────


async def get_cn_gdp(start_quarter: str = "") -> list[dict[str, Any]]:
    """获取中国 GDP 季度数据。"""
    cache_key = f"cn_gdp:{start_quarter}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        params: dict[str, Any] = {}
        if start_quarter:
            params["start_q"] = start_quarter

        data = await _tushare_request(
            "cn_gdp",
            params=params,
            fields="quarter,gdp,gdp_yoy,pi,pi_yoy,si,si_yoy,ti,ti_yoy",
        )
        records = _parse_tushare_dataframe(data)
        await cache.set("tushare", cache_key, records, data_type="macro")
        return records
    except Exception:
        logger.exception("Failed to fetch CN GDP data")
        return []


async def get_cn_cpi(start_month: str = "") -> list[dict[str, Any]]:
    """获取中国 CPI 月度数据。"""
    cache_key = f"cn_cpi:{start_month}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        params: dict[str, Any] = {}
        if start_month:
            params["start_m"] = start_month

        data = await _tushare_request(
            "cn_cpi",
            params=params,
            fields="month,nt_yoy,nt_mom,nt_accu,town_yoy,town_mom,cnt_yoy,cnt_mom",
        )
        records = _parse_tushare_dataframe(data)
        await cache.set("tushare", cache_key, records, data_type="macro")
        return records
    except Exception:
        logger.exception("Failed to fetch CN CPI data")
        return []


async def get_cn_ppi(start_month: str = "") -> list[dict[str, Any]]:
    """获取中国 PPI 月度数据。"""
    cache_key = f"cn_ppi:{start_month}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        params: dict[str, Any] = {}
        if start_month:
            params["start_m"] = start_month

        data = await _tushare_request(
            "cn_ppi",
            params=params,
            fields="month,ppi_yoy,ppi_mp_yoy,ppi_cgp_yoy,ppi_cmrm_yoy",
        )
        records = _parse_tushare_dataframe(data)
        await cache.set("tushare", cache_key, records, data_type="macro")
        return records
    except Exception:
        logger.exception("Failed to fetch CN PPI data")
        return []


async def get_cn_money_supply(start_month: str = "") -> list[dict[str, Any]]:
    """获取中国货币供应量（M0/M1/M2）数据。"""
    cache_key = f"cn_money:{start_month}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        params: dict[str, Any] = {}
        if start_month:
            params["start_m"] = start_month

        data = await _tushare_request(
            "cn_m",
            params=params,
            fields="month,m0,m0_yoy,m1,m1_yoy,m2,m2_yoy",
        )
        records = _parse_tushare_dataframe(data)
        await cache.set("tushare", cache_key, records, data_type="macro")
        return records
    except Exception:
        logger.exception("Failed to fetch CN money supply data")
        return []


async def get_shibor(start_date: str = "") -> list[dict[str, Any]]:
    """获取 SHIBOR（上海银行间同业拆放利率）数据。"""
    cache_key = f"shibor:{start_date}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)
                          ).strftime("%Y%m%d")

        data = await _tushare_request(
            "shibor",
            params={"start_date": start_date},
            fields="date,on,1w,2w,1m,3m,6m,9m,1y",
        )
        records = _parse_tushare_dataframe(data)
        await cache.set("tushare", cache_key, records, data_type="macro")
        return records
    except Exception:
        logger.exception("Failed to fetch SHIBOR data")
        return []


async def get_macro_indicator(indicator: str, limit: int = 60) -> dict[str, Any]:
    """获取宏观指标（统一入口，兼容原有 FRED 接口格式）。

    Args:
        indicator: 指标名称，支持以下值：
            - cn_gdp: 中国 GDP
            - cn_cpi: 中国 CPI
            - cn_ppi: 中国 PPI
            - cn_money: 货币供应量
            - shibor: SHIBOR 利率
    """
    indicator_func_map = {
        "cn_gdp": get_cn_gdp,
        "cn_cpi": get_cn_cpi,
        "cn_ppi": get_cn_ppi,
        "cn_money": get_cn_money_supply,
        "shibor": get_shibor,
    }

    func = indicator_func_map.get(indicator)
    if not func:
        return {"indicator": indicator, "error": f"Unknown indicator: {indicator}"}

    try:
        records = await func()
        # 限制返回条数
        records = records[:limit] if records else []
        return {
            "indicator": indicator,
            "observations": records,
            "latest": records[0] if records else None,
        }
    except Exception:
        logger.exception("Failed to fetch macro indicator %s", indicator)
        return {"indicator": indicator, "error": "Fetch failed"}


# ─── 外汇数据 ───────────────────────────────────────────────────────


async def get_forex_rate(from_currency: str, to_currency: str) -> dict[str, Any]:
    """获取外汇汇率数据（通过央行中间价）。"""
    cache_key = f"forex:{from_currency}:{to_currency}"
    cached = await cache.get("tushare", cache_key)
    if cached is not None:
        return cached

    try:
        today = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=10)).strftime("%Y%m%d")

        data = await _tushare_request(
            "exchange_rate",
            params={
                "start_date": start_date,
                "end_date": today,
            },
        )
        records = _parse_tushare_dataframe(data)

        # 过滤目标货币对
        pair_key = f"{from_currency.upper()}/{to_currency.upper()}"
        matched = [
            r for r in records
            if r.get("curr_type") == from_currency.upper()
            and r.get("curr_name", "").find(to_currency.upper()) >= 0
        ]

        if not matched:
            # 尝试直接返回所有汇率数据
            result = {
                "from": from_currency.upper(),
                "to": to_currency.upper(),
                "records": records[:5] if records else [],
                "note": "Exact pair not found, returning available rates",
            }
        else:
            latest = matched[0]
            result = {
                "from": from_currency.upper(),
                "to": to_currency.upper(),
                "rate": latest.get("exchange_rate"),
                "date": latest.get("trade_date"),
            }

        await cache.set("tushare", cache_key, result, data_type="quotes")
        return result
    except Exception:
        logger.exception("Failed to fetch forex %s/%s",
                         from_currency, to_currency)
        return {"from": from_currency, "to": to_currency, "error": "Fetch failed"}


# ─── 工具函数 ───────────────────────────────────────────────────────


def _normalize_ts_code(ticker: str) -> str:
    """标准化股票代码为 Tushare 格式。

    示例:
        '000001' → '000001.SZ'
        '600000' → '600000.SH'
        '000001.SZ' → '000001.SZ'（已标准化）
        'AAPL' → 'AAPL'（非 A 股，保持不变）
    """
    ticker = ticker.strip().upper()
    if "." in ticker:
        return ticker

    # 尝试判断 A 股代码
    if ticker.isdigit() and len(ticker) == 6:
        if ticker.startswith(("6", "9")):
            return f"{ticker}.SH"
        elif ticker.startswith(("0", "2", "3")):
            return f"{ticker}.SZ"
        elif ticker.startswith("4") or ticker.startswith("8"):
            return f"{ticker}.BJ"  # 北交所

    return ticker


def _is_index_code(ts_code: str) -> bool:
    """判断是否为指数代码。

    常见指数代码特征：
    - 上证指数类：以 '000' 开头 + '.SH'
    - 深证指数类：以 '399' 开头 + '.SZ'
    - 申万行业指数：以 '801' 开头 + '.SI'
    """
    if ts_code.endswith(".SI"):
        return True
    code = ts_code.split(".")[0]
    suffix = ts_code.split(".")[-1] if "." in ts_code else ""

    if suffix == "SH" and code.startswith("000") and len(code) == 6:
        return True
    if suffix == "SZ" and code.startswith("399") and len(code) == 6:
        return True
    return False
