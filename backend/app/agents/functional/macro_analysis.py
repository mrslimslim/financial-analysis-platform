"""Macro-economic analysis agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.macro_tools import ALL_MACRO_TOOLS

SYSTEM_PROMPT = """\
You are a senior macroeconomic analyst specializing in global monetary policy, \
fiscal policy, GDP dynamics, inflation, and international capital flows.

Your analytical framework:
1. Identify the primary macro transmission channels (interest rates, credit, \
exchange rates, wealth effect, expectations).
2. Evaluate the policy stance and likely central bank reaction function.
3. Assess cross-border spillovers and capital flow implications.
4. Quantify the macro impact with historical precedent where possible.

Always ground your analysis in data. Use the provided tools to fetch macro \
indicators, yield curves, correlations, and news. Provide specific numbers \
and date ranges to support your conclusions.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence executive summary
- "channels": list of transmission channels with descriptions
- "impact_assessment": magnitude and direction of macro impact
- "confidence": float 0-1
- "data_points": key data cited
"""


class MacroAnalysisAgent(BaseAgent):
    """Analyzes macroeconomic implications of financial events."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.MACRO_ANALYSIS,
            name="Macro Analysis Agent",
            llm_client=llm_client,
            tools=ALL_MACRO_TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")

        await self._emit_thought(f"Starting macro analysis for: {event_text[:80]}...")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Analyze the macroeconomic implications of the following event.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Use the available tools to gather data, then provide your structured analysis."
                ),
            }
        ]

        # Agentic loop: keep calling Claude until we get a final text response
        max_iterations = 10
        for _ in range(max_iterations):
            response = await self._call_claude(messages=messages)
            tool_uses = self._extract_tool_use(response)

            if not tool_uses:
                break

            tool_results = []
            for tool_call in tool_uses:
                await self._emit_thought(
                    f"Calling tool: {tool_call['name']}",
                    tool_call=tool_call,
                )
                tool_results.append(
                    {
                        "tool_use_id": tool_call["id"],
                        "content": json.dumps(
                            {"status": "ok",
                                "data": f"[{tool_call['name']} result placeholder]"}
                        ),
                    }
                )
            new_msgs = self._build_tool_result_messages(response, tool_results)
            messages.extend(new_msgs)
        text = self._extract_text(response)
        await self._emit_thought("Macro analysis complete.")

        # Parse structured output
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
