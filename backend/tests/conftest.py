"""Shared fixtures for the financial analysis platform test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.graph.engine import GraphEngine
from app.graph.transmission import TransmissionEngine

SEEDS_DIR = Path(__file__).resolve().parent.parent / "app" / "graph" / "seeds"


@pytest.fixture()
def graph_engine() -> GraphEngine:
    """Return a GraphEngine pre-loaded with the YAML seed data."""
    engine = GraphEngine()
    engine.load_from_yaml(
        nodes_path=SEEDS_DIR / "nodes.yaml",
        edges_path=SEEDS_DIR / "edges.yaml",
    )
    return engine


@pytest.fixture()
def transmission_engine(graph_engine: GraphEngine) -> TransmissionEngine:
    """Return a TransmissionEngine wired to the seeded graph."""
    return TransmissionEngine(graph_engine)
