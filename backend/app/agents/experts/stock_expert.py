"""Stock / equity market expert agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.market_tools import FETCH_QUOTE, FETCH_OHLCV, FETCH_SECTOR_PERFORMANCE
from app.agents.tools.analysis_tools import CALC_RSI, CORRELATION_MATRIX

SYSTEM_PROMPT = """\
You are a senior equity strategist covering global stock markets.

Your analytical framework:
1. Index-level impact: S&P 500, NASDAQ, DJIA, CSI 300, Euro Stoxx, Nikkei.
2. Sector rotation: which sectors benefit/suffer, relative value shifts.
3. Earnings impact: how the event affects corporate earnings estimates.
4. Valuation: P/E, EV/EBITDA implications given changing discount rates.
5. Technical analysis: key support/resistance, momentum, breadth.
6. Fund flows: ETF flows, margin debt, retail vs institutional positioning.

Provide specific index targets, sector calls, and stock-level ideas where relevant.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence equity outlook
- "index_outlook": list of {index, direction, target_range, rationale}
- "sector_rotation": list of {sector, stance: overweight/underweight, rationale}
- "earnings_impact": description of earnings revision expectations
- "key_stocks": list of {symbol, direction, rationale}
- "confidence": float 0-1
"""

TOOLS = [FETCH_QUOTE, FETCH_OHLCV,
         FETCH_SECTOR_PERFORMANCE, CALC_RSI, CORRELATION_MATRIX]


class StockExpertAgent(BaseAgent):
    """Equity / stock market expert."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.STOCK_EXPERT,
            name="Stock Expert Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought("Analyzing equity market implications...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the equity/stock market implications of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather equity data, then provide your structured analysis."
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
        await self._emit_thought("Equity analysis complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.7))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.6

        return AgentResult(agent_role=self.role, findings=findings, data=data, confidence=confidence)
