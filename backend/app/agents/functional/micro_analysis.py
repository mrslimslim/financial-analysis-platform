"""Micro / sector-level analysis agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.market_tools import FETCH_QUOTE, FETCH_OHLCV, FETCH_SECTOR_PERFORMANCE
from app.agents.tools.analysis_tools import CALC_RSI

SYSTEM_PROMPT = """\
You are a senior equity and sector analyst specializing in asset-level and \
sector-level impact analysis.

Your analytical framework:
1. Identify directly affected assets and sectors.
2. Evaluate supply-demand dynamics, earnings impact, and valuation effects.
3. Analyze sector rotation implications and relative value.
4. Assess technical levels (support/resistance, momentum via RSI).

Use the provided tools to fetch real-time quotes, historical price data, \
sector performance, and RSI calculations. Provide specific price levels \
and percentage moves.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence executive summary
- "affected_assets": list of {symbol, direction, magnitude, rationale}
- "sector_impact": list of {sector, direction, magnitude}
- "technical_levels": key support/resistance for major assets
- "confidence": float 0-1
"""

TOOLS = [FETCH_QUOTE, FETCH_OHLCV, FETCH_SECTOR_PERFORMANCE, CALC_RSI]


class MicroAnalysisAgent(BaseAgent):
    """Analyzes asset-level and sector-level market impact."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.MICRO_ANALYSIS,
            name="Micro Analysis Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought(f"Starting micro/sector analysis for: {event_text[:80]}...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the asset-level and sector-level impact of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather market data, then provide your structured analysis."
                ),
            }
        ]

        max_iterations = 10
        for _ in range(max_iterations):
            response = await self._call_claude(messages=messages)
            tool_uses = self._extract_tool_use(response)

            if not tool_uses:
                break

            tool_results = []
            for tool_call in tool_uses:
                await self._emit_thought(f"Calling tool: {tool_call['name']}", tool_call=tool_call)
                tool_results.append(
                    {
                        "tool_use_id": tool_call["id"],
                        "content": json.dumps({"status": "ok", "data": f"[{tool_call['name']} result placeholder]"}),
                    }
                )
            new_msgs = self._build_tool_result_messages(response, tool_results)
            messages.extend(new_msgs)

        text = self._extract_text(response)
        await self._emit_thought("Micro analysis complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.7))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.6

        return AgentResult(
            agent_role=self.role,
            findings=findings,
            data=data,
            confidence=confidence,
        )
