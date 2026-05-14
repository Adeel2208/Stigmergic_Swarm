"""
Pheromone Field & Exploration Demo

Demonstrates the advanced decentralized coordination features:
1. Multi-channel pheromone fields with continuous spatial gradients
2. Adaptive exploration-exploitation balance
3. Colony-level coordination without direct agent messaging

This example shows how agents use pheromone trails to coordinate
foraging behavior, similar to ant colonies.
"""

import asyncio
import logging

from stigmergic_swarm import Swarm
from stigmergic_swarm.agent import Capability, StigmergicAgent
from stigmergic_swarm.blackboard import MultiChannelPheromones, Trace

# Configure logging
logging.basicConfig(level=logging.INFO)


class ForagerAgent(StigmergicAgent):
    """Agent that forages for resources using pheromone trails."""

    @property
    def system_prompt(self) -> str:
        return """You are a forager agent in a swarm.
        
Your role is to search for resources (information, solutions) and
leave pheromone trails for other agents to follow. You balance
exploration (searching new areas) with exploitation (following
known good trails).

When you find valuable information, you reinforce the trail.
When trails are weak, you explore new areas."""

    async def execute(self, task_content: dict, context_traces: list[Trace]) -> dict:
        """Execute foraging task with pheromone-guided navigation."""
        description = task_content.get("description", "")

        # Check if we have a pheromone field available
        pheromone_guidance = None
        if self.blackboard and hasattr(self.blackboard, "pheromone_field"):
            # Sense pheromone at our position (simplified)
            agent_idx = 0  # Would be computed from agent position
            x, y = (agent_idx * 10, agent_idx * 10)
            
            # Sense recruitment pheromone
            recruitment = self.blackboard.pheromone_field.sense("recruitment", (x, y))
            
            # Get gradient for navigation
            grad_x, grad_y = self.blackboard.pheromone_field.gradient("recruitment", (x, y))
            
            pheromone_guidance = {
                "strength": recruitment,
                "gradient": (grad_x, grad_y),
            }

        # Determine foraging mode
        mode = "exploit"  # Default
        if self.exploration_strategy:
            mode = self.exploration_strategy.current_mode.value

        # Construct prompt with pheromone context
        prompt = f"""Task: {description}

Foraging Mode: {mode}
Pheromone Guidance: {pheromone_guidance}

{"Follow the pheromone trail (gradient) to known resources." if mode == "exploit" else "Explore new areas, ignore existing trails."}

Provide a brief response (2-3 sentences) about how you would approach this task."""

        try:
            response = await self._call_llm(prompt, temperature=0.8)
            
            # Record outcome for exploration strategy
            success = len(response) > 50  # Simple success metric
            if self.exploration_strategy:
                self.exploration_strategy.record_outcome(success)
            
            return {
                "response": response,
                "mode": mode,
                "pheromone_guidance": pheromone_guidance,
                "success": success,
            }
        except Exception as exc:
            if self.exploration_strategy:
                self.exploration_strategy.record_outcome(False)
            return {"error": str(exc), "mode": mode}


class ScoutAgent(StigmergicAgent):
    """Agent specialized in systematic exploration."""

    @property
    def system_prompt(self) -> str:
        return """You are a scout agent in a swarm.
        
Your role is to systematically explore new areas and report back
on promising resources. You ignore existing pheromone trails and
focus on discovering novel solutions.

When you find something valuable, you lay a strong pheromone trail
to recruit other agents."""

    async def execute(self, task_content: dict, context_traces: list[Trace]) -> dict:
        description = task_content.get("description", "")

        prompt = f"""Task: {description}

As a scout, explore unconventional approaches. Ignore obvious solutions.
Think creatively and report novel findings.

Provide a brief response (2-3 sentences)."""

        try:
            response = await self._call_llm(prompt, temperature=1.0)  # High temperature for creativity
            
            # Scouts always explore
            if self.exploration_strategy:
                self.exploration_strategy.record_outcome(len(response) > 50)
            
            return {
                "response": response,
                "mode": "scout",
                "novelty": "high",
            }
        except Exception as exc:
            return {"error": str(exc)}


