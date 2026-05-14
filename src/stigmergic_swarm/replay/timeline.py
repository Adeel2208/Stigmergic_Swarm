"""
Counterfactual Replay — Timeline and Checkpoint data models.

The Timeline is an append-only log of Checkpoints. Each Checkpoint captures
full swarm state at a decision point (task post, bid award, routing decision,
policy evaluation, etc.).

This is NOVEL mechanism #2 — the first counterfactual debugger for multi-agent
LLM systems.
"""

from __future__ import annotations

import copy
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class CheckpointType(str, Enum):
    """Type of decision point captured in a checkpoint."""

    TASK_POST = "task_post"
    BID_AWARD = "bid_award"
    TOOL_CALL = "tool_call"
    ROUTING_DECISION = "routing_decision"
    POLICY_EVALUATION = "policy_evaluation"
    CONSENSUS_AGGREGATION = "consensus_aggregation"


@dataclass
class Checkpoint:
    """A snapshot of swarm state at a decision point.

    Checkpoints are immutable once created. They capture:
    - Full blackboard snapshot (all active traces)
    - RNG state (for deterministic replay where possible)
    - Model temperatures (recorded for reproducibility)
    - Routing decisions
    - In-flight tool calls
    - Policy evaluation results

    Attributes:
        id: Unique checkpoint identifier.
        run_id: UUID of the parent run.
        step: Sequential step number within the run.
        type: Type of decision point.
        timestamp: UTC timestamp of checkpoint creation.
        blackboard_snapshot: Serialized blackboard state.
        rng_state: Python random module state.
        model_temps: Model name → temperature mapping.
        routing_decisions: List of routing decisions made at this step.
        tool_calls: List of tool calls in flight at this step.
        policy_evals: List of policy evaluation results.
        metadata: Extensible key-value store.
    """

    id: UUID = field(default_factory=uuid4)
    run_id: UUID = field(default_factory=uuid4)
    step: int = 0
    type: CheckpointType = CheckpointType.TASK_POST
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    blackboard_snapshot: dict[str, Any] = field(default_factory=dict)
    rng_state: Any = None
    model_temps: dict[str, float] = field(default_factory=dict)
    routing_decisions: list[dict[str, Any]] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    policy_evals: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def clone(self) -> "Checkpoint":
        """Return a deep copy of this checkpoint."""
        return copy.deepcopy(self)

    def summary(self) -> dict[str, Any]:
        """Return a compact summary for logging."""
        return {
            "id": str(self.id)[:8],
            "run_id": str(self.run_id)[:8],
            "step": self.step,
            "type": self.type.value,
            "timestamp": self.timestamp.isoformat(),
            "traces": len(self.blackboard_snapshot.get("traces", [])),
        }


class Timeline(BaseModel):
    """Append-only log of checkpoints for a single run.

    The Timeline enables counterfactual replay: rewind to step N, perturb one
    variable, and deterministically replay forward to compare outcomes.

    Attributes:
        run_id: Unique identifier for this run.
        checkpoints: Ordered list of checkpoints.
        metadata: Run-level metadata (task description, agents, etc.).
    """

    run_id: UUID = Field(default_factory=uuid4)
    checkpoints: list[Checkpoint] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def append(self, checkpoint: Checkpoint) -> None:
        """Append a checkpoint to the timeline.

        Args:
            checkpoint: The checkpoint to append.
        """
        checkpoint.run_id = self.run_id
        checkpoint.step = len(self.checkpoints)
        self.checkpoints.append(checkpoint)

    def get_checkpoint(self, step: int) -> Checkpoint | None:
        """Retrieve a checkpoint by step number.

        Args:
            step: Step number (0-indexed).

        Returns:
            Checkpoint at the given step, or None if out of range.
        """
        if 0 <= step < len(self.checkpoints):
            return self.checkpoints[step]
        return None

    def get_latest(self) -> Checkpoint | None:
        """Return the most recent checkpoint."""
        return self.checkpoints[-1] if self.checkpoints else None

    def summary(self) -> dict[str, Any]:
        """Return a compact summary of the timeline."""
        return {
            "run_id": str(self.run_id)[:8],
            "steps": len(self.checkpoints),
            "types": [c.type.value for c in self.checkpoints],
        }

    def __len__(self) -> int:
        return len(self.checkpoints)

    def __repr__(self) -> str:
        return f"Timeline(run_id={str(self.run_id)[:8]}…, steps={len(self.checkpoints)})"
