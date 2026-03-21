"""Report generation agent."""

from __future__ import annotations

import json
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import AgentResult, AgentRole
from app.agents.tools.report_tools import ALL_REPORT_TOOLS

SYSTEM_PROMPT = """\
You are a senior financial report writer. You compile findings from multiple \
analysis agents into a comprehensive, well-structured bilingual report.

Report sections (all required):
1. Executive Summary - Key takeaways in 3-5 bullet points
2. Macro Analysis - Monetary/fiscal policy, GDP, inflation implications
3. Market Impact - Asset classes, sectors, specific instruments affected
4. Transmission Chain - How the event propagates through financial system
5. Risk Assessment - Scenarios, tail risks, VaR estimates
6. Actionable Insights - Specific recommendations for portfolio positioning

Guidelines:
- Write clearly and concisely; every sentence should add value.
- Include specific data points, price levels, and percentages.
- Distinguish between high-confidence and speculative conclusions.
- If language is "both", produce the report in both English and Chinese.
- Use the format_report tool to produce the final structured output.
- Use the translate_text tool when bilingual output is needed.

Output your analysis as structured JSON with keys:
- "report": the full formatted report object
- "summary": 1-sentence overview
- "confidence": float 0-1
"""


class ReportGenerationAgent(BaseAgent):
    """Compiles all agent findings into a structured bilingual report."""

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.REPORT_GENERATION,
            name="Report Generation Agent",
            llm_client=llm_client,
            tools=ALL_REPORT_TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.system_prompt = SYSTEM_PROMPT

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        event_text = context.get("event_text", "")
        language = context.get("language", "both")
        all_results = context.get("all_results", {})
        graph_data = context.get("graph_data", {})

        await self._emit_thought("Compiling analysis report...")

        # Build a comprehensive context from all prior results
        sections_input: list[str] = []
        for role_name, result in all_results.items():
            if isinstance(result, dict):
                sections_input.append(
                    f"=== {role_name} ===\n{json.dumps(result, indent=2, default=str)}")
            else:
                sections_input.append(f"=== {role_name} ===\n{result}")

        messages = [
            {
                "role": "user",
                "content": (
                    f"Compile the following analysis findings into a comprehensive report.\n\n"
                    f"Event: {event_text}\n"
                    f"Language: {language}\n\n"
                    f"Agent findings:\n{''.join(sections_input)}\n\n"
                    f"Graph/transmission data:\n{json.dumps(graph_data, indent=2, default=str)}\n\n"
                    f"Use the format_report and translate_text tools as needed. "
                    f"Produce the final structured report."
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
        await self._emit_thought("Report generation complete.")

        try:
            data = json.loads(text)
            findings = data.get("summary", text)
            confidence = float(data.get("confidence", 0.8))
        except (json.JSONDecodeError, ValueError):
            data = {"raw": text}
            findings = text
            confidence = 0.7

        return AgentResult(
            agent_role=self.role,
            findings=findings,
            data=data,
            confidence=confidence,
        )
