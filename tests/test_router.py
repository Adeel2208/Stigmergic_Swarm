"""
Tests for the TieredRouter.

Run with: pytest tests/test_router.py
"""

import pytest

from stigmergic_swarm.routing.tiered_router import ModelTier, TaskComplexity, TieredRouter


@pytest.mark.asyncio
async def test_router_heuristic_classification():
    """Test heuristic task complexity classification."""
    router = TieredRouter()

    # Critical task
    critical_task = {"description": "Fix critical security vulnerability in production"}
    complexity = router._heuristic_classify(critical_task)
    assert complexity == TaskComplexity.CRITICAL

    # Complex task
    complex_task = {"description": "Refactor the entire authentication architecture"}
    complexity = router._heuristic_classify(complex_task)
    assert complexity == TaskComplexity.COMPLEX

    # Simple task
    simple_task = {"description": "Fix typo in README"}
    complexity = router._heuristic_classify(simple_task)
    assert complexity == TaskComplexity.SIMPLE

    # Moderate task (default)
    moderate_task = {"description": "Add logging to user service"}
    complexity = router._heuristic_classify(moderate_task)
    assert complexity == TaskComplexity.MODERATE


@pytest.mark.asyncio
async def test_router_routing_decision():
    """Test routing decision based on complexity."""
    router = TieredRouter()

    # Simple → Flash
    simple_task = {"description": "lint the code", "id": "task-1"}
    tier, rationale = await router.route(simple_task)
    assert tier == ModelTier.FLASH
    assert "simple" in rationale.lower()

    # Complex → Pro
    complex_task = {"description": "refactor authentication system", "id": "task-2"}
    tier, rationale = await router.route(complex_task)
    assert tier == ModelTier.PRO
    assert "complex" in rationale.lower()

    # Critical → Ultra
    critical_task = {"description": "fix critical security issue", "id": "task-3"}
    tier, rationale = await router.route(critical_task)
    assert tier == ModelTier.ULTRA
    assert "critical" in rationale.lower()


@pytest.mark.asyncio
async def test_router_budget_enforcement():
    """Test budget cap enforcement."""
    router = TieredRouter(budget_usd=0.01)  # Very low budget

    # First task should work
    task1 = {"description": "simple task", "id": "task-1"}
    tier1, _ = await router.route(task1)

    # Simulate spending
    router._spent_usd = 0.02  # Exceed budget

    # Next task should fallback to Flash
    task2 = {"description": "critical security issue", "id": "task-2"}
    tier2, rationale2 = await router.route(task2)

    assert tier2 == ModelTier.FLASH
    assert "budget exceeded" in rationale2.lower()


@pytest.mark.asyncio
async def test_router_spend_tracking():
    """Test spend tracking."""
    router = TieredRouter()

    initial_spend = router._spent_usd

    # Record some spend
    router.record_spend(ModelTier.FLASH, 10000)  # 10K tokens
    router.record_spend(ModelTier.PRO, 5000)  # 5K tokens

    assert router._spent_usd > initial_spend

    # Check stats
    stats = router.stats()
    assert stats["spent_usd"] > 0
    assert stats["routing_decisions"] >= 0


@pytest.mark.asyncio
async def test_router_custom_policy():
    """Test custom routing policy."""
    custom_policy = {
        TaskComplexity.SIMPLE: ModelTier.FLASH,
        TaskComplexity.MODERATE: ModelTier.FLASH,  # Use Flash for moderate too
        TaskComplexity.COMPLEX: ModelTier.PRO,
        TaskComplexity.CRITICAL: ModelTier.PRO,  # Use Pro for critical (not Ultra)
    }

    router = TieredRouter(routing_policy=custom_policy)

    # Critical task should route to Pro (not Ultra)
    critical_task = {"description": "critical security issue", "id": "task-1"}
    tier, _ = await router.route(critical_task)
    assert tier == ModelTier.PRO


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
