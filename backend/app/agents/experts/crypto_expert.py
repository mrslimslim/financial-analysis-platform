"""Cryptocurrency expert agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.market_tools import FETCH_QUOTE, FETCH_OHLCV
from app.agents.tools.macro_tools import SEARCH_NEWS
from app.agents.tools.analysis_tools import CALC_RSI, CORRELATION_MATRIX

SYSTEM_PROMPT = """\
You are a senior crypto strategist covering digital assets and blockchain markets.

Your analytical framework:
1. BTC and ETH as macro barometers: correlation to risk assets, DXY, real rates.
2. On-chain metrics: active addresses, exchange flows, whale movements, NVT.
3. Regulatory sentiment: SEC/CFTC actions, global regulatory developments.
4. DeFi and stablecoin dynamics: TVL shifts, stablecoin supply, lending rates.
5. Market microstructure: futures funding rates, open interest, liquidation levels.
6. Risk correlation: crypto beta to equities, decoupling/re-coupling dynamics.

Provide specific price targets and key levels for BTC, ETH, and affected altcoins.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence crypto outlook
- "btc_outlook": {direction, target_range, key_levels, rationale}
- "eth_outlook": {direction, target_range, key_levels, rationale}
- "altcoin_impact": list of {symbol, direction, rationale}
- "on_chain_signals": key on-chain metrics
- "regulatory_risk": assessment of regulatory headwinds/tailwinds
- "confidence": float 0-1
"""

TOOLS = [FETCH_QUOTE, FETCH_OHLCV, SEARCH_NEWS, CALC_RSI, CORRELATION_MATRIX]


class CryptoExpertAgent(BaseAgent):
    """Cryptocurrency market expert."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.CRYPTO_EXPERT,
            name="Crypto Expert Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought("Analyzing crypto market implications...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the cryptocurrency market implications of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather crypto data, then provide your structured analysis."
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
        await self._emit_thought("Crypto analysis complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.7))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.6

        return AgentResult(agent_role=self.role, findings=findings, data=data, confidence=confidence)
