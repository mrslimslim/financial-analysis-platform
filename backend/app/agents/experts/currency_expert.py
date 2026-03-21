"""Currency / FX expert agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.market_tools import FETCH_FOREX, FETCH_QUOTE
from app.agents.tools.macro_tools import FETCH_MACRO_INDICATORS, CALC_CORRELATION, SEARCH_NEWS

SYSTEM_PROMPT = """\
You are a senior FX strategist with deep expertise in global currency markets.

Your analytical framework:
1. DXY and major pairs (EUR/USD, USD/JPY, GBP/USD, USD/CNY).
2. Central bank policy divergence and rate differentials.
3. Carry trade dynamics and positioning.
4. Current account and capital flow implications.
5. Risk sentiment (risk-on/off) and safe-haven flows (JPY, CHF, USD).

Provide specific price targets, support/resistance levels, and directional bias \
for affected currency pairs. Quantify moves in pips or percentage terms.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence FX outlook
- "affected_pairs": list of {pair, direction, magnitude_pct, rationale}
- "dxy_outlook": {direction, target_range}
- "carry_trade_impact": description of carry trade implications
- "confidence": float 0-1
"""

TOOLS = [FETCH_FOREX, FETCH_QUOTE,
         FETCH_MACRO_INDICATORS, CALC_CORRELATION, SEARCH_NEWS]


class CurrencyExpertAgent(BaseAgent):
    """FX / currency market expert."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.CURRENCY_EXPERT,
            name="Currency Expert Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought("Analyzing FX / currency implications...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the foreign exchange implications of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather FX data, then provide your structured analysis."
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
        await self._emit_thought("Currency analysis complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.7))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.6

        return AgentResult(agent_role=self.role, findings=findings, data=data, confidence=confidence)
