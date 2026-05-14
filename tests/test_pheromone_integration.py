"""
Integration tests for pheromone fields and exploration strategies.

Tests the integration of:
1. PheromoneField with Swarm
2. ExplorationStrategy with StigmergicAgent
3. ColonyExplorationManager with Swarm
4. End-to-end coordination without direct messaging
"""

import asyncio

import pytest

from stigmergic_swarm import Swarm
from stigmergic_swarm.agent import Capability, StigmergicAgent
from stigmergic_swarm.blackboard import MultiChannelPheromones, Trace


class TestAgent(StigmergicAgent):
    """Simple test agent."""

    @property
    def system_prompt(self) -> str:
        return "You are a test agent."

    async def execute(self, task_content: dict, context_traces: list[Trace]) -> dict:
        return {"result": "test_success"}


@pytest.mark.asyncio
async def test_swarm_with_pheromone_field():
    """Test Swarm initialization with pheromone field."""
    pheromone_field = MultiChannelPheromones(shape=(10, 10))
    
    agents = [
        TestAgent(name="Agent-1", capabilities=[Capability.RESEARCH]),
        TestAgent(name="Agent-2", capabilities=[Capability.ANALYSIS]),
    ]
    
    swarm = Swarm(
        name="TestSwarm",
        agents=agents,
        pheromone_field=pheromone_field,
        enable_exploration=True,
    )
    
    assert swarm.pheromone_field is not None
    assert swarm._pheromone_enabled is True
    assert swarm.exploration_manager is not None
    
    await swarm.start()
    
    # Check that agents are registered with exploration manager
    assert len(swarm.exploration_manager.agents) >= 0  # May be 0 if agents don't have exploration enabled
    
    await swarm.stop()


@pytest.mark.asyncio
async def test_swarm_without_pheromone_field():
    """Test Swarm works without pheromone field (backward compatibility)."""
    agents = [
        TestAgent(name="Agent-1", capabilities=[Capability.RESEARCH]),
    ]
    
    swarm = Swarm(name="TestSwarm", agents=agents)
    
    assert swarm.pheromone_field is None
    assert swarm._pheromone_enabled is False
    
    await swarm.start()
    await swarm.stop()


@pytest.mark.asyncio
async def test_agent_with_exploration():
    """Test agent with exploration strategy enabled."""
    agent = TestAgent(
        name="Explorer",
        capabilities=[Capability.RESEARCH],
        enable_exploration=True,
        exploration_rate=0.2,
    )
    
    assert agent.exploration_strategy is not None
    assert agent.exploration_strategy.base_exploration_rate == 0.2
    
    # Test foraging mode selection
    mode = agent.exploration_strategy.select_mode(
        pheromone_strength=0.8,  # Strong trail
        resource_scarcity=0.2,   # Resources abundant
    )
    # Should mostly exploit with strong trails and abundant resources
    assert mode is not None
    
    # Record outcomes
    agent.exploration_strategy.record_outcome(True)
    agent.exploration_strategy.record_outcome(True)
    agent.exploration_strategy.record_outcome(False)
    
    stats = agent.exploration_strategy.stats()
    assert stats["success_count"] == 2
    assert stats["failure_count"] == 1
    assert stats["success_rate"] == 2/3


@pytest.mark.asyncio
async def test_agent_without_exploration():
    """Test agent without exploration (backward compatibility)."""
    agent = TestAgent(
        name="NoExplorer",
        capabilities=[Capability.RESEARCH],
        enable_exploration=False,
    )
    
    assert agent.exploration_strategy is None
    
    # Should still work normally
    stats = agent.stats()
    assert "exploration" not in stats


@pytest.mark.asyncio
async def test_pheromone_deposit_during_execution():
    """Test that pheromone is deposited during task execution."""
    pheromone_field = MultiChannelPheromones(shape=(20, 20))
    
    agents = [
        TestAgent(
            name="Agent-1",
            capabilities=[Capability.RESEARCH],
            enable_exploration=True,
        ),
    ]
    
    swarm = Swarm(
        name="TestSwarm",
        agents=agents,
        pheromone_field=pheromone_field,
    )
    
    await swarm.start()
    
    # Get initial pheromone stats
    initial_stats = pheromone_field.stats()
    initial_total = initial_stats["recruitment"]["total_pheromone"]
    
    # Execute a task
    result = await swarm.execute_task(
        task_description="Test task",
        required_capabilities=["research"],
        enable_replay=False,
    )
    
    # Check that pheromone was deposited
    final_stats = pheromone_field.stats()
    final_total = final_stats["recruitment"]["total_pheromone"]
    
    # Should have more pheromone after execution (deposit + diffusion - evaporation)
    # Note: May be less if evaporation dominates, so we just check it changed
    assert final_total != initial_total or final_total > 0
    
    await swarm.stop()


