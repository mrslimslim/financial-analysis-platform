"""Pydantic models for the financial knowledge graph."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ────────────────────────────────────────────────────────────────────


class NodeCategory(str, Enum):
    """Category of a graph node."""

    MACRO_INDICATOR = "macro_indicator"
    CURRENCY = "currency"
    BOND = "bond"
    COMMODITY = "commodity"
    STOCK_INDEX = "stock_index"
    SECTOR_ETF = "sector_etf"
    CRYPTO = "crypto"
    GEO_EVENT = "geo_event"


class RelationType(str, Enum):
    """Type of relationship between two nodes."""

    CAUSAL = "causal"
    POSITIVE_CORRELATION = "positive_correlation"
    NEGATIVE_CORRELATION = "negative_correlation"
    LEADING = "leading"
    HEDGE = "hedge"


class Direction(str, Enum):
    """Direction of price / indicator movement."""

    UP = "up"
    DOWN = "down"


# ── Node & Edge ──────────────────────────────────────────────────────────────


class GraphNode(BaseModel):
    """A single node in the financial knowledge graph."""

    id: str = Field(..., description="Unique identifier, e.g. 'fed_funds_rate'")
    name: str = Field(..., description="English display name")
    name_cn: str = Field("", description="Chinese display name")
    category: NodeCategory
    symbol: str = Field("", description="Ticker / symbol used by data providers")
    data_source: str = Field("", description="Primary data source")
    description: str = Field("", description="English description")
    description_cn: str = Field("", description="Chinese description")
    current_price: Optional[float] = Field(None, description="Latest price / value")
    change_pct: Optional[float] = Field(None, description="Latest % change")


class GraphEdge(BaseModel):
    """A directed, weighted edge between two nodes."""

    source: str = Field(..., description="Source node id")
    target: str = Field(..., description="Target node id")
    relation: RelationType
    weight: float = Field(
        ..., ge=-1.0, le=1.0, description="Signed weight: negative means inverse"
    )
    confidence: float = Field(
        1.0, ge=0.0, le=1.0, description="Confidence in the relationship"
    )
    lag_days: int = Field(0, ge=0, description="Typical transmission lag in days")
    description: str = Field("", description="English description of the edge")
    description_cn: str = Field("", description="Chinese description of the edge")


# ── Transmission results ─────────────────────────────────────────────────────


class TransmissionStep(BaseModel):
    """One step in a transmission chain."""

    node_id: str
    impact: float = Field(..., description="Magnitude of the impact (0‑1)")
    direction: Direction
    depth: int = Field(..., ge=0)
    path: list[str] = Field(
        default_factory=list,
        description="Ordered node ids from source to this node",
    )


class TransmissionResult(BaseModel):
    """Full result of a transmission calculation."""

    source_event: str = Field(..., description="Id of the originating node")
    steps: list[TransmissionStep] = Field(default_factory=list)
    chains: list[list[str]] = Field(
        default_factory=list,
        description="Unique chain paths (list of node‑id lists)",
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)
