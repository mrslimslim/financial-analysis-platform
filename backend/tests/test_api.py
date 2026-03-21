"""Tests for the FastAPI endpoints (graph & transmission)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.graph.engine import GraphEngine
from app.graph.models import Direction
from app.graph.transmission import TransmissionEngine


# ---------------------------------------------------------------------------
# Build a lightweight FastAPI app that only exposes graph endpoints.
# This avoids needing a real database / Redis for unit tests.
# ---------------------------------------------------------------------------

def _create_test_app() -> TestClient:
    """Create a minimal FastAPI app with graph endpoints for testing."""
    from pathlib import Path

    from fastapi import FastAPI, Query

    app = FastAPI()

    seeds_dir = Path(__file__).resolve().parent.parent / "app" / "graph" / "seeds"
    engine = GraphEngine()
    engine.load_from_yaml(seeds_dir / "nodes.yaml", seeds_dir / "edges.yaml")
    tx_engine = TransmissionEngine(engine)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "version": "0.1.0"}

    @app.get("/api/v1/graph")
    async def full_graph() -> dict:
        return engine.to_dict()

    @app.get("/api/v1/graph/transmission")
    async def transmission(
        source: str = Query(...),
        direction: str = Query("up"),
        impact: float = Query(1.0),
    ) -> dict:
        d = Direction.UP if direction == "up" else Direction.DOWN
        result = tx_engine.calculate_transmission(source, impact, d)
        return result.model_dump()

    return TestClient(app)


@pytest.fixture(scope="module")
def client() -> TestClient:
    return _create_test_app()


class TestHealthEndpoint:
    def test_health(self, client: TestClient) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert "version" in body


class TestGetFullGraph:
    def test_get_full_graph(self, client: TestClient) -> None:
        resp = client.get("/api/v1/graph")
        assert resp.status_code == 200
        body = resp.json()
        assert "nodes" in body
        assert "edges" in body
        assert len(body["nodes"]) == 33
        assert len(body["edges"]) == 53


class TestGetTransmission:
    def test_get_transmission(self, client: TestClient) -> None:
        resp = client.get(
            "/api/v1/graph/transmission",
            params={"source": "fed_funds_rate", "direction": "up", "impact": 1.0},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["source_event"] == "fed_funds_rate"
        assert isinstance(body["steps"], list)
        assert len(body["steps"]) > 0
        # Verify DXY appears
        dxy_steps = [s for s in body["steps"] if s["node_id"] == "dxy"]
        assert len(dxy_steps) == 1
        assert dxy_steps[0]["direction"] == "up"
