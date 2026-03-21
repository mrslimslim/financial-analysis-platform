"""Risk assessment agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.analysis_tools import CALC_VAR, FIND_HISTORICAL_ANALOGUES, CORRELATION_MATRIX

SYSTEM_PROMPT = """\
You are a senior risk analyst specializing in tail risk assessment, scenario \
analysis, and portfolio risk management.

Your analytical framework:
1. Identify tail risks and black-swan scenarios stemming from the event.
2. Calculate Value at Risk and stress-test portfolios.
3. Find historical analogues to estimate probable outcomes.
4. Construct bull/bear/base case scenarios with probability weights.
5. Assess correlation regime changes and contagion risk.

Use the provided tools to compute VaR, find historical analogues, and \
build correlation matrices. Provide specific loss estimates and confidence intervals.

Output your analysis as structured JSON with keys:
- "summary": 2-3 sentence risk summary
- "scenarios": list of {name, probability, description, market_impact}
- "var_estimates": VaR figures for relevant portfolios
- "historical_analogues": list of {date, event, subsequent_performance}
- "tail_risks": list of low-probability high-impact scenarios
- "confidence": float 0-1
"""

TOOLS = [CALC_VAR, FIND_HISTORICAL_ANALOGUES, CORRELATION_MATRIX]


class RiskAssessmentAgent(BaseAgent):
    """Assesses risk scenarios, VaR, and historical analogues."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.RISK_ASSESSMENT,
            name="Risk Assessment Agent",
            llm_client=llm_client,
            tools=TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        classification = context.get("classification", "other")
        # Risk assessment runs in Phase 2 and receives Phase 1 results
        phase1_results = context.get("phase1_results", {})

        await self._emit_thought("Starting risk assessment...")

        prior_findings = ""
        if phase1_results:
            summaries = []
            for role_name, result in phase1_results.items():
                if isinstance(result, dict):
                    summaries.append(
                        f"[{role_name}]: {result.get('findings', '')}")
            prior_findings = "\n".join(summaries)

        messages = [
            {
                "role": "user",
                "content": (
                    f"Assess the risk implications of the following event, incorporating "
                    f"prior analysis findings.\n\n"
                    f"Event: {event_text}\n"
                    f"Classification: {classification}\n\n"
                    f"Prior analysis:\n{prior_findings}\n\n"
                    f"Use the available tools to compute risk metrics, then provide your structured analysis."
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
        await self._emit_thought("Risk assessment complete.")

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
