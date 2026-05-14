"""
Perturbation types for counterfactual replay.

A Perturbation modifies one aspect of swarm state at a specific checkpoint,
enabling "what-if" analysis.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from .timeline import Checkpoint


class Perturbation(ABC):
    """Base class for checkpoint perturbations."""

    @abstractmethod
    def apply(self, checkpoint: Checkpoint) -> Checkpoint:
        """Apply this perturbation to a checkpoint and return the modified copy.

        Args:
            checkpoint: The checkpoint to perturb.

        Returns:
            A new Checkpoint with the perturbation applied.
        """
        ...

    @abstractmethod
    def description(self) -> str:
        """Return a human-readable description of this perturbation."""
        ...


@dataclass
class OverrideModelTier(Perturbation):
    """Override the model tier for a specific agent at a routing decision.

    Attributes:
        agent_name: Name of the agent whose tier to override.
        new_tier: New model tier (e.g., "gemini-2.0-flash").
    """

    agent_name: str
    new_tier: str

    def apply(self, checkpoint: Checkpoint) -> Checkpoint:
        """Override model tier in routing decisions."""
        modified = checkpoint.clone()
        for decision in modified.routing_decisions:
            if decision.get("agent") == self.agent_name:
                decision["tier"] = self.new_tier
        return modified

    def description(self) -> str:
        return f"Override {self.agent_name} model tier to {self.new_tier}"


@dataclass
class OverrideBidWinner(Perturbation):
    """Override the winning bid for a task auction.

    Attributes:
        task_offer_id: UUID of the task offer.
        new_winner: Name of the agent to award the task to.
    """

    task_offer_id: str
    new_winner: str

    def apply(self, checkpoint: Checkpoint) -> Checkpoint:
        """Override bid winner in checkpoint metadata."""
        modified = checkpoint.clone()
        modified.metadata["bid_winner_override"] = {
            "task_offer_id": self.task_offer_id,
            "new_winner": self.new_winner,
        }
        return modified

    def description(self) -> str:
        return f"Award task {self.task_offer_id[:8]}… to {self.new_winner}"


@dataclass
class OverridePolicyRule(Perturbation):
    """Override a guardrail policy rule (enable/disable or change threshold).

    Attributes:
        policy_name: Name of the policy to override.
        enabled: Whether the policy should be active.
        threshold: New threshold for DENY policies (optional).
    """

    policy_name: str
    enabled: bool
    threshold: float | None = None

    def apply(self, checkpoint: Checkpoint) -> Checkpoint:
        """Override policy configuration in checkpoint."""
        modified = checkpoint.clone()
        modified.metadata["policy_override"] = {
            "policy_name": self.policy_name,
            "enabled": self.enabled,
            "threshold": self.threshold,
        }
        return modified

    def description(self) -> str:
        status = "enable" if self.enabled else "disable"
        threshold_str = f" (threshold={self.threshold})" if self.threshold else ""
        return f"{status.capitalize()} policy {self.policy_name}{threshold_str}"


@dataclass
class InjectFault(Perturbation):
    """Inject a synthetic fault (e.g., tool failure, timeout) for testing.

    Attributes:
        fault_type: Type of fault ("tool_failure", "timeout", "llm_error").
        target: Target agent or tool name.
        metadata: Additional fault parameters.
    """

    fault_type: str
    target: str
    metadata: dict[str, Any] | None = None

    def apply(self, checkpoint: Checkpoint) -> Checkpoint:
        """Inject fault metadata into checkpoint."""
        modified = checkpoint.clone()
        modified.metadata["injected_fault"] = {
            "fault_type": self.fault_type,
            "target": self.target,
            "metadata": self.metadata or {},
        }
        return modified

    def description(self) -> str:
        return f"Inject {self.fault_type} fault on {self.target}"


@dataclass
class ChangeAgentInstruction(Perturbation):
    """Change an agent's system prompt for a specific run.

    Attributes:
        agent_name: Name of the agent.
        new_instruction: New system prompt text.
    """

    agent_name: str
    new_instruction: str

    def apply(self, checkpoint: Checkpoint) -> Checkpoint:
        """Override agent instruction in checkpoint."""
        modified = checkpoint.clone()
        modified.metadata["instruction_override"] = {
            "agent_name": self.agent_name,
            "new_instruction": self.new_instruction,
        }
        return modified

    def description(self) -> str:
        preview = self.new_instruction[:50] + "..." if len(self.new_instruction) > 50 else self.new_instruction
        return f"Change {self.agent_name} instruction to: {preview}"