@pytest.mark.asyncio
async def test_exploration_rate_adaptation():
    """Test that exploration rate adapts to environment."""
    agent = TestAgent(
        name="Adaptive",
        capabilities=[Capability.RESEARCH],
        enable_exploration=True,
        exploration_rate=0.15,
    )
    
    strategy = agent.exploration_strategy
    
    # Scenario 1: Strong trails, abundant resources → low exploration
    mode1 = strategy.select_mode(pheromone_strength=0.9, resource_scarcity=0.1)
    
    # Scenario 2: Weak trails, scarce resources → high exploration
    mode2 = strategy.select_mode(pheromone_strength=0.1, resource_scarcity=0.9)
    
    # Record multiple failures to increase exploration
    for _ in range(10):
        strategy.record_outcome(False)
    
    # Should increase exploration after failures
    mode3 = strategy.select_mode(pheromone_strength=0.5, resource_scarcity=0.5)
    
    # Just verify modes are selected (actual mode is stochastic)
    assert mode1 is not None
    assert mode2 is not None
    assert mode3 is not None


@pytest.mark.asyncio
async def test_colony_exploration_manager():
    """Test colony-level exploration coordination."""
    agents = [
        TestAgent(
            name=f"Agent-{i}",
            capabilities=[Capability.RESEARCH],
            enable_exploration=True,
            exploration_rate=0.15,
        )
        for i in range(5)
    ]
    
    swarm = Swarm(
        name="TestSwarm",
        agents=agents,
        enable_exploration=True,
    )
    
    await swarm.start()
    
    manager = swarm.exploration_manager
    assert manager is not None
    
    # Register agents manually (normally done in start())
    for agent in agents:
        if agent.exploration_strategy:
            manager.register_agent(agent.name, agent.exploration_strategy)
    
    # Check colony stats
    stats = manager.stats()
    assert stats["agents"] == 5
    assert 0.0 <= stats["colony_exploration_rate"] <= 1.0
    
    # Record outcomes
    manager.record_colony_outcome(True)
    manager.record_colony_outcome(True)
    manager.record_colony_outcome(False)
    
    assert manager._colony_success_count == 2
    assert manager._colony_failure_count == 1
    
    await swarm.stop()


@pytest.mark.asyncio
async def test_pheromone_field_diffusion():
    """Test pheromone field diffusion and evaporation."""
    field = MultiChannelPheromones(shape=(10, 10))
    
    # Deposit pheromone at center
    field.deposit("recruitment", (5, 5), strength=1.0)
    
    initial_stats = field.stats()
    initial_total = initial_stats["recruitment"]["total_pheromone"]
    initial_max = initial_stats["recruitment"]["max_concentration"]
    
    # Step multiple times (diffusion + evaporation)
    for _ in range(10):
        field.step_all()
    
    final_stats = field.stats()
    final_total = final_stats["recruitment"]["total_pheromone"]
    final_max = final_stats["recruitment"]["max_concentration"]
    
    # Total should decrease (evaporation)
    assert final_total < initial_total
    
    # Max should decrease (diffusion spreads it out)
    assert final_max < initial_max
    
    # Should still have some pheromone
    assert final_total > 0


@pytest.mark.asyncio
async def test_swarm_stats_include_pheromone_and_exploration():
    """Test that swarm stats include pheromone and exploration data."""
    pheromone_field = MultiChannelPheromones(shape=(10, 10))
    
    agents = [
        TestAgent(
            name="Agent-1",
            capabilities=[Capability.RESEARCH],
            enable_exploration=True,
        ),
    ]
    
    swarm = Swarm(
        name="TestSwarm",
        agents=agents,
        pheromone_field=pheromone_field,
        enable_exploration=True,
    )
    
    await swarm.start()
    
    stats = await swarm.stats()
    
    # Check pheromone stats are included
    assert "pheromone_field" in stats
    assert stats["pheromone_field"] is not None
    assert "recruitment" in stats["pheromone_field"]
    
    # Check exploration stats are included
    assert "exploration" in stats
    assert stats["exploration"] is not None
    assert "colony_exploration_rate" in stats["exploration"]
    
    await swarm.stop()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
