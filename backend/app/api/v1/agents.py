"""Agent status API endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.agents.protocol import AgentRole

router = APIRouter()

# Simple in-memory agent status registry
_agent_status: dict[str, str] = {role.value: "idle" for role in AgentRole}


def set_agent_status(role: str, status: str) -> None:
    """Update an agent's status (called by the coordinator during runs)."""
    _agent_status[role] = status


def get_agent_statuses() -> dict[str, str]:
    """Return a snapshot of all agent statuses."""
    return dict(_agent_status)


@router.get("/agents/status")
async def agents_status() -> list[dict[str, Any]]:
    """List all agent types with their current status (idle / busy)."""
    return [
        {"role": role, "status": status}
        for role, status in _agent_status.items()
    ]
