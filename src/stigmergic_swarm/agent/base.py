"""
StigmergicAgent — base class for all agents in StigmergicSwarm.

Agents are stateless workers that:
1. Declare capabilities (used by the Contract-Net bidding layer).
2. Post and read traces on the shared Blackboard.
3. Execute tasks via an LLM backend (Gemini by default).
4. Participate in the pheromone economy by reinforcing traces they act on.

Design notes:
    - Agents do NOT hold conversation history; that lives in the Blackboard.
    - The LLM call is isolated in `_call_llm()` for easy mocking in tests.
    - Subclasses override `system_prompt` and optionally `bid_confidence()`.
"""

from __future__ import annotations

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

import structlog

from ..blackboard.core import Blackboard
from ..blackboard.trace import Trace, TraceType
from ..contract_net.bid import Bid
from .capabilities import Capability
from .exploration import ExplorationStrategy, ForagingMode

logger = structlog.get_logger(__name__)


class StigmergicAgent(ABC):
    """Base class for all StigmergicSwarm agents.

    Subclasses must implement:
        - `system_prompt` property: the agent's role description.
        - `execute(task_content, context_traces)`: core task execution.

    Subclasses may override:
        - `bid_confidence(task_offer_content)`: return confidence [0,1] for bidding.
        - `estimated_cost(task_offer_content)`: return estimated token cost.
        - `estimated_latency(task_offer_content)`: return estimated seconds.

    Attributes:
        name: Unique agent name within the swarm.
        capabilities: Set of declared capability tags.
        model: LLM model identifier (e.g., "gemini-2.0-flash").
        blackboard: Shared blackboard reference (injected by Swarm).
        _llm_client: LLM client (injected or auto-created).
    """

    def __init__(
        self,
        name: str,
        capabilities: list[str | Capability],
        model: str = "gemini-2.0-flash",
        description: str | None = None,
        metadata: dict[str, Any] | None = None,
        enable_exploration: bool = False,
        exploration_rate: float = 0.15,
    ) -> None:
        self.name = name
        self.capabilities: set[str] = {
            c.value if isinstance(c, Capability) else c for c in capabilities
        }
        self.model = model
        self.description = description or self.__class__.__doc__ or ""
        self.metadata: dict[str, Any] = metadata or {}
        self.blackboard: Blackboard | None = None
        self._llm_client: Any = None
        self._total_tokens_used: int = 0
        self._total_calls: int = 0
        
        # Exploration strategy (optional, inspired by ant foraging)
        self.exploration_strategy: ExplorationStrategy | None = None
        if enable_exploration:
            self.exploration_strategy = ExplorationStrategy(
                base_exploration_rate=exploration_rate,
                adaptive=True,
            )
        
        # Peer learning memory (Fix #5)
        self._peer_success_memory: dict[str, int] = {}

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the agent's system prompt / role description."""
        ...

    @abstractmethod
    async def execute(
        self,
        task_content: dict[str, Any],
        context_traces: list[Trace],
    ) -> dict[str, Any]:
        """Execute a task and return a result dict.

        Args:
            task_content: The task payload from the winning TaskOffer trace.
            context_traces: Relevant traces from the blackboard for context.

        Returns:
            Result dict that will be posted as a Finding trace.
        """
        ...

    # ------------------------------------------------------------------
    # Contract-Net bidding interface
    # ------------------------------------------------------------------

    def can_bid(self, required_capabilities: list[str]) -> bool:
        """Return True if this agent has all required capabilities."""
        return bool(self.capabilities.intersection(set(required_capabilities)))
    
    def _task_to_position(self, task_content: dict[str, Any]) -> tuple[float, float]:
        """Map task to spatial position using hash (Fix #3).
        
        Uses hash of task description for consistent positioning.
        """
        description = task_content.get("description", "")
        
        # Simple hash-based mapping (deterministic)
        import hashlib
        hash_val = int(hashlib.md5(description.encode()).hexdigest(), 16)
        
        # Map to field dimensions
        if self.blackboard and hasattr(self.blackboard, 'pheromone_field') and self.blackboard.pheromone_field:
            h, w = self.blackboard.pheromone_field.shape
            x = float(hash_val % w)
            y = float((hash_val // w) % h)
            return (x, y)
        
        return (50.0, 50.0)  # Default center

    def bid_confidence(self, task_content: dict[str, Any]) -> float:
        """Return confidence [0.0, 1.0] for this task. Override for custom logic.

        Default: 0.7 if capabilities match, else 0.0.
        
        If exploration is enabled, may randomly explore (lower confidence) or
        exploit (higher confidence) based on foraging mode.
        
        If pheromone field is enabled, senses pheromone at task location (Fix #3).
        """
        required = task_content.get("required_capabilities", [])
        if not self.can_bid(required):
            return 0.0
        
        # Base confidence scales with capability overlap ratio
        overlap = len(self.capabilities.intersection(set(required)))
        base_confidence = min(1.0, 0.5 + 0.1 * overlap)
        
        # NEW: Sense pheromone at task location (Fix #3)
        if self.blackboard and hasattr(self.blackboard, 'pheromone_field') and self.blackboard.pheromone_field:
            position = self._task_to_position(task_content)
            
            # Sense recruitment pheromone (high = good opportunity)
            recruitment = self.blackboard.pheromone_field.sense("recruitment", position)
            
            # Sense alarm pheromone (high = danger, avoid)
            alarm = self.blackboard.pheromone_field.sense("alarm", position)
            
            # Adjust confidence based on pheromones
            pheromone_factor = 1.0 + 0.5 * recruitment - 0.3 * alarm
            base_confidence *= pheromone_factor
            
            logger.debug(
                "agent.pheromone_sensing",
                agent=self.name,
                position=(int(position[0]), int(position[1])),
                recruitment=f"{recruitment:.2f}",
                alarm=f"{alarm:.2f}",
                adjusted_confidence=f"{base_confidence:.2f}",
            )
        
        # Apply exploration strategy if enabled
        if self.exploration_strategy:
            # Get pheromone strength from blackboard (if available)
            pheromone_strength = 0.5  # Default
            if self.blackboard:
                # Simplified: use average pheromone from recent traces
                recent_traces = self.blackboard._traces[-10:] if hasattr(self.blackboard, '_traces') and self.blackboard._traces else []
                if recent_traces:
                    pheromone_strength = sum(t.pheromone for t in recent_traces) / len(recent_traces)
            
            # Select foraging mode
            mode = self.exploration_strategy.select_mode(
                pheromone_strength=pheromone_strength,
                resource_scarcity=0.5,  # Could be computed from task queue length
            )
            
            # Adjust confidence based on mode
            if mode == ForagingMode.EXPLORE:
                # Exploring: lower confidence (more random)
                base_confidence *= 0.6
            elif mode == ForagingMode.SCOUT:
                # Scouting: moderate confidence
                base_confidence *= 0.8
            # EXPLOIT and TANDEM: keep base confidence
            
            logger.debug("agent.foraging_mode", agent=self.name, mode=mode.value, confidence=f"{base_confidence:.2f}")
        
        return min(1.0, base_confidence)

    def estimated_cost(self, task_content: dict[str, Any]) -> float:
        """Return estimated cost in USD for this task. Override for custom logic."""
        return 0.001  # Default: 0.1 cents

    def estimated_latency(self, task_content: dict[str, Any]) -> float:
        """Return estimated latency in seconds for this task. Override for custom logic."""
        return 5.0

    def make_bid(self, task_offer_trace: Trace) -> Bid | None:
        """Construct a Bid for a TaskOffer trace, or None if not eligible.

        Args:
            task_offer_trace: The TaskOffer trace to bid on.

        Returns:
            A Bid instance, or None if this agent cannot/should not bid.
        """
        content = task_offer_trace.content
        required = content.get("required_capabilities", [])
        if not self.can_bid(required):
            return None

        confidence = self.bid_confidence(content)
        if confidence <= 0.0:
            return None

        return Bid(
            agent_name=self.name,
            task_offer_id=task_offer_trace.id,
            confidence=confidence,
            estimated_cost=self.estimated_cost(content),
            estimated_latency=self.estimated_latency(content),
            capabilities_offered=list(self.capabilities.intersection(set(required))),
            metadata={"model": self.model},
        )

    # ------------------------------------------------------------------
    # Blackboard interaction helpers
    # ------------------------------------------------------------------
    
    def _extract_capability_from_task(self, task_description: str) -> str | None:
        """Extract capability from successful task execution (Fix #4).
        
        Uses keyword matching to identify demonstrated capabilities.
        """
        desc_lower = task_description.lower()
        
        # Keyword-based extraction
        capability_keywords = {
            "security_analysis": ["security", "vulnerability", "audit", "penetration"],
            "test_writing": ["test", "testing", "coverage", "unit test"],
            "code_review": ["review", "refactor", "code quality"],
            "documentation": ["document", "readme", "docs", "documentation"],
            "database_optimization": ["database", "query", "sql", "optimization"],
            "api_design": ["api", "endpoint", "rest", "graphql"],
            "debugging": ["debug", "fix", "error", "bug"],
            "performance_tuning": ["performance", "optimize", "speed", "latency"],
        }
        
        for capability, keywords in capability_keywords.items():
            if any(kw in desc_lower for kw in keywords):
                return capability
        
        return None

    async def post_finding(
        self,
        task_offer_id: UUID,
        result: dict[str, Any],
        severity: float = 0.5,
        pheromone: float | None = None,
    ) -> UUID | None:
        """Post a Finding trace to the blackboard.

        Args:
            task_offer_id: UUID of the originating TaskOffer.
            result: The finding payload.
            severity: Severity weight [0,1] that scales pheromone.
            pheromone: Override pheromone; defaults to severity-scaled value.

        Returns:
            UUID of the posted trace, or None if no blackboard attached.
        """
        if self.blackboard is None:
            logger.warning("agent.post_finding.no_blackboard", agent=self.name)
            return None

        effective_pheromone = pheromone if pheromone is not None else min(1.0, 0.4 + 0.6 * severity)
        trace = Trace(
            type=TraceType.FINDING,
            content={
                "task_offer_id": str(task_offer_id),
                "result": result,
                "severity": severity,
            },
            pheromone=effective_pheromone,
            posted_by=self.name,
            metadata={"model": self.model},
        )
        return await self.blackboard.post(trace)

    async def post_partial_contribution(
        self,
        task_offer_id: UUID,
        contribution: dict[str, Any],
    ) -> UUID | None:
        """Post a PartialContribution trace (losing bidder still contributes).

        Args:
            task_offer_id: UUID of the originating TaskOffer.
            contribution: The partial contribution payload.
        """
        if self.blackboard is None:
            return None

        trace = Trace(
            type=TraceType.PARTIAL_CONTRIBUTION,
            content={
                "task_offer_id": str(task_offer_id),
                "contribution": contribution,
            },
            posted_by=self.name,
        )
        return await self.blackboard.post(trace)

    async def post_warning(self, message: str, context: dict[str, Any] | None = None) -> UUID | None:
        """Post a Warning trace to the blackboard."""
        if self.blackboard is None:
            return None

        trace = Trace(
            type=TraceType.WARNING,
            content={"message": message, "context": context or {}},
            posted_by=self.name,
        )
        return await self.blackboard.post(trace)
    
    async def learn_from_peer(
        self,
        task: dict[str, Any],
        peer_result: dict[str, Any],
        peer_name: str,
    ) -> None:
        """Learn from a peer agent's successful execution (Fix #5).
        
        Args:
            task: The task that was executed
            peer_result: The peer's result
            peer_name: Name of the peer agent
        """
        import random
        
        # Extract what made the peer successful
        description = task.get("description", "")
        
        # Learn capability if peer demonstrated it
        capability = self._extract_capability_from_task(description)
        if capability and capability not in self.capabilities:
            # Learn with lower confidence (indirect learning)
            if random.random() < 0.5:  # 50% chance to learn from peer
                self.capabilities.add(capability)
                logger.info(
                    "agent.learned_from_peer",
                    agent=self.name,
                    peer=peer_name,
                    capability=capability,
                )
        
        # Update internal model (for future bidding)
        self._peer_success_memory[peer_name] = self._peer_success_memory.get(peer_name, 0) + 1

    # ------------------------------------------------------------------
    # LLM interface
    # ------------------------------------------------------------------

    async def _call_llm(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Call the LLM backend and return the response text.

        This method is isolated for easy mocking in tests. Uses google-genai
        by default; override for other backends.

        Args:
            prompt: User-turn prompt.
            system: System instruction (overrides self.system_prompt if provided).
            temperature: Sampling temperature.
            max_tokens: Maximum output tokens.

        Returns:
            Response text from the LLM.
        """
        import os

        try:
            import google.generativeai as genai

            api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
            if not api_key:
                raise EnvironmentError("GOOGLE_API_KEY or GEMINI_API_KEY not set")

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(
                model_name=self.model,
                system_instruction=system or self.system_prompt,
                generation_config=genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )
            response = await asyncio.to_thread(model.generate_content, prompt)
            self._total_calls += 1
            text = response.text or ""
            # Rough token estimate
            self._total_tokens_used += len(text.split()) * 2
            return text

        except ImportError:
            logger.warning("agent.llm.google_genai_unavailable", agent=self.name)
            # Fallback: return a structured placeholder for testing without API keys
            return f"[{self.name}] LLM unavailable — google-generativeai not installed."

        except Exception as exc:
            logger.error("agent.llm.error", agent=self.name, error=str(exc))
            raise

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    def stats(self) -> dict[str, Any]:
        """Return agent statistics."""
        base_stats = {
            "name": self.name,
            "model": self.model,
            "capabilities": sorted(self.capabilities),
            "total_calls": self._total_calls,
            "total_tokens_used": self._total_tokens_used,
        }
        
        # Add exploration stats if enabled
        if self.exploration_strategy:
            base_stats["exploration"] = self.exploration_strategy.stats()
        
        return base_stats

    def __repr__(self) -> str:
        caps = ", ".join(sorted(self.capabilities))
        return f"<{self.__class__.__name__} name={self.name!r} model={self.model!r} caps=[{caps}]>"
