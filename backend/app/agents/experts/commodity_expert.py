"""Commodity market expert agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.market_tools import FETCH_QUOTE, FETCH_OHLCV
from app.agents.tools.macro_tools import SEARCH_NEWS, CALC_CORRELATION

SYSTEM_PROMPT = """\
You are a senior commodity strategist covering energy, metals, and agricultural markets.

Your analytical framework:
1. Supply-demand fundamentals: production, inventories, OPEC policy, mine output.
2. Geopolitical supply risk: sanctions, trade routes, conflict zones.
3. Demand drivers: industrial activity (PMI), China demand, seasonal patterns.
4. Financial flows: speculative positioning, ETF flows, contango/backwardation.
5. Cross-commodity linkages: energy → metals → agriculture cost pass-through.

Provide specific price targets and ranges for affected commodities (WTI, Brent, \
gold, silver, copper, iron ore, soybeans, etc.).

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence commodity outlook
- "affected_commodities": list of {commodity, direction, magnitude_pct, rationale}
- "supply_demand_balance": description of supply/demand shift
- "geopolitical_risk": assessment of supply disruption probability
- "confidence": float 0-1
"""

TOOLS = [FETCH_QUOTE, FETCH_OHLCV, SEARCH_NEWS, CALC_CORRELATION]


class CommodityExpertAgent(BaseAgent):
    """Commodity market expert."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.COMMODITY_EXPERT,
            name="Commodity Expert Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought("Analyzing commodity market implications...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the commodity market implications of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather commodity data, then provide your structured analysis."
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
            for tc in tool_uses:
                await self._emit_thought(f"Calling tool: {tc['name']}", tool_call=tc)
                tool_results.append({
                    "tool_use_id": tc["id"],
                    "content": json.dumps({"status": "ok", "data": f"[{tc['name']} result placeholder]"}),
                })
            new_msgs = self._build_tool_result_messages(response, tool_results)
            messages.extend(new_msgs)

        text = self._extract_text(response)
        await self._emit_thought("Commodity analysis complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.7))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.6

        return AgentResult(agent_role=self.role, findings=findings, data=data, confidence=confidence)
