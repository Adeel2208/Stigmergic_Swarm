"""
Swarm Intelligence — Dynamic feedback and collective decision-making.

Inspired by ant colonies' ability to converge on optimal solutions 80% faster
than random searching through collective pheromone reinforcement.

This module implements:
1. Convergence detection (multiple agents agreeing on a solution)
2. Path optimization (shortest path to solution via reinforcement)
3. Collective memory (colony-level learning from past decisions)
4. Quorum sensing (threshold-based collective decisions)
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)


class SwarmIntelligence:
    """Tracks collective agent decisions and identifies emergent patterns.

    Inspired by ant swarm intelligence: individual agents leave pheromone trails,
    and the colony collectively converges on optimal solutions through reinforcement.

    Attributes:
        convergence_threshold: Number of agents needed to declare convergence.
        path_memory: Tracks which traces lead to successful outcomes.
        decision_history: Records all collective decisions.
    """

    def __init__(self, convergence_threshold: int = 3) -> None:
        self.convergence_threshold = convergence_threshold
        self.path_memory: dict[UUID, float] = {}  # trace_id → success_score
        self.decision_history: list[dict[str, Any]] = []
        self._convergence_events: list[dict[str, Any]] = []

    def record_decision(
        self,
        trace_id: UUID,
        agents: set[str],
        outcome: str,
        success_score: float = 0.5,
    ) -> None:
        """Record a collective decision made by multiple agents.

        Args:
            trace_id: UUID of the trace that led to this decision.
            agents: Set of agents that participated.
            outcome: Description of the outcome.
            success_score: Quality score [0,1] of the outcome.
        """
        decision = {
            "trace_id": str(trace_id),
            "agents": sorted(agents),
            "agent_count": len(agents),
            "outcome": outcome,
            "success_score": success_score,
        }
        self.decision_history.append(decision)

        # Update path memory (collective learning)
        if trace_id in self.path_memory:
            # Exponential moving average
            self.path_memory[trace_id] = 0.7 * self.path_memory[trace_id] + 0.3 * success_score
        else:
            self.path_memory[trace_id] = success_score

        # Check for convergence
        if len(agents) >= self.convergence_threshold:
            self._convergence_events.append(decision)
            logger.info(
                "swarm_intelligence.convergence",
                trace_id=str(trace_id)[:8],
                agents=len(agents),
                score=success_score,
            )

    def get_optimal_path(self, candidate_traces: list[UUID]) -> UUID | None:
        """Return the trace with highest success score (optimal path).

        Inspired by ants finding the shortest path to food through collective
        reinforcement of successful trails.

        Args:
            candidate_traces: List of trace UUIDs to choose from.

        Returns:
            UUID of the optimal trace, or None if no history available.
        """
        if not candidate_traces:
            return None

        # Filter to traces with history
        scored = [(tid, self.path_memory.get(tid, 0.0)) for tid in candidate_traces]
        if not scored:
            return None

        # Return highest-scoring trace
        optimal = max(scored, key=lambda x: x[1])
        return optimal[0] if optimal[1] > 0.0 else None

    def detect_convergence(self, trace_id: UUID, agents: set[str]) -> bool:
        """Return True if multiple agents have converged on this trace.

        Quorum sensing: collective decision-making based on threshold.

        Args:
            trace_id: UUID of the trace to check.
            agents: Set of agents that have acted on this trace.

        Returns:
            True if convergence threshold is met.
        """
        return len(agents) >= self.convergence_threshold

    def get_convergence_events(self) -> list[dict[str, Any]]:
        """Return all recorded convergence events."""
        return list(self._convergence_events)

    def get_collective_memory(self) -> dict[str, float]:
        """Return the colony's collective memory (path success scores).

        This represents the swarm's learned knowledge about which traces
        lead to successful outcomes.
        """
        return {str(tid)[:8]: score for tid, score in self.path_memory.items()}

    def stats(self) -> dict[str, Any]:
        """Return swarm intelligence statistics."""
        return {
            "total_decisions": len(self.decision_history),
            "convergence_events": len(self._convergence_events),
            "paths_learned": len(self.path_memory),
            "avg_success_score": (
                sum(self.path_memory.values()) / len(self.path_memory)
                if self.path_memory
                else 0.0
            ),
        }

    def __repr__(self) -> str:
        return (
            f"SwarmIntelligence(decisions={len(self.decision_history)}, "
            f"convergence_events={len(self._convergence_events)})"
        )
