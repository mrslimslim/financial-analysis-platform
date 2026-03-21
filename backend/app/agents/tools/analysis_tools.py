"""Quantitative analysis tool definitions in Claude tool-use format."""

CALC_RSI = {
    "name": "calc_rsi",
    "description": "Calculate the Relative Strength Index (RSI) for a given symbol and period. Returns the current RSI value and recent trend.",
    "input_schema": {
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "Ticker symbol.",
            },
            "period": {
                "type": "integer",
                "description": "RSI look-back period in days.",
                "default": 14,
            },
        },
        "required": ["symbol"],
    },
}

CALC_VAR = {
    "name": "calc_var",
    "description": "Calculate Value at Risk (VaR) for a portfolio or single asset using historical simulation or parametric method.",
    "input_schema": {
        "type": "object",
        "properties": {
            "symbols": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of ticker symbols in the portfolio.",
            },
            "weights": {
                "type": "array",
                "items": {"type": "number"},
                "description": "Portfolio weights (must sum to 1). If omitted, equal weight is assumed.",
            },
            "confidence": {
                "type": "number",
                "description": "Confidence level, e.g. 0.95 or 0.99.",
                "default": 0.95,
            },
            "horizon_days": {
                "type": "integer",
                "description": "Time horizon in trading days.",
                "default": 1,
            },
            "method": {
                "type": "string",
                "enum": ["historical", "parametric", "monte_carlo"],
                "default": "historical",
            },
        },
        "required": ["symbols"],
    },
}

FIND_HISTORICAL_ANALOGUES = {
    "name": "find_historical_analogues",
    "description": "Find past market events that are similar to the current scenario. Returns dates, descriptions, and subsequent market performance.",
    "input_schema": {
        "type": "object",
        "properties": {
            "event_description": {
                "type": "string",
                "description": "Natural language description of the current event.",
            },
            "asset_class": {
                "type": "string",
                "enum": ["equity", "fixed_income", "fx", "commodity", "crypto", "all"],
                "default": "all",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of analogues to return.",
                "default": 5,
            },
        },
        "required": ["event_description"],
    },
}

CORRELATION_MATRIX = {
    "name": "correlation_matrix",
    "description": "Compute a correlation matrix for a set of assets over a specified period.",
    "input_schema": {
        "type": "object",
        "properties": {
            "symbols": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of ticker symbols.",
            },
            "period": {
                "type": "string",
                "enum": ["1M", "3M", "6M", "1Y", "3Y"],
                "default": "1Y",
            },
        },
        "required": ["symbols"],
    },
}

ALL_ANALYSIS_TOOLS = [CALC_RSI, CALC_VAR, FIND_HISTORICAL_ANALOGUES, CORRELATION_MATRIX]
