"""Tests for the core GraphEngine."""

from __future__ import annotations

from app.graph.engine import GraphEngine
from app.graph.models import GraphNode, NodeCategory


class TestLoadNodes:
    def test_load_nodes(self, graph_engine: GraphEngine) -> None:
        """Seed data should contain 33 nodes."""
        assert graph_engine.node_count == 33

    def test_load_edges(self, graph_engine: GraphEngine) -> None:
        """Seed data should contain 53 edges."""
        assert graph_engine.edge_count == 53


class TestGetNode:
    def test_get_node_exists(self, graph_engine: GraphEngine) -> None:
        gold = graph_engine.get_node("gold")
        assert gold is not None
        assert gold.name == "Gold"
        assert gold.category == NodeCategory.COMMODITY
        assert gold.symbol == "GC=F"
        assert gold.data_source == "yahoo_finance"

    def test_get_node_missing(self, graph_engine: GraphEngine) -> None:
        assert graph_engine.get_node("nonexistent") is None


class TestGetNeighbors:
    def test_gold_neighbors(self, graph_engine: GraphEngine) -> None:
        """Gold's successors should be silver, platinum, and bitcoin."""
        neighbors = graph_engine.get_neighbors("gold")
        neighbor_ids = {n.id for n in neighbors}
        assert neighbor_ids == {"silver", "platinum", "bitcoin"}

    def test_missing_node_neighbors(self, graph_engine: GraphEngine) -> None:
        assert graph_engine.get_neighbors("nonexistent") == []


class TestAddDynamicNode:
    def test_add_dynamic_node(self, graph_engine: GraphEngine) -> None:
        before = graph_engine.node_count
        new_node = GraphNode(
            id="trade_war",
            name="US-China Trade War",
            category=NodeCategory.GEO_EVENT,
        )
        graph_engine.add_dynamic_node(new_node)
        assert graph_engine.node_count == before + 1
        assert graph_engine.get_node("trade_war") is not None
        assert graph_engine.get_node("trade_war").category == NodeCategory.GEO_EVENT


class TestGetNodesByCategory:
    def test_commodities(self, graph_engine: GraphEngine) -> None:
        commodities = graph_engine.get_nodes_by_category(NodeCategory.COMMODITY)
        commodity_ids = {n.id for n in commodities}
        assert "gold" in commodity_ids
        assert "silver" in commodity_ids
        assert "wti_crude" in commodity_ids
        assert len(commodities) == 7  # gold, silver, copper, platinum, wti, brent, nat_gas

    def test_crypto(self, graph_engine: GraphEngine) -> None:
        cryptos = graph_engine.get_nodes_by_category(NodeCategory.CRYPTO)
        assert len(cryptos) == 2


class TestToDict:
    def test_serialization(self, graph_engine: GraphEngine) -> None:
        data = graph_engine.to_dict()
        assert "nodes" in data
        assert "edges" in data
        assert len(data["nodes"]) == graph_engine.node_count
        assert len(data["edges"]) == graph_engine.edge_count
        # Each node dict should have an 'id' key
        assert all("id" in n for n in data["nodes"])
        # Each edge dict should have 'source' and 'target' keys
        assert all("source" in e and "target" in e for e in data["edges"])
