"""Core knowledge‑graph engine backed by NetworkX."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import networkx as nx
import yaml

from app.graph.models import GraphEdge, GraphNode, NodeCategory, RelationType


class GraphEngine:
    """In‑memory financial knowledge graph with YAML persistence."""

    def __init__(self) -> None:
        self._graph: nx.DiGraph = nx.DiGraph()
        self._nodes: dict[str, GraphNode] = {}
        self._edges: list[GraphEdge] = []

    # ── Loading ──────────────────────────────────────────────────────────

    def load_from_yaml(
        self,
        nodes_path: str | Path,
        edges_path: str | Path,
    ) -> None:
        """Load nodes and edges from YAML seed files."""
        nodes_path = Path(nodes_path)
        edges_path = Path(edges_path)

        with open(nodes_path, "r", encoding="utf-8") as f:
            nodes_data: list[dict[str, Any]] = yaml.safe_load(f) or []

        with open(edges_path, "r", encoding="utf-8") as f:
            edges_data: list[dict[str, Any]] = yaml.safe_load(f) or []

        for nd in nodes_data:
            node = GraphNode(**nd)
            self._add_node_obj(node)

        for ed in edges_data:
            edge = GraphEdge(**ed)
            self._add_edge_obj(edge)

    # ── Node CRUD ────────────────────────────────────────────────────────

    def _add_node_obj(self, node: GraphNode) -> None:
        self._nodes[node.id] = node
        self._graph.add_node(node.id, **node.model_dump())

    def _add_edge_obj(self, edge: GraphEdge) -> None:
        self._edges.append(edge)
        self._graph.add_edge(
            edge.source,
            edge.target,
            **edge.model_dump(),
        )

    def add_dynamic_node(self, node: GraphNode) -> None:
        """Add a node at runtime (e.g. a geo‑event)."""
        self._add_node_obj(node)

    def add_dynamic_edge(self, edge: GraphEdge) -> None:
        """Add an edge at runtime."""
        self._add_edge_obj(edge)

    # ── Queries ──────────────────────────────────────────────────────────

    def get_all_nodes(self) -> list[GraphNode]:
        return list(self._nodes.values())

    def get_all_edges(self) -> list[GraphEdge]:
        return list(self._edges)

    def get_node(self, node_id: str) -> GraphNode | None:
        return self._nodes.get(node_id)

    def get_neighbors(self, node_id: str) -> list[GraphNode]:
        """Return direct successors of *node_id*."""
        if node_id not in self._graph:
            return []
        return [
            self._nodes[nid]
            for nid in self._graph.successors(node_id)
            if nid in self._nodes
        ]

    def get_predecessors(self, node_id: str) -> list[GraphNode]:
        """Return direct predecessors of *node_id*."""
        if node_id not in self._graph:
            return []
        return [
            self._nodes[nid]
            for nid in self._graph.predecessors(node_id)
            if nid in self._nodes
        ]

    def get_subgraph(self, node_ids: list[str]) -> dict[str, Any]:
        """Return a serialisable subgraph containing only *node_ids*."""
        sub = self._graph.subgraph(node_ids).copy()
        nodes = [self._nodes[n].model_dump() for n in sub.nodes if n in self._nodes]
        edges = [
            data
            for _u, _v, data in sub.edges(data=True)
        ]
        return {"nodes": nodes, "edges": edges}

    def get_edge(self, source: str, target: str) -> GraphEdge | None:
        """Return the edge from *source* to *target*, if it exists."""
        if self._graph.has_edge(source, target):
            data = self._graph.edges[source, target]
            return GraphEdge(**data)
        return None

    def get_nodes_by_category(self, category: NodeCategory) -> list[GraphNode]:
        """Return all nodes of a given category."""
        return [n for n in self._nodes.values() if n.category == category]

    # ── Serialization ────────────────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        """Full graph as a JSON‑serialisable dict."""
        return {
            "nodes": [n.model_dump() for n in self._nodes.values()],
            "edges": [e.model_dump() for e in self._edges],
        }

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return len(self._edges)

    @property
    def nx_graph(self) -> nx.DiGraph:
        """Expose the underlying NetworkX graph for advanced algorithms."""
        return self._graph
