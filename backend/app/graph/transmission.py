"""Transmission‑chain engine: weighted BFS across the knowledge graph."""

from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Any

from app.graph.engine import GraphEngine
from app.graph.models import Direction, TransmissionResult, TransmissionStep


class TransmissionEngine:
    """Calculate how a shock at one node propagates through the graph."""

    # Prune thresholds
    MIN_IMPACT = 0.05
    MAX_DEPTH = 4

    def __init__(self, graph_engine: GraphEngine) -> None:
        self._engine = graph_engine

    def calculate_transmission(
        self,
        source_node_id: str,
        initial_impact: float,
        direction: Direction,
        *,
        min_impact: float | None = None,
        max_depth: int | None = None,
    ) -> TransmissionResult:
        """Run weighted BFS from *source_node_id*.

        Algorithm
        ---------
        * ``child_impact = parent_impact * abs(edge_weight)``
        * If edge weight is negative the direction flips (UP ↔ DOWN).
        * Prune when ``impact < min_impact`` or ``depth > max_depth``.

        Returns an ordered :class:`TransmissionResult`.
        """
        _min_impact = min_impact if min_impact is not None else self.MIN_IMPACT
        _max_depth = max_depth if max_depth is not None else self.MAX_DEPTH

        g = self._engine.nx_graph
        if source_node_id not in g:
            return TransmissionResult(
                source_event=source_node_id,
                steps=[],
                chains=[],
                timestamp=datetime.utcnow(),
            )

        visited: dict[str, TransmissionStep] = {}
        chains: list[list[str]] = []

        # BFS queue: (node_id, impact, direction, depth, path)
        queue: deque[tuple[str, float, Direction, int, list[str]]] = deque()
        start_path = [source_node_id]
        start_step = TransmissionStep(
            node_id=source_node_id,
            impact=abs(initial_impact),
            direction=direction,
            depth=0,
            path=start_path,
        )
        visited[source_node_id] = start_step
        queue.append((source_node_id, abs(initial_impact), direction, 0, start_path))

        while queue:
            node_id, impact, cur_dir, depth, path = queue.popleft()

            if depth >= _max_depth:
                # terminal node → record chain
                if len(path) > 1:
                    chains.append(list(path))
                continue

            successors = list(g.successors(node_id))
            if not successors and len(path) > 1:
                chains.append(list(path))
                continue

            has_valid_child = False
            for child_id in successors:
                edge_data = g.edges[node_id, child_id]
                weight = edge_data.get("weight", 0.0)

                child_impact = impact * abs(weight)
                if child_impact < _min_impact:
                    continue

                # Negative weight flips direction
                if weight < 0:
                    child_dir = Direction.DOWN if cur_dir == Direction.UP else Direction.UP
                else:
                    child_dir = cur_dir

                child_path = path + [child_id]
                child_depth = depth + 1

                # Only visit if we haven't seen this node or we found a stronger path
                if child_id not in visited or visited[child_id].impact < child_impact:
                    step = TransmissionStep(
                        node_id=child_id,
                        impact=child_impact,
                        direction=child_dir,
                        depth=child_depth,
                        path=child_path,
                    )
                    visited[child_id] = step
                    queue.append((child_id, child_impact, child_dir, child_depth, child_path))
                    has_valid_child = True

            if not has_valid_child and len(path) > 1:
                chains.append(list(path))

        # Order steps by impact descending (exclude source)
        steps = sorted(
            [s for nid, s in visited.items() if nid != source_node_id],
            key=lambda s: s.impact,
            reverse=True,
        )

        # Deduplicate chains
        unique_chains: list[list[str]] = []
        seen_chain_keys: set[str] = set()
        for chain in chains:
            key = "->".join(chain)
            if key not in seen_chain_keys:
                seen_chain_keys.add(key)
                unique_chains.append(chain)

        return TransmissionResult(
            source_event=source_node_id,
            steps=steps,
            chains=unique_chains,
            timestamp=datetime.utcnow(),
        )
