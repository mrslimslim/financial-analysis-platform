"""Macroeconomic tool definitions in Claude tool-use format."""

FETCH_MACRO_INDICATORS = {
    "name": "fetch_macro_indicators",
    "description": "Fetch macroeconomic indicator time series (GDP, CPI, unemployment, PMI, etc.) for a given country or region.",
    "input_schema": {
        "type": "object",
        "properties": {
            "indicator": {
                "type": "string",
                "description": "Indicator code, e.g. 'GDP', 'CPI', 'UNEMPLOYMENT', 'PMI', 'RETAIL_SALES', 'M2'.",
            },
            "country": {
                "type": "string",
                "description": "ISO 3166-1 alpha-2 country code, e.g. 'US', 'CN', 'EU'.",
                "default": "US",
            },
            "period": {
                "type": "string",
                "enum": ["1Y", "3Y", "5Y", "10Y", "MAX"],
                "description": "How far back to retrieve data.",
                "default": "3Y",
            },
        },
        "required": ["indicator"],
    },
}

FETCH_YIELD_CURVE = {
    "name": "fetch_yield_curve",
    "description": "Fetch the current and historical yield curve for government bonds (e.g. US Treasury). Returns yields at standard maturities.",
    "input_schema": {
        "type": "object",
        "properties": {
            "country": {
                "type": "string",
                "description": "Country code, e.g. 'US', 'DE', 'JP', 'CN'.",
                "default": "US",
            },
            "date": {
                "type": "string",
                "description": "Date in YYYY-MM-DD for historical curve. Omit for latest.",
            },
        },
        "required": [],
    },
}

CALC_CORRELATION = {
    "name": "calc_correlation",
    "description": "Calculate the correlation coefficient between two time series (e.g. an indicator and an asset price).",
    "input_schema": {
        "type": "object",
        "properties": {
            "series_a": {
                "type": "string",
                "description": "Identifier for the first series, e.g. 'US_CPI' or 'SPY'.",
            },
            "series_b": {
                "type": "string",
                "description": "Identifier for the second series.",
            },
            "period": {
                "type": "string",
                "enum": ["1Y", "3Y", "5Y"],
                "description": "Look-back period.",
                "default": "3Y",
            },
            "method": {
                "type": "string",
                "enum": ["pearson", "spearman"],
                "default": "pearson",
            },
        },
        "required": ["series_a", "series_b"],
    },
}

SEARCH_NEWS = {
    "name": "search_news",
    "description": "Search for recent financial news articles related to a query. Returns headlines, sources, and summaries.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query, e.g. 'Fed rate decision', 'China GDP'.",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results.",
                "default": 10,
            },
            "language": {
                "type": "string",
                "enum": ["en", "zh"],
                "default": "en",
            },
        },
        "required": ["query"],
    },
}

ALL_MACRO_TOOLS = [FETCH_MACRO_INDICATORS, FETCH_YIELD_CURVE, CALC_CORRELATION, SEARCH_NEWS]
