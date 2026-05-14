"""
Cost-Aware Tiered Routing for Gemini models.

Routes tasks to Flash / Pro / Ultra tiers based on complexity classification.
Tracks budget and enforces caps with graceful fallback to lower tiers.

Model tiers (as of May 2026 — verify current names via Google AI Studio):
    - Flash: gemini-2.0-flash (fast, cheap, simple tasks)
    - Pro: gemini-2.0-pro (balanced, moderate complexity)
    - Ultra: gemini-2.0-ultra (expensive, critical/complex tasks)
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class ModelTier(str, Enum):
    """Gemini model tiers for cost-aware routing."""

    FLASH = "gemini-2.0-flash"
    PRO = "gemini-2.0-pro"
    ULTRA = "gemini-2.0-ultra"


class TaskComplexity(str, Enum):
    """Task complexity classification for routing."""

    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    CRITICAL = "critical"


# Default routing map: complexity → tier
_DEFAULT_ROUTING: dict[TaskComplexity, ModelTier] = {
    TaskComplexity.SIMPLE: ModelTier.FLASH,
    TaskComplexity.MODERATE: ModelTier.PRO,
    TaskComplexity.COMPLEX: ModelTier.PRO,
    TaskComplexity.CRITICAL: ModelTier.ULTRA,
}

# Approximate cost per 1M tokens (input + output averaged, USD)
_TIER_COSTS: dict[ModelTier, float] = {
    ModelTier.FLASH: 0.10,
    ModelTier.PRO: 1.25,
    ModelTier.ULTRA: 10.0,
}


class TieredRouter:
    """Cost-aware router for Gemini model tiers.

    The router:
    1. Classifies task complexity using a triage agent (always Flash).
    2. Maps complexity to a model tier via configurable policy.
    3. Tracks running spend and refuses escalation past budget threshold.
    4. Logs every routing decision with rationale for demo storytelling.

    Attributes:
        budget_usd: Maximum spend in USD (None = unlimited).
        routing_policy: Complexity → ModelTier mapping.
        triage_agent: Agent that classifies task complexity (always uses Flash).
        _spent_usd: Running total of estimated spend.
        _routing_log: Structured log of all routing decisions.
    """

    def __init__(
        self,
        budget_usd: float | None = None,
        routing_policy: dict[TaskComplexity, ModelTier] | None = None,
        triage_agent: Any | None = None,
    ) -> None:
        self.budget_usd = budget_usd
        self.routing_policy = routing_policy or _DEFAULT_ROUTING.copy()
        self.triage_agent = triage_agent
        self._spent_usd: float = 0.0
        self._routing_log: list[dict[str, Any]] = []

    async def route(self, task: dict[str, Any]) -> tuple[ModelTier, str]:
        """Route a task to the appropriate model tier.

        Args:
            task: Task payload (must include 'description' or 'content').

        Returns:
            (ModelTier, rationale) tuple. Rationale explains the routing decision.
        """
        # Step 1: Classify complexity
        complexity = await self._classify_complexity(task)

        # Step 2: Map to tier
        tier = self.routing_policy.get(complexity, ModelTier.FLASH)

        # Step 3: Budget check
        if self.budget_usd is not None and self._spent_usd >= self.budget_usd:
            # Budget exceeded — fallback to Flash
            original_tier = tier
            tier = ModelTier.FLASH
            rationale = (
                f"Budget exceeded (${self._spent_usd:.2f} / ${self.budget_usd:.2f}). "
                f"Downgraded from {original_tier.value} to {tier.value}."
            )
            logger.warning("router.budget_exceeded", spent=self._spent_usd, budget=self.budget_usd)
        else:
            rationale = f"Complexity={complexity.value} → {tier.value}"

        # Step 4: Log decision
        self._routing_log.append({
            "task_id": task.get("id", "unknown"),
            "complexity": complexity.value,
            "tier": tier.value,
            "rationale": rationale,
            "spent_usd": self._spent_usd,
        })

        logger.info(
            "router.route",
            complexity=complexity.value,
            tier=tier.value,
            spent=round(self._spent_usd, 4),
        )
        return tier, rationale

    async def _classify_complexity(self, task: dict[str, Any]) -> TaskComplexity:
        """Classify task complexity using the triage agent (always Flash).

        If no triage agent is configured, uses heuristic classification.
        """
        if self.triage_agent is not None:
            # Use triage agent (always Flash model)
            try:
                result = await self.triage_agent.execute(task, context_traces=[])
                complexity_str = result.get("complexity", "moderate").lower()
                return TaskComplexity(complexity_str)
            except Exception as exc:
                logger.error("router.triage_error", error=str(exc))
                return TaskComplexity.MODERATE

        # Fallback: heuristic classification
        return self._heuristic_classify(task)

    def _heuristic_classify(self, task: dict[str, Any]) -> TaskComplexity:
        """Heuristic complexity classification based on task content.

        Rules:
            - CRITICAL: task contains 'critical', 'security', 'production'
            - COMPLEX: task contains 'refactor', 'architecture', 'design'
            - SIMPLE: task contains 'lint', 'format', 'typo'
            - MODERATE: default
        """
        content = str(task.get("description", "")) + str(task.get("content", ""))
        content_lower = content.lower()

        if any(kw in content_lower for kw in ["critical", "security", "production", "deploy"]):
            return TaskComplexity.CRITICAL
        if any(kw in content_lower for kw in ["refactor", "architecture", "design", "complex"]):
            return TaskComplexity.COMPLEX
        if any(kw in content_lower for kw in ["lint", "format", "typo", "simple", "quick"]):
            return TaskComplexity.SIMPLE
        return TaskComplexity.MODERATE

    def record_spend(self, tier: ModelTier, tokens: int) -> None:
        """Record estimated spend for a completed task.

        Args:
            tier: Model tier used.
            tokens: Approximate token count (input + output).
        """
        cost_per_million = _TIER_COSTS.get(tier, 1.0)
        cost = (tokens / 1_000_000) * cost_per_million
        self._spent_usd += cost
        logger.debug("router.spend", tier=tier.value, tokens=tokens, cost=round(cost, 6))

    def get_routing_log(self) -> list[dict[str, Any]]:
        """Return the full routing decision log."""
        return list(self._routing_log)

    def stats(self) -> dict[str, Any]:
        """Return router statistics."""
        return {
            "spent_usd": round(self._spent_usd, 4),
            "budget_usd": self.budget_usd,
            "routing_decisions": len(self._routing_log),
            "budget_remaining": (
                round(self.budget_usd - self._spent_usd, 4) if self.budget_usd else None
            ),
        }

    def __repr__(self) -> str:
        return (
            f"TieredRouter(spent=${self._spent_usd:.2f}, "
            f"budget=${self.budget_usd if self.budget_usd else '∞'}, "
            f"decisions={len(self._routing_log)})"
        )
