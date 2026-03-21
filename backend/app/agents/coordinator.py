"""Coordinator agent that orchestrates the full multi-agent analysis flow."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from openai import AsyncOpenAI

from app.agents.base import BaseAgent
from app.agents.protocol import (
    AgentResult,
    AgentRole,
    AnalysisPlan,
    AnalysisRequest,
    EventClassification,
)
from app.agents.tools.graph_tools import ALL_GRAPH_TOOLS

# Functional agents
from app.agents.functional.macro_analysis import MacroAnalysisAgent
from app.agents.functional.micro_analysis import MicroAnalysisAgent
from app.agents.functional.risk_assessment import RiskAssessmentAgent
from app.agents.functional.report_generation import ReportGenerationAgent

# Expert agents
from app.agents.experts.currency_expert import CurrencyExpertAgent
from app.agents.experts.commodity_expert import CommodityExpertAgent
from app.agents.experts.bond_expert import BondExpertAgent
from app.agents.experts.stock_expert import StockExpertAgent
from app.agents.experts.crypto_expert import CryptoExpertAgent

logger = logging.getLogger(__name__)

# Maps classification → which expert agents to activate
CLASSIFICATION_AGENT_MAP: dict[str, list[AgentRole]] = {
    "monetary_policy": [
        AgentRole.CURRENCY_EXPERT,
        AgentRole.BOND_EXPERT,
        AgentRole.STOCK_EXPERT,
    ],
    "geopolitical": [
        AgentRole.COMMODITY_EXPERT,
        AgentRole.CURRENCY_EXPERT,
        AgentRole.STOCK_EXPERT,
        AgentRole.BOND_EXPERT,
    ],
    "economic_data": [
        AgentRole.BOND_EXPERT,
        AgentRole.STOCK_EXPERT,
        AgentRole.CURRENCY_EXPERT,
    ],
    "market_shock": [
        AgentRole.STOCK_EXPERT,
        AgentRole.BOND_EXPERT,
        AgentRole.CURRENCY_EXPERT,
        AgentRole.COMMODITY_EXPERT,
        AgentRole.CRYPTO_EXPERT,
    ],
    "other": [
        AgentRole.STOCK_EXPERT,
        AgentRole.BOND_EXPERT,
    ],
}

CLASSIFIER_SYSTEM_PROMPT = """\
You are a financial event classifier. Given an event description, classify it \
into exactly one of these categories: monetary_policy, geopolitical, economic_data, \
market_shock, other.

