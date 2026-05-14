"""
Stigmergic Blackboard — Trace definitions.

Traces are the fundamental unit of inter-agent communication in StigmergicSwarm.
They are typed, pheromone-bearing messages that decay over time and reinforce
each other through the spectral propagation layer.

Inspired by:
    Hayes-Roth (1985) "A Blackboard Architecture for Control"
    Dorigo & Stützle (2004) "Ant Colony Optimization"
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


class TraceType(str, Enum):
    """Semantic type of a blackboard trace.

    Inspired by ant chemical dictionaries (40+ unique pheromones in Argentine ants),
    each type triggers distinct agent behaviors and carries different pheromone weights.

    Types:
    - task_offer: posted by orchestrators, triggers bidding (recruitment pheromone)
    - bid: posted by agents in response to task_offers (response signal)
    - finding: substantive result from a specialist agent (food trail pheromone)
    - partial_contribution: useful but incomplete result (weak trail marker)
    - warning: anomaly or risk signal (alarm pheromone)
    - synthesis: cross-cutting theme identified by synthesizer (aggregation signal)
    - audit: guardrail event log entry (colony maintenance)
    - exploration: agent exploring new solution space (scout pheromone)
    - convergence: multiple agents agreeing on solution (trail reinforcement)
    - divergence: conflicting findings requiring resolution (confusion signal)
    """

    TASK_OFFER = "task_offer"
    BID = "bid"
    FINDING = "finding"
    PARTIAL_CONTRIBUTION = "partial_contribution"
    WARNING = "warning"
    SYNTHESIS = "synthesis"
    AUDIT = "audit"
    EXPLORATION = "exploration"
    CONVERGENCE = "convergence"
    DIVERGENCE = "divergence"


# Default pheromone strengths by trace type (initial deposit)
# Inspired by ant chemical dictionaries: each pheromone type has distinct strength
_DEFAULT_PHEROMONE: dict[TraceType, float] = {
    TraceType.TASK_OFFER: 0.5,      # Recruitment signal
    TraceType.BID: 0.3,              # Response signal
    TraceType.FINDING: 0.7,          # Food trail (strong)
    TraceType.PARTIAL_CONTRIBUTION: 0.4,  # Weak trail marker
    TraceType.WARNING: 0.8,          # Alarm pheromone (high priority)
    TraceType.SYNTHESIS: 0.9,        # Aggregation signal (very strong)
    TraceType.AUDIT: 0.2,            # Maintenance (low priority)
    TraceType.EXPLORATION: 0.6,      # Scout pheromone
    TraceType.CONVERGENCE: 0.85,     # Trail reinforcement (collective agreement)
    TraceType.DIVERGENCE: 0.75,      # Confusion signal (needs resolution)
}

# Environmental adaptation factors (inspired by carpenter ants' 30% faster decay in humidity)
# These modulate decay rates based on blackboard "weather conditions"
class EnvironmentCondition(str, Enum):
    """Blackboard environmental conditions that affect pheromone decay."""
    NORMAL = "normal"           # Standard decay rate
    HIGH_ACTIVITY = "high_activity"  # 20% faster decay (many agents active)
    LOW_ACTIVITY = "low_activity"    # 30% slower decay (few agents active)
    CRITICAL = "critical"       # 40% faster decay (urgent tasks, quick evaporation)
    STABLE = "stable"           # 50% slower decay (long-term planning)

# Reinforcement delta when another agent acts on a trace
REINFORCEMENT_DELTA = 0.1
PHEROMONE_FLOOR = 0.05  # Below this, trace evaporates
PHEROMONE_CEILING = 1.0
DEFAULT_TTL_SECONDS = 600  # 10 minutes
DEFAULT_HALF_LIFE_SECONDS = 120.0


class Trace(BaseModel):
    """A typed, pheromone-bearing message on the stigmergic blackboard.

    Inspired by ant communication:
    - Chemical dictionary: Each type triggers distinct behaviors
    - Environmental adaptation: Decay rates adjust to blackboard conditions
    - Dynamic feedback: Reinforcement from collective agent decisions
    - Physical interaction: Direct agent-to-agent acknowledgments

    Pheromone decays exponentially with configurable half-life. Direct
    reinforcement (+0.1, capped at 1.0) occurs when another agent acts on
    this trace. Below threshold (0.05), traces evaporate automatically.

    Attributes:
        id: Unique identifier for this trace.
        type: Semantic type governing how agents interpret and respond.
        content: Arbitrary structured payload (type-specific schema).
        pheromone: Current pheromone strength [0.0, 1.0].
        embedding: Semantic embedding vector (set by spectral layer).
        created_at: UTC timestamp of creation.
        ttl_seconds: Time-to-live in seconds before forced evaporation.
        posted_by: Name of the agent that posted this trace.
        metadata: Extensible key-value store for type-specific metadata.
        half_life_seconds: Pheromone half-life for exponential decay.
        environment: Current environmental condition affecting decay.
        reinforcement_count: Number of times this trace has been reinforced.
        interacting_agents: Set of agents that have acted on this trace.
        _created_epoch: Internal epoch timestamp for decay calculation.
    """

    id: UUID = Field(default_factory=uuid4)
    type: TraceType
    content: dict[str, Any]
    pheromone: float = Field(default=0.5, ge=0.0, le=1.0)
    embedding: list[float] | None = Field(default=None, exclude=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ttl_seconds: int = Field(default=DEFAULT_TTL_SECONDS, gt=0)
    posted_by: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    half_life_seconds: float = Field(default=DEFAULT_HALF_LIFE_SECONDS, gt=0.0)
    environment: str = Field(default="normal")  # EnvironmentCondition
    reinforcement_count: int = Field(default=0)
    interacting_agents: set[str] = Field(default_factory=set)

    # Internal: epoch time at creation for decay math
    _created_epoch: float = 0.0

    model_config = {"arbitrary_types_allowed": True, "use_enum_values": True}

    @model_validator(mode="after")
    def _set_defaults(self) -> "Trace":
        """Apply type-based pheromone defaults and record creation epoch."""
        if self.pheromone == 0.5 and self.type in _DEFAULT_PHEROMONE:
            self.pheromone = _DEFAULT_PHEROMONE[self.type]
        object.__setattr__(self, "_created_epoch", time.monotonic())
        return self

    @field_validator("pheromone")
    @classmethod
    def _clamp_pheromone(cls, v: float) -> float:
        return max(0.0, min(PHEROMONE_CEILING, v))

    # ------------------------------------------------------------------
    # Pheromone lifecycle
    # ------------------------------------------------------------------

    def current_pheromone(self) -> float:
        """Return the current pheromone level after exponential decay.

        Uses the formula: p(t) = p0 * 2^(-t / (half_life * env_factor))
        where t is elapsed seconds since creation and env_factor adjusts
        for environmental conditions (inspired by carpenter ants' 30% faster
        decay in humid conditions).

        Environmental factors:
        - normal: 1.0 (standard decay)
        - high_activity: 0.8 (20% faster decay)
        - low_activity: 1.3 (30% slower decay)
        - critical: 0.6 (40% faster decay)
        - stable: 1.5 (50% slower decay)
        """
        # Environmental adaptation (inspired by ant behavior)
        env_factors = {
            "normal": 1.0,
            "high_activity": 0.8,
            "low_activity": 1.3,
            "critical": 0.6,
            "stable": 1.5,
        }
        env_factor = env_factors.get(self.environment, 1.0)
        
        elapsed = time.monotonic() - self._created_epoch
        adjusted_half_life = self.half_life_seconds * env_factor
        decay_factor = math.pow(2.0, -elapsed / adjusted_half_life)
        return max(0.0, self.pheromone * decay_factor)

    def reinforce(self, delta: float = REINFORCEMENT_DELTA, by: str = "unknown") -> None:
        """Increase pheromone strength (another agent acted on this trace).

        Inspired by ant trail reinforcement: when multiple ants follow the same
        path, the pheromone trail strengthens, creating collective convergence
        on optimal solutions (80% faster than random searching).

        Args:
            delta: Amount to add, capped at PHEROMONE_CEILING.
            by: Name of the reinforcing agent (for physical interaction tracking).
        """
        self.pheromone = min(PHEROMONE_CEILING, self.pheromone + delta)
        self.reinforcement_count += 1
        self.interacting_agents.add(by)
        
        # Dynamic feedback: stronger reinforcement if multiple agents converge
        if self.reinforcement_count >= 3:
            # Collective agreement bonus (swarm intelligence)
            convergence_bonus = min(0.1, 0.02 * self.reinforcement_count)
            self.pheromone = min(PHEROMONE_CEILING, self.pheromone + convergence_bonus)

    def is_evaporated(self) -> bool:
        """Return True if this trace has decayed below the evaporation threshold."""
        return self.current_pheromone() < PHEROMONE_FLOOR

    def is_expired(self) -> bool:
        """Return True if this trace has exceeded its TTL."""
        elapsed = (datetime.now(timezone.utc) - self.created_at).total_seconds()
        return elapsed > self.ttl_seconds

    def is_active(self) -> bool:
        """Return True if this trace is still alive (not evaporated or expired)."""
        return not self.is_evaporated() and not self.is_expired()

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------

    def summary(self) -> dict[str, Any]:
        """Return a compact summary suitable for logging and dashboards."""
        return {
            "id": str(self.id),
            "type": self.type.value,
            "posted_by": self.posted_by,
            "pheromone": round(self.current_pheromone(), 4),
            "active": self.is_active(),
            "content_keys": list(self.content.keys()),
        }

    def __repr__(self) -> str:
        return (
            f"Trace(id={str(self.id)[:8]}…, type={self.type.value}, "
            f"posted_by={self.posted_by!r}, pheromone={self.current_pheromone():.3f})"
        )
