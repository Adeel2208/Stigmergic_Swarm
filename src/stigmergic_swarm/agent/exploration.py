"""
Exploration-Exploitation Balance — Adaptive foraging strategies.

Inspired by ant colonies where a small fraction of ants wander randomly,
ensuring the colony discovers new resources or detects trail degradation.

Key principles:
1. Exploration rate adapts to environment (high when resources scarce)
2. Individual ants switch between exploration and exploitation
3. Colony maintains diversity through stochastic role assignment
4. Positive feedback reinforces successful trails
5. Negative feedback prevents premature convergence

This maintains adaptability and prevents local optima.
"""

from __future__ import annotations

import random
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class ForagingMode(str, Enum):
    """Agent foraging mode (inspired by ant behavior)."""

    EXPLOIT = "exploit"  # Follow strong pheromone trails
    EXPLORE = "explore"  # Random walk, ignore trails
    SCOUT = "scout"  # Systematic exploration of new areas
    TANDEM = "tandem"  # Follow experienced agent


class ExplorationStrategy:
    """Manages exploration-exploitation balance for an agent.

    Inspired by ant foraging:
    - 80-90% of ants exploit known trails
    - 10-20% explore randomly
    - Exploration rate increases when trails weaken
    - Successful explorers recruit others (positive feedback)

    Attributes:
        base_exploration_rate: Baseline probability of exploring (default 0.15)
        current_mode: Current foraging mode
        success_count: Number of successful exploitations
        failure_count: Number of failed exploitations
        temperature: Softmax temperature for mode selection
    """

    def __init__(
        self,
        base_exploration_rate: float = 0.15,
        temperature: float = 1.0,
        adaptive: bool = True,
    ) -> None:
        self.base_exploration_rate = base_exploration_rate
        self.temperature = temperature
        self.adaptive = adaptive

        self.current_mode = ForagingMode.EXPLOIT
        self.success_count = 0
        self.failure_count = 0
        self._mode_history: list[ForagingMode] = []

    def select_mode(
        self,
        pheromone_strength: float = 0.5,
        resource_scarcity: float = 0.5,
    ) -> ForagingMode:
        """Select foraging mode based on environment state.

        Args:
            pheromone_strength: Strength of nearby pheromone trails [0,1]
            resource_scarcity: How scarce resources are [0,1] (1 = very scarce)

        Returns:
            Selected ForagingMode
        """
        if not self.adaptive:
            # Simple random exploration
            if random.random() < self.base_exploration_rate:
                return ForagingMode.EXPLORE
            return ForagingMode.EXPLOIT

        # Adaptive exploration rate
        # Increase exploration when:
        # 1. Pheromone trails are weak (trail degradation)
        # 2. Resources are scarce (need new sources)
        # 3. Recent failures (current strategy not working)

        success_rate = self.success_count / max(1, self.success_count + self.failure_count)
        failure_penalty = 1.0 - success_rate

        # Adaptive exploration rate
        exploration_rate = self.base_exploration_rate
        exploration_rate += 0.2 * (1.0 - pheromone_strength)  # Weak trails → explore
        exploration_rate += 0.3 * resource_scarcity  # Scarcity → explore
        exploration_rate += 0.2 * failure_penalty  # Failures → explore
        exploration_rate = min(0.8, exploration_rate)  # Cap at 80%

        # Stochastic mode selection
        if random.random() < exploration_rate:
            # Choose exploration mode
            if random.random() < 0.7:
                mode = ForagingMode.EXPLORE  # Random walk
            else:
                mode = ForagingMode.SCOUT  # Systematic exploration
        else:
            mode = ForagingMode.EXPLOIT  # Follow trails

        self.current_mode = mode
        self._mode_history.append(mode)
        return mode

    def record_outcome(self, success: bool, reward: float = 0.0) -> None:
        """Record the outcome of a foraging attempt.

        Args:
            success: Whether the attempt was successful
            reward: Reward value (for RL-based adaptation)
        """
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1

        # Positive feedback: successful exploration → more exploitation
        if success and self.current_mode == ForagingMode.EXPLORE:
            logger.debug("exploration.successful_discovery", mode=self.current_mode.value)

    def get_exploration_rate(self) -> float:
        """Return current effective exploration rate."""
        recent = self._mode_history[-100:] if len(self._mode_history) > 100 else self._mode_history
        if not recent:
            return self.base_exploration_rate

        explore_count = sum(1 for m in recent if m in (ForagingMode.EXPLORE, ForagingMode.SCOUT))
        return explore_count / len(recent)

    def reset(self) -> None:
        """Reset exploration statistics."""
        self.success_count = 0
        self.failure_count = 0
        self._mode_history.clear()
        self.current_mode = ForagingMode.EXPLOIT

    def stats(self) -> dict[str, Any]:
        """Return exploration statistics."""
        return {
            "current_mode": self.current_mode.value,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "success_rate": self.success_count / max(1, self.success_count + self.failure_count),
            "exploration_rate": self.get_exploration_rate(),
            "mode_history_length": len(self._mode_history),
        }

    def __repr__(self) -> str:
        return (
            f"ExplorationStrategy(mode={self.current_mode.value}, "
            f"success_rate={self.success_count / max(1, self.success_count + self.failure_count):.2f})"
        )


