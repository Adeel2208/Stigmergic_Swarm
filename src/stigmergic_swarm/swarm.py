"""
Swarm — Main orchestrator for StigmergicSwarm.

The Swarm ties together all seven mechanisms:
1. Stigmergic Blackboard
2. Contract-Net Protocol
3. Parallel Execution Primitives
4. Cost-Aware Tiered Routing
5. Inter-Agent Guardrails
6. Spectral Trace Propagation (NOVEL)
7. Counterfactual Replay (NOVEL)

Usage:
    swarm = Swarm(agents=[...], blackboard=..., auctioneer=..., router=...)
    result = await swarm.execute_task(task_description)
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any
from uuid import UUID, uuid4

import structlog

from .agent.base import StigmergicAgent
from .agent.exploration import ColonyExplorationManager
from .blackboard.core import Blackboard
from .blackboard.pheromone_field import MultiChannelPheromones
from .blackboard.trace import Trace, TraceType
from .contract_net.auctioneer import Auctioneer, AuctionResult
from .guardrails.engine import GuardrailEngine
from .memory.knowledge_compounding import KnowledgeCompounding
from .memory.memory_store import MemoryStore
from .replay.timeline import Checkpoint, CheckpointType, Timeline
from .routing.tiered_router import TieredRouter
from .spectral.operator import SpectralStigmergicOperator

logger = structlog.get_logger(__name__)


class Swarm:
    """Main orchestrator for StigmergicSwarm.

    The Swarm:
    1. Maintains a roster of agents.
    2. Posts TaskOffer traces to the blackboard.
    3. Runs Contract-Net auctions to select winners.
    4. Executes winning agents with guardrail enforcement.
    5. Tracks all decisions in a Timeline for counterfactual replay.
    6. Provides introspection APIs for dashboards and debugging.

    Attributes:
        name: Human-readable swarm name.
        agents: List of all agents in the swarm.
        blackboard: Shared stigmergic blackboard.
        auctioneer: Contract-Net auctioneer.
        router: Cost-aware tiered router.
        guardrails: Guardrail enforcement engine.
        spectral_op: Spectral trace propagation operator.
        timeline: Current run timeline (for replay).
    """

    def __init__(
        self,
        name: str = "StigmergicSwarm",
        agents: list[StigmergicAgent] | None = None,
        blackboard: Blackboard | None = None,
        auctioneer: Auctioneer | None = None,
        router: TieredRouter | None = None,
        guardrails: GuardrailEngine | None = None,
        spectral_op: SpectralStigmergicOperator | None = None,
        pheromone_field: MultiChannelPheromones | None = None,
        enable_exploration: bool = True,
        enable_memory: bool = True,
        memory_path: str | None = None,
    ) -> None:
        self.name = name
        self.agents = agents or []
        self.blackboard = blackboard or Blackboard()
        self.auctioneer = auctioneer or Auctioneer()
        self.router = router or TieredRouter()
        self.guardrails = guardrails or GuardrailEngine()
        self.spectral_op = spectral_op or SpectralStigmergicOperator()

        # Pheromone field for continuous spatial coordination (optional)
        self.pheromone_field = pheromone_field
        self._pheromone_enabled = pheromone_field is not None

        # Colony-level exploration manager (optional)
        self.exploration_manager: ColonyExplorationManager | None = None
        if enable_exploration:
            self.exploration_manager = ColonyExplorationManager()

        # Memory system (NEW - Fix #1)
        self._memory_enabled = enable_memory
        if enable_memory:
            if memory_path is None:
                memory_path = f"~/.stigmergic_swarm/{self.name}"
            
            self.memory_store = MemoryStore(storage_path=f"{memory_path}/memory")
            self.knowledge = KnowledgeCompounding()
            logger.info("swarm.memory_initialized", path=memory_path)
        else:
            self.memory_store = None
            self.knowledge = None

        # Attach spectral operator to blackboard
        self.blackboard.attach_spectral_operator(self.spectral_op)

        # Inject blackboard reference into all agents
        for agent in self.agents:
            agent.blackboard = self.blackboard

        # Inject blackboard into auctioneer
        self.auctioneer.blackboard = self.blackboard

        # Timeline for current run
        self.timeline: Timeline | None = None
        self._run_id: UUID | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start the swarm (background tasks, etc.)."""
        await self.blackboard.start()
        
        # Register agents with exploration manager
        if self.exploration_manager:
            for agent in self.agents:
                if hasattr(agent, "exploration_strategy") and agent.exploration_strategy:
                    self.exploration_manager.register_agent(agent.name, agent.exploration_strategy)
        
        logger.info("swarm.started", name=self.name, agents=len(self.agents), pheromone_enabled=self._pheromone_enabled)

    async def stop(self) -> None:
        """Stop the swarm and clean up resources."""
        await self.blackboard.stop()
        logger.info("swarm.stopped", name=self.name)

    # ------------------------------------------------------------------
    # Task execution
    # ------------------------------------------------------------------

    async def execute_task(
        self,
        task_description: str,
        required_capabilities: list[str] | None = None,
        deadline_seconds: float = 30.0,
        enable_replay: bool = True,
    ) -> dict[str, Any]:
        """Execute a task using the full StigmergicSwarm pipeline.

        Pipeline:
        1. Get recommendations from knowledge compounding (NEW)
        2. Post TaskOffer trace to blackboard.
        3. Run Contract-Net auction to select winner.
        4. Route winner to appropriate model tier.
        5. Execute winner with guardrail enforcement.
        6. Learn from task execution (NEW)
        7. Collect partial contributions from losers.
        8. Synthesize results (if synthesizer agent present).
        9. Return structured result.

        Args:
            task_description: Human-readable task description.
            required_capabilities: List of required capability tags.
            deadline_seconds: Auction deadline in seconds.
            enable_replay: Whether to record timeline for replay.

        Returns:
            Structured result dict with findings, cost, latency, etc.
        """
        start_time = time.monotonic()
        self._run_id = uuid4()

        if enable_replay:
            self.timeline = Timeline(run_id=self._run_id, metadata={"task": task_description})

        logger.info("swarm.execute_task.start", task=task_description[:100])

        # NEW: Get recommendations from knowledge compounding (Fix #1)
        recommendations = None
        if self._memory_enabled and self.knowledge:
            try:
                recommendations = self.knowledge.get_recommendations(
                    task_description,
                    [a.name for a in self.agents],
                )
                if recommendations["recommended_agents"]:
                    logger.info(
                        "swarm.using_recommendations",
                        recommended=recommendations["recommended_agents"][:3],
                        confidence=f"{recommendations['confidence']:.2f}",
                        reasoning_count=len(recommendations["reasoning"]),
                    )
            except Exception as exc:
                logger.warning("swarm.recommendations_failed", error=str(exc))

        # Step 1: Post TaskOffer
        task_offer = await self._post_task_offer(task_description, required_capabilities or [])
        if enable_replay:
            await self._checkpoint(CheckpointType.TASK_POST, {"task_offer_id": str(task_offer.id)})

        # Step 2: Run auction with recommendations
        if recommendations and recommendations["recommended_agents"]:
            auction_result = await self.auctioneer.run_auction(
                task_offer,
                self.agents,
                recommended_agents=recommendations["recommended_agents"],
                recommendation_boost=0.2,
            )
        else:
            auction_result = await self.auctioneer.run_auction(task_offer, self.agents)
        
        if enable_replay:
            await self._checkpoint(
                CheckpointType.BID_AWARD,
                {"winner": auction_result.winner.agent_name if auction_result.winner else None},
            )

        if auction_result.winner is None:
            logger.warning("swarm.no_bids", task=task_description[:50])
            return {"error": "No agents bid on this task", "task": task_description}

        # Step 3: Route winner to model tier
        winner_agent = self._get_agent(auction_result.winner.agent_name)
        if winner_agent is None:
            return {"error": f"Winner agent '{auction_result.winner.agent_name}' not found"}

        tier, rationale = await self.router.route({"description": task_description})
        winner_agent.model = tier.value
        if enable_replay:
            await self._checkpoint(CheckpointType.ROUTING_DECISION, {"tier": tier.value, "rationale": rationale})

        # Step 4: Execute winner with guardrails
        try:
            # Enforce guardrails on task content
            task_content = {"description": task_description, "required_capabilities": required_capabilities or []}
            task_content = await self.guardrails.check_trace_write(task_content, winner_agent.name)

            # Execute
            result = await winner_agent.execute(task_content, context_traces=[])

            # Post finding
            await winner_agent.post_finding(task_offer.id, result)
            
            # Update pheromone field if enabled
            if self._pheromone_enabled and self.pheromone_field:
                agent_idx = self.agents.index(winner_agent)
                x = (agent_idx * 10) % self.pheromone_field.shape[1]
                y = (agent_idx * 10) // self.pheromone_field.shape[1]
                
                # Deposit based on success/failure (Fix #3 partial)
                if "error" not in result:
                    self.pheromone_field.deposit("recruitment", (x, y), strength=0.8)
                else:
                    self.pheromone_field.deposit("alarm", (x, y), strength=0.6)
                
                logger.debug("swarm.pheromone_deposit", agent=winner_agent.name, position=(x, y), success="error" not in result)
            
            # Record colony outcome for exploration manager
            if self.exploration_manager:
                success = "error" not in result
                self.exploration_manager.record_colony_outcome(success)

        except Exception as exc:
            logger.error("swarm.execution_error", agent=winner_agent.name, error=str(exc))
            result = {"error": str(exc)}
            
            # Record failure
            if self.exploration_manager:
                self.exploration_manager.record_colony_outcome(False)
            
            # Deposit alarm pheromone on failure
            if self._pheromone_enabled and self.pheromone_field:
                agent_idx = self.agents.index(winner_agent)
                x = (agent_idx * 10) % self.pheromone_field.shape[1]
                y = (agent_idx * 10) // self.pheromone_field.shape[1]
                self.pheromone_field.deposit("alarm", (x, y), strength=0.8)

        # Step 5: Collect partial contributions from losers
        await self._collect_partial_contributions(auction_result, task_offer)

        # Step 6: Update pheromone fields (diffusion + evaporation)
        if self._pheromone_enabled and self.pheromone_field:
            self.pheromone_field.step_all()

        # Step 7: Compute metrics
        elapsed = time.monotonic() - start_time
        cost_estimate = auction_result.winner.estimated_cost if auction_result.winner else 0.0
        success = "error" not in result

        # NEW: Learn from task execution (Fix #1)
        if self._memory_enabled and self.memory_store and self.knowledge:
            try:
                # Store in memory
                await self.memory_store.store_task_memory(
                    task_id=task_offer.id,
                    task_description=task_description,
                    agents_involved=[winner_agent.name],
                    outcome=result,
                    duration_sec=elapsed,
                    cost_usd=cost_estimate,
                    success=success,
                )
                
                # Learn patterns, insights, capabilities
                discoveries = self.knowledge.learn_from_task(
                    task_id=str(task_offer.id),
                    description=task_description,
                    agents=[winner_agent.name],
                    outcome=result,
                    success=success,
                    duration=elapsed,
                    metadata={"cost": cost_estimate},
                )
                
                # Store discovered patterns
                for pattern in discoveries["patterns"]:
                    await self.memory_store.store_pattern(
                        pattern_name=pattern.name,
                        description=pattern.description,
                        success_rate=pattern.success_rate,
                        usage_count=pattern.usage_count,
                        agents_involved=pattern.agents_involved,
                    )
                
                # Log discoveries
                if discoveries["patterns"] or discoveries["insights"] or discoveries["capabilities"]:
                    logger.info(
                        "swarm.knowledge_discovered",
                        patterns=len(discoveries["patterns"]),
                        insights=len(discoveries["insights"]),
                        capabilities=len(discoveries["capabilities"]),
                    )
            except Exception as exc:
                logger.error("swarm.knowledge_learning_failed", error=str(exc))

        final_result = {
            "task": task_description,
            "winner": auction_result.winner.agent_name if auction_result.winner else None,
            "result": result,
            "cost_usd": cost_estimate,
            "latency_sec": elapsed,
            "bids": len(auction_result.all_bids),
            "run_id": str(self._run_id),
            "success": success,
        }

        logger.info(
            "swarm.execute_task.complete",
            winner=auction_result.winner.agent_name if auction_result.winner else None,
            latency=round(elapsed, 2),
            success=success,
        )
        return final_result

    async def _post_task_offer(self, description: str, required_capabilities: list[str]) -> Trace:
        """Post a TaskOffer trace to the blackboard."""
        trace = Trace(
            type=TraceType.TASK_OFFER,
            content={
                "description": description,
                "required_capabilities": required_capabilities,
            },
            posted_by="swarm",
        )
        await self.blackboard.post(trace)
        return trace

    async def _collect_partial_contributions(self, auction_result: AuctionResult, task_offer: Trace) -> None:
        """Collect partial contributions from losing bidders and enable peer learning (Fix #5)."""
        
        # Get winner's result for peer learning
        winner_result = None
        if auction_result.winner:
            # Find winner's finding trace
            findings = await self.blackboard.find_by_type(TraceType.FINDING)
            for finding in findings:
                if finding.content.get("task_offer_id") == str(task_offer.id):
                    winner_result = finding.content.get("result")
                    break
        
        # Share with losers
        for loser_bid in auction_result.losers:
            loser_agent = self._get_agent(loser_bid.agent_name)
            if loser_agent is None:
                continue

            try:
                # Losers can post partial contributions asynchronously
                contribution = {"note": f"Lost bid but willing to contribute"}
                await loser_agent.post_partial_contribution(task_offer.id, contribution)
                
                # NEW: Loser learns from winner (Fix #5)
                if winner_result and auction_result.winner:
                    await loser_agent.learn_from_peer(
                        task=task_offer.content,
                        peer_result=winner_result,
                        peer_name=auction_result.winner.agent_name,
                    )
            except Exception as exc:
                logger.error("swarm.partial_contribution_error", agent=loser_agent.name, error=str(exc))

    def _get_agent(self, name: str) -> StigmergicAgent | None:
        """Retrieve an agent by name."""
        for agent in self.agents:
            if agent.name == name:
                return agent
        return None

    # ------------------------------------------------------------------
    # Replay support
    # ------------------------------------------------------------------

    async def _checkpoint(self, type: CheckpointType, metadata: dict[str, Any]) -> None:
        """Record a checkpoint in the current timeline."""
        if self.timeline is None:
            return

        # Capture blackboard snapshot
        snapshot = await self.blackboard.snapshot()
        blackboard_data = {"traces": [t.summary() for t in snapshot]}

        checkpoint = Checkpoint(
            run_id=self._run_id or uuid4(),
            type=type,
            blackboard_snapshot=blackboard_data,
            metadata=metadata,
        )
        self.timeline.append(checkpoint)

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    async def stats(self) -> dict[str, Any]:
        """Return comprehensive swarm statistics."""
        bb_stats = await self.blackboard.stats()
        router_stats = self.router.stats()
        guardrail_stats = self.guardrails.stats()
        spectral_stats = self.spectral_op.stats()

        agent_stats = [a.stats() for a in self.agents]
        
        # Pheromone field stats
        pheromone_stats = None
        if self._pheromone_enabled and self.pheromone_field:
            pheromone_stats = self.pheromone_field.stats()
        
        # Exploration stats
        exploration_stats = None
        if self.exploration_manager:
            exploration_stats = self.exploration_manager.stats()
        
        # Memory stats (NEW - Fix #1)
        memory_stats = None
        knowledge_stats = None
        if self._memory_enabled:
            if self.memory_store:
                memory_stats = self.memory_store.stats()
            if self.knowledge:
                knowledge_stats = self.knowledge.stats()

        return {
            "name": self.name,
            "agents": len(self.agents),
            "blackboard": bb_stats,
            "router": router_stats,
            "guardrails": guardrail_stats,
            "spectral": spectral_stats,
            "pheromone_field": pheromone_stats,
            "exploration": exploration_stats,
            "memory_store": memory_stats,
            "knowledge_compounding": knowledge_stats,
            "agent_details": agent_stats,
            "auctions": len(self.auctioneer.get_history()),
        }

    def __repr__(self) -> str:
        return f"Swarm(name={self.name!r}, agents={len(self.agents)})"
