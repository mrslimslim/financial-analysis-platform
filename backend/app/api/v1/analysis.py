"""Analysis API endpoints – create, poll, stream (SSE), and history."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.db.database import get_db
from app.db.models import AgentThought as AgentThoughtModel, Analysis, AnalysisResult

logger = logging.getLogger(__name__)
router = APIRouter()

# ── In-memory event bus for SSE streaming ──────────────────────────────────
# Maps analysis_id → list of asyncio.Queue consumers
_sse_subscribers: dict[str, list[asyncio.Queue]] = {}


def publish_sse_event(analysis_id: str, event: dict[str, Any]) -> None:
    """Push an event to all active SSE subscribers for a given analysis."""
    for queue in _sse_subscribers.get(analysis_id, []):
        queue.put_nowait(event)


# ── Request / Response schemas ─────────────────────────────────────────────


class AnalysisCreateRequest(BaseModel):
    event_text: str = Field(..., min_length=1, max_length=2000,
                            description="Event description to analyse")
    language: str = Field("both", pattern=r"^(zh|en|both)$",
                          description="Output language: zh, en, or both")


class AnalysisCreateResponse(BaseModel):
    analysis_id: str
    status: str


class AnalysisDetailResponse(BaseModel):
    id: str
    query: str
    status: str
    config: dict | None = None
    created_at: str
    updated_at: str
    results: list[dict[str, Any]] = []
    thoughts: list[dict[str, Any]] = []


class AnalysisHistoryItem(BaseModel):
    id: str
    query: str
    status: str
    created_at: str


class AnalysisHistoryResponse(BaseModel):
    items: list[AnalysisHistoryItem]
    total: int
    page: int
    page_size: int


# ── Background coordinator task ────────────────────────────────────────────


async def _run_analysis_background(analysis_id: str, event_text: str, language: str) -> None:
    """Run the coordinator analysis pipeline in the background."""
    from app.db.database import async_session_factory

    try:
        # Lazy import to avoid circular deps at module level
        from app.agents.base import create_llm_client
        from app.agents.coordinator import CoordinatorAgent

        client = create_llm_client()

        # Simple event bus that publishes to SSE and persists thoughts
        class _EventBus:
            async def emit_thought(self, thought: Any) -> None:
                thought_dict = thought.to_dict() if hasattr(
                    thought, "to_dict") else {"content": str(thought)}
                publish_sse_event(
                    analysis_id, {"type": "thought", "data": thought_dict})

        coordinator = CoordinatorAgent(
            llm_client=client,
            event_bus=_EventBus(),
        )

        publish_sse_event(
            analysis_id, {"type": "status", "data": {"status": "processing"}})

        result = await coordinator.run_analysis(event_text=event_text, language=language)

        # Persist results
        async with async_session_factory() as session:
            analysis = await session.get(Analysis, uuid.UUID(analysis_id))
            if analysis:
                analysis.status = "completed"
                ar = AnalysisResult(
                    analysis_id=uuid.UUID(analysis_id),
                    agent_name="coordinator",
                    result_type="full_report",
                    data=result,
                    confidence=result.get("report", {}).get("confidence"),
                )
                session.add(ar)
                await session.commit()

        # Publish final events
        publish_sse_event(analysis_id, {"type": "report", "data": result})
        publish_sse_event(analysis_id, {"type": "done"})

    except Exception as exc:
        logger.exception("Background analysis %s failed", analysis_id)
        async with async_session_factory() as session:
            analysis = await session.get(Analysis, uuid.UUID(analysis_id))
            if analysis:
                analysis.status = "failed"
                await session.commit()
        publish_sse_event(
            analysis_id, {"type": "error", "data": {"message": str(exc)}})
        publish_sse_event(analysis_id, {"type": "done"})
    finally:
        # Cleanup subscribers after a short delay so clients can receive "done"
        await asyncio.sleep(2)
        _sse_subscribers.pop(analysis_id, None)


# ── Endpoints ──────────────────────────────────────────────────────────────


@router.post("/analysis", response_model=AnalysisCreateResponse)
async def create_analysis(
    body: AnalysisCreateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> AnalysisCreateResponse:
    """Create a new analysis and start background processing."""
    analysis = Analysis(
        query=body.event_text,
        status="processing",
        config={"language": body.language},
    )
    db.add(analysis)
    await db.flush()

    analysis_id = str(analysis.id)

    # Initialise SSE subscriber list for this analysis
    _sse_subscribers[analysis_id] = []

    background_tasks.add_task(_run_analysis_background,
                              analysis_id, body.event_text, body.language)

    return AnalysisCreateResponse(analysis_id=analysis_id, status="processing")


@router.get("/analysis/history", response_model=AnalysisHistoryResponse)
async def list_analyses(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> AnalysisHistoryResponse:
    """Return paginated analysis history (newest first)."""
    # Total count
    count_stmt = select(func.count()).select_from(Analysis)
    total = (await db.execute(count_stmt)).scalar_one()

    # Paginated items
    offset = (page - 1) * page_size
    stmt = (
        select(Analysis)
        .order_by(Analysis.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()

    items = [
        AnalysisHistoryItem(
            id=str(a.id),
            query=a.query,
            status=a.status,
            created_at=a.created_at.isoformat(),
        )
        for a in rows
    ]
    return AnalysisHistoryResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/analysis/{analysis_id}", response_model=AnalysisDetailResponse)
async def get_analysis(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> AnalysisDetailResponse:
    """Return full analysis details including results and agent thoughts."""
    try:
        uid = uuid.UUID(analysis_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid analysis ID format")

    analysis = await db.get(Analysis, uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return AnalysisDetailResponse(
        id=str(analysis.id),
        query=analysis.query,
        status=analysis.status,
        config=analysis.config,
        created_at=analysis.created_at.isoformat(),
        updated_at=analysis.updated_at.isoformat(),
        results=[
            {
                "id": str(r.id),
                "agent_name": r.agent_name,
                "result_type": r.result_type,
                "data": r.data,
                "confidence": r.confidence,
                "created_at": r.created_at.isoformat(),
            }
            for r in analysis.results
        ],
        thoughts=[
            {
                "id": str(t.id),
                "agent_name": t.agent_name,
                "thought_type": t.thought_type,
                "content": t.content,
                "metadata": t.metadata_,
                "created_at": t.created_at.isoformat(),
            }
            for t in analysis.thoughts
        ],
    )


@router.get("/analysis/{analysis_id}/stream")
async def stream_analysis(analysis_id: str):
    """SSE endpoint that streams real-time agent thoughts for an analysis."""
    queue: asyncio.Queue = asyncio.Queue()

    # Register this consumer
    if analysis_id not in _sse_subscribers:
        _sse_subscribers[analysis_id] = []
    _sse_subscribers[analysis_id].append(queue)

    async def event_generator():
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=60.0)
                except asyncio.TimeoutError:
                    # Send keepalive comment
                    yield {"comment": "keepalive"}
                    continue

                event_type = event.get("type", "message")
                if event_type == "done":
                    yield {"event": "done", "data": json.dumps({"status": "done"})}
                    break
                else:
                    yield {
                        "event": event_type,
                        "data": json.dumps(event.get("data", {}), default=str),
                    }
        finally:
            # Unregister this consumer
            subs = _sse_subscribers.get(analysis_id, [])
            if queue in subs:
                subs.remove(queue)

    return EventSourceResponse(event_generator())