Respond with ONLY the classification string, nothing else.
"""


class CoordinatorAgent(BaseAgent):
    """Orchestrates the full multi-agent financial analysis flow.

    Phases:
        1. Classify event → determine which agents are needed
        2. Create analysis plan
        3. Phase 1: parallel dispatch to functional (macro, micro) + expert agents
        4. Phase 2: risk assessment (depends on Phase 1 results)
        5. Phase 3: graph transmission calculation
        6. Phase 4: report generation (compiles everything)

    使用 DeepSeek 模型，通过 OpenAI 兼容模式调用。
    """

    def __init__(
        self,
        llm_client: AsyncOpenAI,
        event_bus: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            role=AgentRole.COORDINATOR,
            name="Coordinator Agent",
            llm_client=llm_client,
            tools=ALL_GRAPH_TOOLS,
            event_bus=event_bus,
            **kwargs,
        )
        self.client = llm_client
        self._event_bus = event_bus
        self._agent_kwargs = kwargs

        # Build agent registry
        self._agents: dict[AgentRole, BaseAgent] = self._build_agents()

    def _build_agents(self) -> dict[AgentRole, BaseAgent]:
        """Instantiate all child agents."""
        common = dict(
            llm_client=self.client,
            event_bus=self._event_bus,
            **self._agent_kwargs,
        )
        return {
            # Functional
            AgentRole.MACRO_ANALYSIS: MacroAnalysisAgent(**common),
            AgentRole.MICRO_ANALYSIS: MicroAnalysisAgent(**common),
            AgentRole.RISK_ASSESSMENT: RiskAssessmentAgent(**common),
            AgentRole.REPORT_GENERATION: ReportGenerationAgent(**common),
            # Experts
            AgentRole.CURRENCY_EXPERT: CurrencyExpertAgent(**common),
            AgentRole.COMMODITY_EXPERT: CommodityExpertAgent(**common),
            AgentRole.BOND_EXPERT: BondExpertAgent(**common),
            AgentRole.STOCK_EXPERT: StockExpertAgent(**common),
            AgentRole.CRYPTO_EXPERT: CryptoExpertAgent(**common),
        }

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    async def run_analysis(
        self, event_text: str, language: str = "both"
    ) -> dict[str, Any]:
        """Run the full multi-phase analysis pipeline."""
        request = AnalysisRequest(event_text=event_text, language=language)
        await self._emit_thought(f"Received analysis request: {event_text[:100]}...")

        # Step 1: Classify the event
        classification = await self._classify_event(event_text)
        await self._emit_thought(f"Event classified as: {classification.value}")

        # Step 2: Create analysis plan
        plan = self._create_plan(event_text, classification)
        await self._emit_thought(
            f"Analysis plan created: {len(plan.required_agents)} agents across {len(plan.phases)} phases"
        )

        # Step 3 – Phase 1: Parallel dispatch to functional + expert agents
        await self._emit_thought("Phase 1: Dispatching functional and expert agents in parallel...")
        phase1_results = await self._run_phase1(plan, event_text, classification)

        # Step 4 – Phase 2: Risk assessment
        await self._emit_thought("Phase 2: Running risk assessment...")
        risk_result = await self._run_phase2(event_text, classification, phase1_results)

        # Step 5 – Phase 3: Graph transmission
        await self._emit_thought("Phase 3: Computing transmission graph...")
        graph_data = await self._run_phase3(request.id, event_text, classification)

        # Step 6 – Phase 4: Report generation
        await self._emit_thought("Phase 4: Generating final report...")
        all_results = {**phase1_results}
        all_results[AgentRole.RISK_ASSESSMENT.value] = risk_result.to_dict()
        report_result = await self._run_phase4(
            event_text, language, all_results, graph_data
        )

        await self._emit_thought("Analysis complete.")

        return {
            "request_id": request.id,
            "plan": plan.to_dict(),
            "phase1_results": phase1_results,
            "risk_assessment": risk_result.to_dict(),
            "graph_data": graph_data,
            "report": report_result.to_dict(),
        }

    # ------------------------------------------------------------------
    # Required ABC method
    # ------------------------------------------------------------------

    async def analyze(self, context: dict[str, Any]) -> AgentResult:
        """Implement ABC; delegates to ``run_analysis``."""
        result = await self.run_analysis(
            event_text=context.get("event_text", ""),
            language=context.get("language", "both"),
        )
        return AgentResult(
            agent_role=self.role,
            findings=result.get("report", {}).get(
                "findings", "Analysis complete."),
            data=result,
            confidence=result.get("report", {}).get("confidence", 0.7),
        )

    # ------------------------------------------------------------------
    # Internal phases
    # ------------------------------------------------------------------

    async def _classify_event(self, event_text: str) -> EventClassification:
        """Use DeepSeek to classify the event into a category."""
        try:
            response = await self._call_llm(
                system_prompt=CLASSIFIER_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": event_text}],
                tools=[],
            )
            raw = self._extract_text(response).strip().lower()
            return EventClassification(raw)
        except (ValueError, RuntimeError):
            logger.warning(
                "Event classification failed, defaulting to 'other'")
            return EventClassification.OTHER

    def _create_plan(
        self, event_text: str, classification: EventClassification
    ) -> AnalysisPlan:
        """Build the analysis plan based on event classification."""
        expert_roles = CLASSIFICATION_AGENT_MAP.get(
            classification.value,
            CLASSIFICATION_AGENT_MAP["other"],
        )
        required = [
            AgentRole.MACRO_ANALYSIS,
            AgentRole.MICRO_ANALYSIS,
            *expert_roles,
            AgentRole.RISK_ASSESSMENT,
            AgentRole.REPORT_GENERATION,
        ]

        phases = [
            {
                "phase": 1,
                "name": "Parallel Analysis",
                "agents": [
                    AgentRole.MACRO_ANALYSIS.value,
                    AgentRole.MICRO_ANALYSIS.value,
                    *[r.value for r in expert_roles],
                ],
            },
            {
                "phase": 2,
                "name": "Risk Assessment",
                "agents": [AgentRole.RISK_ASSESSMENT.value],
                "depends_on": [1],
            },
            {
                "phase": 3,
                "name": "Graph Transmission",
                "agents": [AgentRole.COORDINATOR.value],
                "depends_on": [1],
            },
            {
                "phase": 4,
                "name": "Report Generation",
                "agents": [AgentRole.REPORT_GENERATION.value],
                "depends_on": [2, 3],
            },
        ]

        return AnalysisPlan(
            event=event_text,
            classification=classification,
            required_agents=required,
            phases=phases,
        )

    async def _run_phase1(
        self,
        plan: AnalysisPlan,
        event_text: str,
        classification: EventClassification,
    ) -> dict[str, Any]:
        """Phase 1: Run macro, micro, and expert agents in parallel."""
        phase1_agents = [
            role
            for role in plan.required_agents
            if role
            not in (
                AgentRole.RISK_ASSESSMENT,
                AgentRole.REPORT_GENERATION,
                AgentRole.COORDINATOR,
            )
        ]

        context = {
            "event_text": event_text,
            "classification": classification.value,
        }

        async def _safe_run(role: AgentRole) -> tuple[str, AgentResult | None]:
            agent = self._agents.get(role)
            if agent is None:
                return role.value, None
            try:
                result = await agent.analyze(context)
                return role.value, result
            except Exception as exc:
                logger.error("Agent %s failed: %s",
                             role.value, exc, exc_info=True)
                await self._emit_thought(f"Agent {role.value} failed: {exc}")
                return role.value, AgentResult(
                    agent_role=role,
                    findings=f"Analysis failed: {exc}",
                    data={"error": str(exc)},
                    confidence=0.0,
                )

        tasks = [_safe_run(role) for role in phase1_agents]
        raw_results = await asyncio.gather(*tasks)

        results: dict[str, Any] = {}
        for role_name, result in raw_results:
            if result is not None:
                results[role_name] = result.to_dict()

        return results

    async def _run_phase2(
        self,
        event_text: str,
        classification: EventClassification,
        phase1_results: dict[str, Any],
    ) -> AgentResult:
        """Phase 2: Risk assessment using Phase 1 outputs."""
        agent = self._agents[AgentRole.RISK_ASSESSMENT]
        context = {
            "event_text": event_text,
            "classification": classification.value,
            "phase1_results": phase1_results,
        }
        try:
            return await agent.analyze(context)
        except Exception as exc:
            logger.error("Risk assessment failed: %s", exc, exc_info=True)
            return AgentResult(
                agent_role=AgentRole.RISK_ASSESSMENT,
                findings=f"Risk assessment failed: {exc}",
                data={"error": str(exc)},
                confidence=0.0,
            )

    async def _run_phase3(
        self,
        event_id: str,
        event_text: str,
        classification: EventClassification,
    ) -> dict[str, Any]:
        """Phase 3: Compute the transmission graph using graph tools."""
        await self._emit_thought("Querying financial transmission graph...")
        try:
            graph_system_prompt = (
                "You are computing the financial contagion transmission graph. "
                "Use the graph tools to build the transmission chain for this event. "
                "Return JSON with keys: nodes, edges, epicenter, max_depth."
            )
            user_content = (
                f"Build the transmission graph for:\n"
                f"Event: {event_text}\n"
                f"Classification: {classification.value}\n"
                f"Event ID: {event_id}"
            )

            messages = [{"role": "user", "content": user_content}]

            response = await self._call_llm(
                system_prompt=graph_system_prompt,
                messages=messages,
                tools=ALL_GRAPH_TOOLS,
            )

            # Process tool calls in agentic loop
            for _ in range(5):
                tool_uses = self._extract_tool_use(response)
                if not tool_uses:
                    break

                # 构建 tool 结果
                tool_results = []
                for tc in tool_uses:
                    await self._emit_thought(f"Graph tool: {tc['name']}", tool_call=tc)
                    tool_results.append({
                        "tool_use_id": tc["id"],
                        "content": json.dumps({
                            "status": "ok",
                            "data": f"[{tc['name']} result placeholder]",
                        }),
                    })

                # 使用 helper 构建正确的 OpenAI 消息格式
                new_messages = self._build_tool_result_messages(
                    response, tool_results)
                messages.extend(new_messages)

                response = await self._call_llm(
                    system_prompt=graph_system_prompt,
                    messages=messages,
                    tools=ALL_GRAPH_TOOLS,
                )

            text = self._extract_text(response)
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"raw": text}
        except Exception as exc:
            logger.error("Graph computation failed: %s", exc, exc_info=True)
            return {"error": str(exc)}

    async def _run_phase4(
        self,
        event_text: str,
        language: str,
        all_results: dict[str, Any],
        graph_data: dict[str, Any],
    ) -> AgentResult:
        """Phase 4: Generate the final report."""
        agent = self._agents[AgentRole.REPORT_GENERATION]
        context = {
            "event_text": event_text,
            "language": language,
            "all_results": all_results,
            "graph_data": graph_data,
        }
        try:
            return await agent.analyze(context)
        except Exception as exc:
            logger.error("Report generation failed: %s", exc, exc_info=True)
            return AgentResult(
                agent_role=AgentRole.REPORT_GENERATION,
                findings=f"Report generation failed: {exc}",
                data={"error": str(exc)},
                confidence=0.0,
            )
