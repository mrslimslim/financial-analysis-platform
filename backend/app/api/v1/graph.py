"""Graph API endpoints – full graph, transmission chains, and node filtering."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.graph.engine import GraphEngine
from app.graph.models import Direction, NodeCategory, TransmissionResult
from app.graph.transmission import TransmissionEngine

logger = logging.getLogger(__name__)
router = APIRouter()

# ── Shared graph engine singleton ──────────────────────────────────────────
_graph_engine: GraphEngine | None = None


def _get_graph_engine() -> GraphEngine:
    """Lazy-initialise and return the shared graph engine."""
    global _graph_engine
    if _graph_engine is None:
        _graph_engine = GraphEngine()
        # Attempt to load seed data
        data_dir = Path(__file__).resolve().parents[3] / "data"
        nodes_path = data_dir / "graph" / "nodes.yaml"
        edges_path = data_dir / "graph" / "edges.yaml"
        if nodes_path.exists() and edges_path.exists():
            _graph_engine.load_from_yaml(nodes_path, edges_path)
            logger.info(
                "Graph loaded: %d nodes, %d edges",
                _graph_engine.node_count,
                _graph_engine.edge_count,
            )
        else:
            logger.warning("Graph seed files not found at %s – starting with empty graph", data_dir)
    return _graph_engine


# ── Endpoints ──────────────────────────────────────────────────────────────


@router.get("/graph/full")
async def get_full_graph() -> dict[str, Any]:
    """Return the complete knowledge graph with all nodes and edges."""
    engine = _get_graph_engine()
    return engine.to_dict()


@router.get("/graph/transmission")
async def get_transmission(
    source: str = Query(..., description="Source node ID"),
    impact: float = Query(..., ge=0.0, le=1.0, description="Initial impact magnitude (0-1)"),
    direction: str = Query(..., pattern=r"^(UP|DOWN|up|down)$", description="Impact direction: UP or DOWN"),
) -> dict[str, Any]:
    """Calculate and return the transmission chain from a source node."""
    engine = _get_graph_engine()

    node = engine.get_node(source)
    if node is None:
        raise HTTPException(status_code=404, detail=f"Node '{source}' not found in graph")

    try:
        dir_enum = Direction(direction.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid direction: {direction}")

    tx_engine = TransmissionEngine(engine)
    result: TransmissionResult = tx_engine.calculate_transmission(
        source_node_id=source,
        initial_impact=impact,
        direction=dir_enum,
    )
    return result.model_dump()


@router.get("/graph/nodes")
async def get_nodes_by_category(
    category: str = Query(None, description="Filter by node category"),
) -> list[dict[str, Any]]:
    """Return graph nodes, optionally filtered by category."""
    engine = _get_graph_engine()

    if category is None:
        nodes = engine.get_all_nodes()
    else:
        try:
            cat_enum = NodeCategory(category)
        except ValueError:
            valid = [c.value for c in NodeCategory]
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category '{category}'. Valid: {valid}",
            )
        nodes = engine.get_nodes_by_category(cat_enum)

    return [n.model_dump() for n in nodes]
