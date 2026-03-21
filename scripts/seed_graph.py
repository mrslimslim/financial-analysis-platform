#!/usr/bin/env python3
"""Load and validate the financial knowledge graph seed data.

Usage:
    python scripts/seed_graph.py
"""

from __future__ import annotations

import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

SEEDS_DIR = Path(__file__).resolve().parent.parent / "backend" / "app" / "graph" / "seeds"
NODES_PATH = SEEDS_DIR / "nodes.yaml"
EDGES_PATH = SEEDS_DIR / "edges.yaml"


def main() -> int:
    # ── Load ──────────────────────────────────────────────────────────
    with open(NODES_PATH, "r", encoding="utf-8") as f:
        nodes_data: list[dict] = yaml.safe_load(f) or []

    with open(EDGES_PATH, "r", encoding="utf-8") as f:
        edges_data: list[dict] = yaml.safe_load(f) or []

    node_ids = {n["id"] for n in nodes_data}

    # ── Validate edges reference existing nodes ──────────────────────
    errors: list[str] = []
    for i, edge in enumerate(edges_data):
        src, tgt = edge.get("source"), edge.get("target")
        if src not in node_ids:
            errors.append(f"Edge #{i}: source '{src}' not found in nodes")
        if tgt not in node_ids:
            errors.append(f"Edge #{i}: target '{tgt}' not found in nodes")

    if errors:
        print("VALIDATION ERRORS:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("Validation passed: all edge endpoints reference existing nodes.\n")

    # ── Stats: nodes by category ─────────────────────────────────────
    cat_counter = Counter(n.get("category", "unknown") for n in nodes_data)
    print(f"Total nodes: {len(nodes_data)}")
    print("Nodes by category:")
    for cat, count in sorted(cat_counter.items()):
        print(f"  {cat:25s}  {count}")

    # ── Stats: edges ─────────────────────────────────────────────────
    print(f"\nTotal edges: {len(edges_data)}")

    # Degree (out + in)
    degree: Counter[str] = Counter()
    adjacency: defaultdict[str, set[str]] = defaultdict(set)
    for edge in edges_data:
        src, tgt = edge["source"], edge["target"]
        degree[src] += 1
        degree[tgt] += 1
        adjacency[src].add(tgt)
        adjacency[tgt].add(src)

    if node_ids:
        avg_degree = sum(degree.values()) / len(node_ids)
        print(f"Average degree: {avg_degree:.2f}")

    # ── Connected components (undirected) ────────────────────────────
    visited: set[str] = set()
    components: int = 0

    def bfs(start: str) -> None:
        queue = [start]
        while queue:
            node = queue.pop()
            if node in visited:
                continue
            visited.add(node)
            for neighbor in adjacency.get(node, set()):
                if neighbor not in visited:
                    queue.append(neighbor)

    for nid in node_ids:
        if nid not in visited:
            bfs(nid)
            components += 1

    print(f"Connected components: {components}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