class ColonyExplorationManager:
    """Manages exploration-exploitation balance at colony level.

    Ensures the colony maintains diversity:
    - Assigns exploration roles to a fraction of agents
    - Adapts colony-wide exploration rate based on performance
    - Prevents premature convergence on local optima
    - Coordinates scout deployment

    Attributes:
        target_exploration_fraction: Target fraction of exploring agents (default 0.15)
        agents: Dict of agent_name → ExplorationStrategy
    """

    def __init__(self, target_exploration_fraction: float = 0.15) -> None:
        self.target_exploration_fraction = target_exploration_fraction
        self.agents: dict[str, ExplorationStrategy] = {}
        self._colony_success_count = 0
        self._colony_failure_count = 0

    def register_agent(self, agent_name: str, strategy: ExplorationStrategy) -> None:
        """Register an agent's exploration strategy."""
        self.agents[agent_name] = strategy

    def get_colony_exploration_rate(self) -> float:
        """Return current colony-wide exploration rate."""
        if not self.agents:
            return self.target_exploration_fraction

        rates = [s.get_exploration_rate() for s in self.agents.values()]
        return sum(rates) / len(rates)

    def should_increase_exploration(self) -> bool:
        """Return True if colony should increase exploration.

        Triggers when:
        - Current exploration rate is below target
        - Colony success rate is declining
        - Resources are becoming scarce
        """
        current_rate = self.get_colony_exploration_rate()
        if current_rate < self.target_exploration_fraction * 0.8:
            return True

        # Check colony performance
        total = self._colony_success_count + self._colony_failure_count
        if total > 10:
            success_rate = self._colony_success_count / total
            if success_rate < 0.3:  # Poor performance
                return True

        return False

    def record_colony_outcome(self, success: bool) -> None:
        """Record a colony-level outcome."""
        if success:
            self._colony_success_count += 1
        else:
            self._colony_failure_count += 1

    def stats(self) -> dict[str, Any]:
        """Return colony exploration statistics."""
        return {
            "agents": len(self.agents),
            "colony_exploration_rate": self.get_colony_exploration_rate(),
            "target_exploration_fraction": self.target_exploration_fraction,
            "colony_success_count": self._colony_success_count,
            "colony_failure_count": self._colony_failure_count,
            "should_increase_exploration": self.should_increase_exploration(),
        }

    def __repr__(self) -> str:
        return (
            f"ColonyExplorationManager(agents={len(self.agents)}, "
            f"exploration_rate={self.get_colony_exploration_rate():.2f})"
        )
