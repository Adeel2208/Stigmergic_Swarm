"""
Counterfactual Replay — Timeline Differ.

The Differ compares two Timelines (original vs. perturbed) and produces a
structured diff showing:
    - Which traces diverged
    - Cost delta
    - Quality delta (auto-rated by judge agent)
    - Latency delta
"""

from __future__ import annotations

import logging
from typing import Any

import structlog

from .timeline import Timeline

logger = structlog.get_logger(__name__)


class TimelineDiff:
    """Structured diff between two timelines.

    Attributes:
        original: Original timeline.
        perturbed: Perturbed timeline.
        divergence_step: First step where timelines diverge.
        cost_delta: Difference in estimated cost (USD).
        quality_delta: Difference in quality score (auto-rated).
        latency_delta: Difference in execution time (seconds).
        trace_diffs: List of trace-level differences.
    """

    def __init__(
        self,
        original: Timeline,
        perturbed: Timeline,
        divergence_step: int | None = None,
        cost_delta: float = 0.0,
        quality_delta: float = 0.0,
        latency_delta: float = 0.0,
        trace_diffs: list[dict[str, Any]] | None = None,
    ) -> None:
        self.original = original
        self.perturbed = perturbed
        self.divergence_step = divergence_step
        self.cost_delta = cost_delta
        self.quality_delta = quality_delta
        self.latency_delta = latency_delta
        self.trace_diffs = trace_diffs or []

    def summary(self) -> dict[str, Any]:
        """Return a compact summary of the diff."""
        return {
            "divergence_step": self.divergence_step,
            "cost_delta_usd": round(self.cost_delta, 4),
            "quality_delta": round(self.quality_delta, 3),
            "latency_delta_sec": round(self.latency_delta, 2),
            "trace_diffs": len(self.trace_diffs),
        }

    def __repr__(self) -> str:
        return (
            f"TimelineDiff(divergence={self.divergence_step}, "
            f"Δcost=${self.cost_delta:.4f}, Δquality={self.quality_delta:.2f}, "
            f"Δlatency={self.latency_delta:.1f}s)"
        )


class Differ:
    """Compares two timelines and produces a structured diff.

    The Differ:
    1. Identifies the first divergence point.
    2. Computes cost delta (from routing logs).
    3. Computes quality delta (auto-rated by judge agent).
    4. Computes latency delta (from checkpoint timestamps).
    5. Identifies which traces diverged.

    Attributes:
        judge_agent: Optional agent for auto-rating quality.
    """

    def __init__(self, judge_agent: Any | None = None) -> None:
        self.judge_agent = judge_agent

    async def compare(self, original: Timeline, perturbed: Timeline) -> TimelineDiff:
        """Compare two timelines and return a structured diff.

        Args:
            original: Original timeline.
            perturbed: Perturbed timeline.

        Returns:
            TimelineDiff with all computed deltas.
        """
        logger.info(
            "differ.compare",
            original_steps=len(original),
            perturbed_steps=len(perturbed),
        )

        # Step 1: Find divergence point
        divergence_step = self._find_divergence(original, perturbed)

        # Step 2: Compute cost delta
        cost_delta = self._compute_cost_delta(original, perturbed)

        # Step 3: Compute quality delta
        quality_delta = await self._compute_quality_delta(original, perturbed)

        # Step 4: Compute latency delta
        latency_delta = self._compute_latency_delta(original, perturbed)

        # Step 5: Identify trace diffs
        trace_diffs = self._compute_trace_diffs(original, perturbed)

        diff = TimelineDiff(
            original=original,
            perturbed=perturbed,
            divergence_step=divergence_step,
            cost_delta=cost_delta,
            quality_delta=quality_delta,
            latency_delta=latency_delta,
            trace_diffs=trace_diffs,
        )

        logger.info("differ.complete", summary=diff.summary())
        return diff

    def _find_divergence(self, original: Timeline, perturbed: Timeline) -> int | None:
        """Find the first step where timelines diverge."""
        min_len = min(len(original), len(perturbed))
        for i in range(min_len):
            orig_cp = original.get_checkpoint(i)
            pert_cp = perturbed.get_checkpoint(i)
            if orig_cp is None or pert_cp is None:
                return i
            # Compare checkpoint metadata
            if orig_cp.metadata.get("perturbed", False) != pert_cp.metadata.get("perturbed", False):
                return i
        return None

    def _compute_cost_delta(self, original: Timeline, perturbed: Timeline) -> float:
        """Compute cost difference between timelines."""
        # In full implementation, would sum routing costs from checkpoint metadata
        return 0.0

    async def _compute_quality_delta(self, original: Timeline, perturbed: Timeline) -> float:
        """Compute quality difference using judge agent."""
        if self.judge_agent is None:
            return 0.0

        # In full implementation, would:
        # 1. Extract final outputs from both timelines
        # 2. Ask judge agent to rate both on a scale
        # 3. Return the difference
        return 0.0

    def _compute_latency_delta(self, original: Timeline, perturbed: Timeline) -> float:
        """Compute latency difference between timelines."""
        if not original.checkpoints or not perturbed.checkpoints:
            return 0.0

        orig_start = original.checkpoints[0].timestamp
        orig_end = original.checkpoints[-1].timestamp
        orig_latency = (orig_end - orig_start).total_seconds()

        pert_start = perturbed.checkpoints[0].timestamp
        pert_end = perturbed.checkpoints[-1].timestamp
        pert_latency = (pert_end - pert_start).total_seconds()

        return pert_latency - orig_latency

    def _compute_trace_diffs(self, original: Timeline, perturbed: Timeline) -> list[dict[str, Any]]:
        """Identify which traces diverged between timelines."""
        # In full implementation, would compare blackboard snapshots
        return []

    def __repr__(self) -> str:
        return f"Differ(judge={'yes' if self.judge_agent else 'no'})"
