"""Market data tool definitions in Claude tool-use format."""

FETCH_QUOTE = {
    "name": "fetch_quote",
    "description": "Fetch the latest real-time quote for a given ticker symbol. Returns price, change, volume, and market cap.",
    "input_schema": {
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "Ticker symbol, e.g. 'AAPL', 'EURUSD', 'BTC-USD'.",
            },
            "exchange": {
                "type": "string",
                "description": "Optional exchange code, e.g. 'NYSE', 'NASDAQ', 'BINANCE'.",
            },
        },
        "required": ["symbol"],
    },
}

FETCH_OHLCV = {
    "name": "fetch_ohlcv",
    "description": "Fetch historical OHLCV (open/high/low/close/volume) candlestick data for a symbol over a date range and interval.",
    "input_schema": {
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "Ticker symbol.",
            },
            "interval": {
                "type": "string",
                "enum": ["1m", "5m", "15m", "1h", "4h", "1d", "1w", "1M"],
                "description": "Candlestick interval.",
            },
            "start_date": {
                "type": "string",
                "description": "Start date in YYYY-MM-DD format.",
            },
            "end_date": {
                "type": "string",
                "description": "End date in YYYY-MM-DD format. Defaults to today.",
            },
        },
        "required": ["symbol", "interval", "start_date"],
    },
}

FETCH_SECTOR_PERFORMANCE = {
    "name": "fetch_sector_performance",
    "description": "Fetch performance data for market sectors (e.g. S&P 500 sectors). Returns sector name, change %, and leading/lagging stocks.",
    "input_schema": {
        "type": "object",
        "properties": {
            "market": {
                "type": "string",
                "description": "Market to query, e.g. 'US', 'CN', 'EU'.",
                "default": "US",
            },
            "period": {
                "type": "string",
                "enum": ["1d", "1w", "1M", "3M", "YTD", "1Y"],
                "description": "Performance period.",
                "default": "1d",
            },
        },
        "required": [],
    },
}

FETCH_FOREX = {
    "name": "fetch_forex",
    "description": "Fetch current and historical foreign exchange rates for a currency pair.",
    "input_schema": {
        "type": "object",
        "properties": {
            "base": {
                "type": "string",
                "description": "Base currency ISO code, e.g. 'USD'.",
            },
            "quote": {
                "type": "string",
                "description": "Quote currency ISO code, e.g. 'CNY'.",
            },
            "period": {
                "type": "string",
                "enum": ["spot", "1d", "1w", "1M", "3M", "1Y"],
                "description": "Data period. 'spot' returns only the latest rate.",
                "default": "spot",
            },
        },
        "required": ["base", "quote"],
    },
}

ALL_MARKET_TOOLS = [FETCH_QUOTE, FETCH_OHLCV, FETCH_SECTOR_PERFORMANCE, FETCH_FOREX]
