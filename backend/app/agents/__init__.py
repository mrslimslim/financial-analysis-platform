"""Multi-agent financial analysis system.

Provides a coordinator-based architecture where specialized agents
(macro, micro, risk, report, and domain experts) collaborate to
analyze financial events and produce comprehensive reports.
"""

from app.agents.protocol import (
    AgentRole,
    AgentThought,
    AnalysisPlan,
    AgentResult,
    AnalysisRequest,
)
from app.agents.coordinator import CoordinatorAgent

__all__ = [
    "AgentRole",
    "AgentThought",
    "AnalysisPlan",
    "AgentResult",
    "AnalysisRequest",
    "CoordinatorAgent",
]
