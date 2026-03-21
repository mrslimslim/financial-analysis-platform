"""Message protocol dataclasses for the multi-agent analysis system."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class AgentRole(str, Enum):
    """Roles available in the analysis agent system."""

    COORDINATOR = "coordinator"
    MACRO_ANALYSIS = "macro_analysis"
    MICRO_ANALYSIS = "micro_analysis"
    RISK_ASSESSMENT = "risk_assessment"
    REPORT_GENERATION = "report_generation"
    CURRENCY_EXPERT = "currency_expert"
    COMMODITY_EXPERT = "commodity_expert"
    BOND_EXPERT = "bond_expert"
    STOCK_EXPERT = "stock_expert"
    CRYPTO_EXPERT = "crypto_expert"


class EventClassification(str, Enum):
    """Classification categories for financial events."""

    MONETARY_POLICY = "monetary_policy"
    GEOPOLITICAL = "geopolitical"
    ECONOMIC_DATA = "economic_data"
    MARKET_SHOCK = "market_shock"
    OTHER = "other"


@dataclass
class AgentThought:
    """A streaming thought emitted by an agent during analysis.

    These are pushed to the SSE event bus so the frontend can show
    real-time reasoning progress.
    """

    agent_role: AgentRole
    content: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    tool_calls: list[dict[str, Any]] | None = None
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_role": self.agent_role.value,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "tool_calls": self.tool_calls,
            "metadata": self.metadata,
        }


@dataclass
class AnalysisPlan:
    """The plan produced by the coordinator before dispatching agents."""

    event: str
    classification: EventClassification
    required_agents: list[AgentRole]
    phases: list[dict[str, Any]]
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "event": self.event,
            "classification": self.classification.value,
            "required_agents": [r.value for r in self.required_agents],
            "phases": self.phases,
        }


@dataclass
class AgentResult:
    """The output returned by an agent after completing its analysis."""

    agent_role: AgentRole
    findings: str
    data: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_role": self.agent_role.value,
            "findings": self.findings,
            "data": self.data,
            "confidence": self.confidence,
        }


@dataclass
class AnalysisRequest:
    """An incoming analysis request from the user."""

    event_text: str
    language: str = "both"  # "zh", "en", or "both"
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    def __post_init__(self) -> None:
        if self.language not in ("zh", "en", "both"):
            raise ValueError(f"language must be 'zh', 'en', or 'both', got {self.language!r}")
