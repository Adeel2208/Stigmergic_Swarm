"""
Contract-Net Protocol — Bid data model.

A Bid is an agent's response to a TaskOffer. It carries the agent's
self-assessed confidence, estimated cost, and estimated latency.

Reference:
    Smith (1980) "The Contract Net Protocol: High-Level Communication
    and Control in a Distributed Problem Solver"
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Bid(BaseModel):
    """An agent's bid in response to a TaskOffer.

    Attributes:
        id: Unique bid identifier.
        agent_name: Name of the bidding agent.
        task_offer_id: UUID of the TaskOffer trace being bid on.
        confidence: Self-assessed confidence [0.0, 1.0].
        estimated_cost: Estimated cost in USD.
        estimated_latency: Estimated execution time in seconds.
        capabilities_offered: Subset of agent capabilities relevant to this task.
        submitted_at: UTC timestamp of bid submission.
        metadata: Extensible key-value store.
    """

    id: UUID = Field(default_factory=uuid4)
    agent_name: str
    task_offer_id: UUID
    confidence: float = Field(ge=0.0, le=1.0)
    estimated_cost: float = Field(ge=0.0)
    estimated_latency: float = Field(ge=0.0)
    capabilities_offered: list[str] = Field(default_factory=list)
    submitted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)

    def score_max_confidence_per_dollar(self) -> float:
        """Score for MaxConfidencePerDollar auction strategy.

        Returns confidence / cost, with a floor to avoid division by zero.
        """
        cost = max(self.estimated_cost, 1e-9)
        return self.confidence / cost

    def score_min_latency(self) -> float:
        """Score for MinLatency auction strategy (lower is better → negate)."""
        return -self.estimated_latency

    def score_max_confidence(self) -> float:
        """Score for MaxConfidence auction strategy."""
        return self.confidence

    def __repr__(self) -> str:
        return (
            f"Bid(agent={self.agent_name!r}, confidence={self.confidence:.2f}, "
            f"cost=${self.estimated_cost:.4f}, latency={self.estimated_latency:.1f}s)"
        )
