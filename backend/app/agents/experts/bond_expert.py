"""Bond / fixed-income expert agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.market_tools import FETCH_QUOTE, FETCH_OHLCV
from app.agents.tools.macro_tools import FETCH_YIELD_CURVE, FETCH_MACRO_INDICATORS, CALC_CORRELATION

SYSTEM_PROMPT = """\
You are a senior fixed-income strategist specializing in government bonds, \
credit markets, and interest rate derivatives.

Your analytical framework:
1. Yield curve analysis: shape (steepening/flattening/inversion), term premium.
2. Term spread dynamics: 2s10s, 3m10y, and implications for recession probability.
3. Credit spreads: IG vs HY, sector-level spreads, CDS.
4. Rate expectations: Fed funds futures, OIS curves, dot plot implications.
5. Duration and convexity risk in current environment.
6. Cross-border bond flows: UST foreign holdings, EM bond dynamics.

Provide specific yield targets, spread levels, and duration recommendations.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence fixed-income outlook
- "yield_curve_outlook": {shape_change, key_points}
- "spread_assessment": {ig_spreads, hy_spreads, direction}
- "rate_expectations": {fed_funds_terminal, timing}
- "affected_instruments": list of {instrument, direction, magnitude_bps, rationale}
- "confidence": float 0-1
"""

TOOLS = [FETCH_QUOTE, FETCH_OHLCV, FETCH_YIELD_CURVE,
         FETCH_MACRO_INDICATORS, CALC_CORRELATION]


class BondExpertAgent(BaseAgent):
    """Fixed-income / bond market expert."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.BOND_EXPERT,
            name="Bond Expert Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought("Analyzing fixed-income implications...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the bond / fixed-income implications of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather bond data, then provide your structured analysis."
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
        await self._emit_thought("Bond analysis complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.7))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.6

        return AgentResult(agent_role=self.role, findings=findings, data=data, confidence=confidence)
