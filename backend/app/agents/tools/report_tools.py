"""Report generation tool definitions in Claude tool-use format."""

FORMAT_REPORT = {
    "name": "format_report",
    "description": (
        "Format a structured analysis report from raw findings. "
        "Accepts sections (executive_summary, macro_analysis, market_impact, "
        "transmission_chain, risk_assessment, actionable_insights) and returns "
        "a formatted markdown/HTML report."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sections": {
                "type": "object",
                "description": "Mapping of section names to content strings.",
                "properties": {
                    "executive_summary": {"type": "string"},
                    "macro_analysis": {"type": "string"},
                    "market_impact": {"type": "string"},
                    "transmission_chain": {"type": "string"},
                    "risk_assessment": {"type": "string"},
                    "actionable_insights": {"type": "string"},
                },
            },
            "format": {
                "type": "string",
                "enum": ["markdown", "html", "json"],
                "default": "markdown",
            },
            "language": {
                "type": "string",
                "enum": ["en", "zh", "both"],
                "default": "both",
            },
        },
        "required": ["sections"],
    },
}

TRANSLATE_TEXT = {
    "name": "translate_text",
    "description": "Translate financial analysis text between English and Chinese, preserving technical terminology and formatting.",
    "input_schema": {
        "type": "object",
        "properties": {
            "text": {
                "type": "string",
                "description": "The text to translate.",
            },
            "source_language": {
                "type": "string",
                "enum": ["en", "zh"],
                "description": "Source language.",
            },
            "target_language": {
                "type": "string",
                "enum": ["en", "zh"],
                "description": "Target language.",
            },
        },
        "required": ["text", "source_language", "target_language"],
    },
}

ALL_REPORT_TOOLS = [FORMAT_REPORT, TRANSLATE_TEXT]