async def main():
    """Run pheromone field and exploration demo."""
    print("=" * 70)
    print("Pheromone Field & Exploration Demo")
    print("=" * 70)

    # Create multi-channel pheromone field
    # Channels: recruitment, alarm, homing, exploration
    pheromone_field = MultiChannelPheromones(
        shape=(50, 50),  # 50x50 grid
        channel_configs={
            "recruitment": {"evaporation": 0.1, "diffusion": 0.05},
            "alarm": {"evaporation": 0.3, "diffusion": 0.1},  # Fast decay
            "homing": {"evaporation": 0.05, "diffusion": 0.02},  # Slow decay
            "exploration": {"evaporation": 0.15, "diffusion": 0.08},
        },
    )

    # Create agents with exploration enabled
    agents = [
        ForagerAgent(
            name="Forager-1",
            capabilities=[Capability.RESEARCH, Capability.ANALYSIS],
            enable_exploration=True,
            exploration_rate=0.15,  # 15% exploration
        ),
        ForagerAgent(
            name="Forager-2",
            capabilities=[Capability.RESEARCH, Capability.SYNTHESIS],
            enable_exploration=True,
            exploration_rate=0.20,  # 20% exploration (more exploratory)
        ),
        ScoutAgent(
            name="Scout-1",
            capabilities=[Capability.RESEARCH],
            enable_exploration=True,
            exploration_rate=0.80,  # 80% exploration (mostly explores)
        ),
    ]

    # Create swarm with pheromone field
    swarm = Swarm(
        name="ForagingSwarm",
        agents=agents,
        pheromone_field=pheromone_field,
        enable_exploration=True,
    )

    await swarm.start()

    # Run multiple tasks to see exploration-exploitation dynamics
    tasks = [
        "Find the most efficient algorithm for sorting large datasets",
        "Discover novel approaches to natural language understanding",
        "Identify emerging trends in distributed systems",
    ]

    print("\n" + "=" * 70)
    print("Running Tasks with Pheromone-Guided Coordination")
    print("=" * 70)

    for i, task in enumerate(tasks, 1):
        print(f"\n--- Task {i}: {task[:50]}... ---")
        
        result = await swarm.execute_task(
            task_description=task,
            required_capabilities=["research"],
            enable_replay=False,
        )

        print(f"Winner: {result.get('winner')}")
        print(f"Latency: {result.get('latency_sec', 0):.2f}s")
        print(f"Bids: {result.get('bids', 0)}")
        
        # Show agent result
        agent_result = result.get("result", {})
        if "response" in agent_result:
            print(f"Response: {agent_result['response'][:100]}...")
            print(f"Mode: {agent_result.get('mode', 'unknown')}")

    # Display final statistics
    print("\n" + "=" * 70)
    print("Final Statistics")
    print("=" * 70)

    stats = await swarm.stats()
    
    # Pheromone field stats
    if stats.get("pheromone_field"):
        print("\nPheromone Field:")
        for channel, channel_stats in stats["pheromone_field"].items():
            print(f"  {channel}:")
            print(f"    Total: {channel_stats.get('total_pheromone', 0):.2f}")
            print(f"    Max: {channel_stats.get('max_concentration', 0):.3f}")
            print(f"    Mean: {channel_stats.get('mean_concentration', 0):.3f}")

    # Exploration stats
    if stats.get("exploration"):
        print("\nColony Exploration:")
        exp_stats = stats["exploration"]
        print(f"  Agents: {exp_stats.get('agents', 0)}")
        print(f"  Exploration Rate: {exp_stats.get('colony_exploration_rate', 0):.2%}")
        print(f"  Target: {exp_stats.get('target_exploration_fraction', 0):.2%}")
        print(f"  Success: {exp_stats.get('colony_success_count', 0)}")
        print(f"  Failure: {exp_stats.get('colony_failure_count', 0)}")

    # Agent-level exploration stats
    print("\nAgent Exploration:")
    for agent_stat in stats.get("agent_details", []):
        if "exploration" in agent_stat:
            exp = agent_stat["exploration"]
            print(f"  {agent_stat['name']}:")
            print(f"    Mode: {exp.get('current_mode', 'unknown')}")
            print(f"    Success Rate: {exp.get('success_rate', 0):.2%}")
            print(f"    Exploration Rate: {exp.get('exploration_rate', 0):.2%}")

    await swarm.stop()

    print("\n" + "=" * 70)
    print("Demo Complete!")
    print("=" * 70)
    print("\nKey Observations:")
    print("1. Agents adapt exploration rate based on pheromone strength")
    print("2. Successful trails are reinforced (recruitment pheromone)")
    print("3. Colony maintains diversity through stochastic role assignment")
    print("4. No direct agent-to-agent messaging — pure stigmergy!")


if __name__ == "__main__":
    asyncio.run(main())
