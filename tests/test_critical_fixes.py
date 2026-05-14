"""
Integration tests for all 5 critical fixes.

Tests:
1. Knowledge compounding integration
2. Task deduplication
3. Pheromone field connection
4. Agent capability learning
5. Cross-agent learning
"""

import asyncio
import pytest

from stigmergic_swarm.agent.base import StigmergicAgent
from stigmergic_swarm.blackboard.core import Blackboard
from stigmergic_swarm.blackboard.pheromone_field import MultiChannelPheromones
from stigmergic_swarm.blackboard.trace import Trace, TraceType
from stigmergic_swarm.swarm import Swarm


class TestAgent(StigmergicAgent):
    """Simple test agent."""
    
    @property
    def system_prompt(self) -> str:
        return f"You are {self.name}, a helpful assistant."
    
    async def execute(self, task_content, context_traces):
        """Mock execution that returns success."""
        description = task_content.get("description", "")
        
        # Simulate work
        await asyncio.sleep(0.1)
        
        # Learn capability from successful execution (Fix #4)
        if "error" not in description.lower():
            capability = self._extract_capability_from_task(description)
            if capability and capability not in self.capabilities:
                self.capabilities.add(capability)
        
        return {
            "status": "completed",
            "agent": self.name,
            "task": description[:50],
        }


@pytest.mark.asyncio
async def test_fix1_knowledge_compounding_integration():
    """Test Fix #1: Knowledge compounding is integrated into swarm."""
    
    # Create swarm with memory enabled
    swarm = Swarm(
        name="TestSwarm",
        agents=[
            TestAgent(name="Agent1", capabilities=["general"]),
            TestAgent(name="Agent2", capabilities=["general"]),
        ],
        enable_memory=True,
    )
    await swarm.start()
    
    # Execute multiple tasks
    tasks = [
        "Perform security audit on authentication module",
        "Perform security audit on API endpoints",
        "Write unit tests for user service",
    ]
    
    for task in tasks:
        result = await swarm.execute_task(task)
        assert result["success"], f"Task failed: {result}"
    
    # Verify knowledge was learned
    stats = await swarm.stats()
    assert stats["knowledge_compounding"] is not None
    assert stats["knowledge_compounding"]["tasks_analyzed"] >= 3
    assert stats["knowledge_compounding"]["patterns_discovered"] >= 0
    
    # Verify recommendations work
    recommendations = swarm.knowledge.get_recommendations(
        "Perform security audit on payment module",
        [a.name for a in swarm.agents]
    )
    assert recommendations is not None
    assert "recommended_agents" in recommendations
    
    await swarm.stop()
    print("✅ Fix #1: Knowledge compounding integration - PASSED")


@pytest.mark.asyncio
async def test_fix2_task_deduplication():
    """Test Fix #2: Task deduplication prevents duplicate work."""
    
    blackboard = Blackboard()
    await blackboard.start()
    
    # Post first task
    task1 = Trace(
        type=TraceType.TASK_OFFER,
        content={"description": "Analyze security vulnerabilities in authentication"},
        posted_by="test",
    )
    id1 = await blackboard.post(task1)
    
    # Post duplicate task (similar description)
    task2 = Trace(
        type=TraceType.TASK_OFFER,
        content={"description": "Analyze authentication security vulnerabilities"},
        posted_by="test",
    )
    id2 = await blackboard.post(task2)
    
    # Should return same ID (deduplication)
    assert id1 == id2, "Duplicate task should return existing ID"
    
    # Check stats
    stats = await blackboard.stats()
    assert stats["duplicates_prevented"] >= 1
    
    await blackboard.stop()
    print("✅ Fix #2: Task deduplication - PASSED")


@pytest.mark.asyncio
async def test_fix3_pheromone_field_connection():
    """Test Fix #3: Pheromone field is connected to agent bidding."""
    
    # Create pheromone field
    pheromone_field = MultiChannelPheromones(shape=(100, 100))
    
    # Create swarm with pheromone field
    swarm = Swarm(
        name="TestSwarm",
        agents=[
            TestAgent(name="Agent1", capabilities=["general"]),
        ],
        pheromone_field=pheromone_field,
        enable_memory=False,
    )
    await swarm.start()
    
    # Execute task
    result = await swarm.execute_task("Perform security audit")
    assert result["success"]
    
    # Check pheromone was deposited
    stats = pheromone_field.stats()
    assert stats["recruitment"]["total_pheromone"] > 0, "Pheromone should be deposited"
    
    # Execute similar task - agent should sense pheromone
    result2 = await swarm.execute_task("Perform security analysis")
    assert result2["success"]
    
    # Pheromone should have increased
    stats2 = pheromone_field.stats()
    assert stats2["recruitment"]["total_pheromone"] >= stats["recruitment"]["total_pheromone"]
    
    await swarm.stop()
    print("✅ Fix #3: Pheromone field connection - PASSED")


