"""
Tests for the Stigmergic Blackboard.

Run with: pytest tests/test_blackboard.py
"""

import asyncio
import pytest
from uuid import uuid4

from stigmergic_swarm.blackboard.core import Blackboard
from stigmergic_swarm.blackboard.trace import Trace, TraceType, PHEROMONE_FLOOR


@pytest.mark.asyncio
async def test_blackboard_post_and_get():
    """Test posting and retrieving traces."""
    bb = Blackboard()
    await bb.start()

    trace = Trace(
        type=TraceType.FINDING,
        content={"result": "test finding"},
        posted_by="TestAgent",
    )

    trace_id = await bb.post(trace)
    assert trace_id == trace.id

    retrieved = await bb.get(trace_id)
    assert retrieved is not None
    assert retrieved.id == trace_id
    assert retrieved.content["result"] == "test finding"

    await bb.stop()


@pytest.mark.asyncio
async def test_blackboard_find_by_type():
    """Test querying traces by type."""
    bb = Blackboard()
    await bb.start()

    # Post multiple traces of different types
    finding1 = Trace(type=TraceType.FINDING, content={"id": 1}, posted_by="Agent1")
    finding2 = Trace(type=TraceType.FINDING, content={"id": 2}, posted_by="Agent2")
    warning = Trace(type=TraceType.WARNING, content={"msg": "test"}, posted_by="Agent3")

    await bb.post(finding1)
    await bb.post(finding2)
    await bb.post(warning)

    # Query by type
    findings = await bb.find_by_type(TraceType.FINDING)
    assert len(findings) == 2
    assert all(t.type == TraceType.FINDING for t in findings)

    warnings = await bb.find_by_type(TraceType.WARNING)
    assert len(warnings) == 1
    assert warnings[0].content["msg"] == "test"

    await bb.stop()


@pytest.mark.asyncio
async def test_blackboard_reinforce():
    """Test pheromone reinforcement."""
    bb = Blackboard()
    await bb.start()

    trace = Trace(
        type=TraceType.FINDING,
        content={"result": "test"},
        posted_by="Agent1",
        pheromone=0.5,
    )

    trace_id = await bb.post(trace)
    initial_pheromone = trace.current_pheromone()

    # Reinforce
    success = await bb.reinforce(trace_id, delta=0.2, by="Agent2")
    assert success is True

    # Check pheromone increased
    retrieved = await bb.get(trace_id)
    assert retrieved is not None
    assert retrieved.pheromone > initial_pheromone

    await bb.stop()


@pytest.mark.asyncio
async def test_blackboard_eviction():
    """Test manual eviction."""
    bb = Blackboard()
    await bb.start()

    trace = Trace(type=TraceType.FINDING, content={}, posted_by="Agent1")
    trace_id = await bb.post(trace)

    # Evict
    success = await bb.evict(trace_id)
    assert success is True

    # Verify removed
    retrieved = await bb.get(trace_id)
    assert retrieved is None

    await bb.stop()


@pytest.mark.asyncio
async def test_blackboard_find_hottest():
    """Test finding hottest traces."""
    bb = Blackboard()
    await bb.start()

    # Post traces with different pheromone levels
    trace1 = Trace(type=TraceType.FINDING, content={"id": 1}, posted_by="A1", pheromone=0.3)
    trace2 = Trace(type=TraceType.FINDING, content={"id": 2}, posted_by="A2", pheromone=0.9)
    trace3 = Trace(type=TraceType.FINDING, content={"id": 3}, posted_by="A3", pheromone=0.6)

    await bb.post(trace1)
    await bb.post(trace2)
    await bb.post(trace3)

    # Find hottest
    hottest = await bb.find_hottest(n=2)
    assert len(hottest) == 2
    assert hottest[0].content["id"] == 2  # Highest pheromone
    assert hottest[1].content["id"] == 3  # Second highest

    await bb.stop()


@pytest.mark.asyncio
async def test_blackboard_stats():
    """Test statistics collection."""
    bb = Blackboard()
    await bb.start()

    # Post some traces
    for i in range(5):
        trace = Trace(type=TraceType.FINDING, content={"id": i}, posted_by=f"Agent{i}")
        await bb.post(trace)

    stats = await bb.stats()
    assert stats["total_traces"] == 5
    assert stats["active_traces"] == 5
    assert TraceType.FINDING.value in stats["by_type"]

    await bb.stop()


@pytest.mark.asyncio
async def test_trace_pheromone_decay():
    """Test that pheromone decays over time."""
    trace = Trace(
        type=TraceType.FINDING,
        content={},
        posted_by="Agent1",
        pheromone=1.0,
        half_life_seconds=0.1,  # Very short half-life for testing
    )

    initial = trace.current_pheromone()
    assert initial == 1.0

    # Wait for decay
    await asyncio.sleep(0.2)  # 2 half-lives

    decayed = trace.current_pheromone()
    assert decayed < initial
    assert decayed < 0.3  # Should be ~0.25 after 2 half-lives


@pytest.mark.asyncio
async def test_trace_evaporation():
    """Test that traces evaporate below threshold."""
    trace = Trace(
        type=TraceType.FINDING,
        content={},
        posted_by="Agent1",
        pheromone=PHEROMONE_FLOOR + 0.01,  # Just above threshold
        half_life_seconds=0.1,
    )

    assert trace.is_active() is True

    # Wait for decay below threshold
    await asyncio.sleep(0.5)

    assert trace.is_evaporated() is True
    assert trace.is_active() is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