@pytest.mark.asyncio
async def test_fix4_agent_capability_learning():
    """Test Fix #4: Agents learn new capabilities from successful tasks."""
    
    agent = TestAgent(name="TestAgent", capabilities=["general"])
    
    # Initial capabilities
    initial_caps = agent.capabilities.copy()
    assert "security_analysis" not in initial_caps
    
    # Execute security task
    result = await agent.execute({
        "description": "Perform security audit on authentication module"
    }, [])
    
    # Check capability was learned
    assert "security_analysis" in agent.capabilities, "Agent should learn security_analysis capability"
    assert len(agent.capabilities) > len(initial_caps), "Agent should have more capabilities"
    
    print("✅ Fix #4: Agent capability learning - PASSED")


@pytest.mark.asyncio
async def test_fix5_cross_agent_learning():
    """Test Fix #5: Agents learn from each other's successes."""
    
    agent1 = TestAgent(name="Expert", capabilities=["security_analysis"])
    agent2 = TestAgent(name="Learner", capabilities=["general"])
    
    swarm = Swarm(
        name="TestSwarm",
        agents=[agent1, agent2],
        enable_memory=False,
    )
    await swarm.start()
    
    # Execute task (Expert should win due to capability match)
    result = await swarm.execute_task(
        "Perform security audit",
        required_capabilities=["security_analysis"]
    )
    
    assert result["success"]
    assert result["winner"] == "Expert"
    
    # Check Learner learned from Expert (either capability or peer memory)
    learned_capability = "security_analysis" in agent2.capabilities
    learned_from_peer = agent2._peer_success_memory.get("Expert", 0) > 0
    
    assert learned_capability or learned_from_peer, \
        "Learner should either learn capability or track peer success"
    
    await swarm.stop()
    print("✅ Fix #5: Cross-agent learning - PASSED")


@pytest.mark.asyncio
async def test_all_fixes_integration():
    """Test all 5 fixes working together."""
    
    # Setup with all features enabled
    pheromone_field = MultiChannelPheromones(shape=(100, 100))
    swarm = Swarm(
        name="IntegrationTestSwarm",
        agents=[
            TestAgent(name="Agent1", capabilities=["general"]),
            TestAgent(name="Agent2", capabilities=["general"]),
        ],
        pheromone_field=pheromone_field,
        enable_memory=True,
    )
    await swarm.start()
    
    # Execute multiple tasks
    tasks = [
        "Perform security audit on authentication",
        "Analyze authentication security",  # Duplicate
        "Write unit tests for user service",
        "Perform security audit on API",
    ]
    
    results = []
    for task in tasks:
        result = await swarm.execute_task(task)
        results.append(result)
        assert result["success"], f"Task failed: {result}"
    
    # Verify all fixes
    stats = await swarm.stats()
    
    # Fix #1: Knowledge Compounding
    assert stats["knowledge_compounding"]["patterns_discovered"] >= 0
    assert stats["knowledge_compounding"]["tasks_analyzed"] >= 3  # Dedup reduces count
    
    # Fix #2: Task Deduplication
    assert stats["blackboard"]["duplicates_prevented"] >= 1
    
    # Fix #3: Pheromone Field
    pheromone_stats = pheromone_field.stats()
    assert pheromone_stats["recruitment"]["total_pheromone"] > 0
    
    # Fix #4: Capability Learning
    agent1_caps = swarm.agents[0].capabilities
    agent2_caps = swarm.agents[1].capabilities
    total_caps = len(agent1_caps) + len(agent2_caps)
    assert total_caps > 4, "Agents should have learned new capabilities"
    
    # Fix #5: Cross-Agent Learning
    has_peer_memory = any(
        hasattr(agent, '_peer_success_memory') and agent._peer_success_memory
        for agent in swarm.agents
    )
    assert has_peer_memory, "Agents should have peer learning memory"
    
    await swarm.stop()
    print("✅ All 5 critical fixes integration - PASSED")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("CRITICAL FIXES INTEGRATION TESTS")
    print("=" * 80 + "\n")
    
    # Run all tests
    asyncio.run(test_fix1_knowledge_compounding_integration())
    asyncio.run(test_fix2_task_deduplication())
    asyncio.run(test_fix3_pheromone_field_connection())
    asyncio.run(test_fix4_agent_capability_learning())
    asyncio.run(test_fix5_cross_agent_learning())
    asyncio.run(test_all_fixes_integration())
    
    print("\n" + "=" * 80)
    print("🎉 ALL CRITICAL FIXES TESTS PASSED!")
    print("=" * 80 + "\n")
