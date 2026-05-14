"""
Stigmergic Blackboard — Core implementation.

The blackboard is the shared memory substrate of StigmergicSwarm. Agents post
typed traces; the blackboard manages pheromone decay, evaporation, and provides
rich query primitives including spectral neighborhood lookup.

Architecture lineage:
    Hayes-Roth (1985) "A Blackboard Architecture for Control"
    Dorigo & Stützle (2004) "Ant Colony Optimization" — pheromone model
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from uuid import UUID

import structlog

from .swarm_intelligence import SwarmIntelligence
from .trace import Trace, TraceType

if TYPE_CHECKING:
    from ..spectral.operator import SpectralStigmergicOperator

logger = structlog.get_logger(__name__)


class Blackboard:
    """Thread-safe stigmergic blackboard with pheromone lifecycle management.

    The blackboard stores typed traces and provides query primitives for agents
    to discover relevant work. Pheromone decay and evaporation run automatically
    in the background.

    Key query methods:
        find_by_type(type): All active traces of a given type.
        find_by_capability(cap): Traces whose required_capabilities intersect.
        find_hottest(n): Top-N traces by current pheromone strength.
        find_recent(window): Traces posted within the last `window` seconds.
        find_spectral_neighbors(trace_id, k): Semantically similar traces via
            the spectral layer (requires SpectralStigmergicOperator attached).

    Attributes:
        _traces: UUID → Trace mapping (all live traces).
        _type_index: TraceType → set of UUIDs for fast type queries.
        _agent_index: agent_name → set of UUIDs for per-agent queries.
        _spectral_op: Optional attached SpectralStigmergicOperator.
        _eviction_interval: Seconds between background eviction sweeps.
        _lock: asyncio.Lock for concurrent access safety.
    """

    def __init__(
        self,
        eviction_interval: float = 30.0,
        spectral_op: "SpectralStigmergicOperator | None" = None,
        enable_swarm_intelligence: bool = True,
    ) -> None:
        self._traces: dict[UUID, Trace] = {}
        self._type_index: dict[TraceType, set[UUID]] = defaultdict(set)
        self._agent_index: dict[str, set[UUID]] = defaultdict(set)
        self._spectral_op = spectral_op
        self._eviction_interval = eviction_interval
        self._lock = asyncio.Lock()
        self._eviction_task: asyncio.Task | None = None
        self._event_log: list[dict[str, Any]] = []  # Audit trail
        
        # Swarm intelligence (inspired by ant collective decision-making)
        self._swarm_intelligence = SwarmIntelligence() if enable_swarm_intelligence else None
        self._environment_condition = "normal"  # Current blackboard "weather"

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start background eviction loop. Call once after event loop is running."""
        if self._eviction_task is None or self._eviction_task.done():
            self._eviction_task = asyncio.create_task(self._eviction_loop())
            logger.info("blackboard.started", eviction_interval=self._eviction_interval)

    async def stop(self) -> None:
        """Stop background eviction loop."""
        if self._eviction_task and not self._eviction_task.done():
            self._eviction_task.cancel()
            try:
                await self._eviction_task
            except asyncio.CancelledError:
                pass
        logger.info("blackboard.stopped")

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    async def post(self, trace: Trace) -> UUID:
        """Post a trace to the blackboard with duplicate detection.

        Args:
            trace: The trace to post.

        Returns:
            The UUID of the posted trace (or existing duplicate).
        """
        # NEW: Check for duplicate tasks (Fix #2)
        if trace.type == TraceType.TASK_OFFER:
            description = trace.content.get("description", "")
            if description:
                similar = await self._find_similar_tasks(description, threshold=0.85)
                
                if similar:
                    existing = similar[0]
                    logger.info(
                        "blackboard.duplicate_task_detected",
                        new_task=description[:50],
                        existing_id=str(existing.id)[:8],
                    )
                    
                    # Reinforce existing task instead of creating duplicate
                    await self.reinforce(existing.id, delta=0.3, by="deduplication")
                    
                    # Add audit event
                    self._audit(
                        "duplicate_prevented",
                        new_description=description[:100],
                        existing_id=str(existing.id),
                    )
                    
                    return existing.id
        
        # Normal post logic
        async with self._lock:
            self._traces[trace.id] = trace
            self._type_index[trace.type].add(trace.id)
            self._agent_index[trace.posted_by].add(trace.id)

        # Notify spectral layer asynchronously (non-blocking)
        if self._spectral_op is not None:
            asyncio.create_task(self._spectral_op.on_trace_posted(trace))

        self._audit("post", trace_id=str(trace.id), type=trace.type.value, posted_by=trace.posted_by)
        logger.debug(
            "blackboard.post",
            trace_id=str(trace.id)[:8],
            type=trace.type.value,
            posted_by=trace.posted_by,
            pheromone=trace.pheromone,
        )
        return trace.id

    async def reinforce(self, trace_id: UUID, delta: float = 0.1, by: str = "unknown") -> bool:
        """Reinforce a trace's pheromone (another agent acted on it).

        Inspired by ant trail reinforcement: when multiple ants follow the same
        path, the pheromone trail strengthens, creating collective convergence
        on optimal solutions (80% faster than random searching).

        Args:
            trace_id: UUID of the trace to reinforce.
            delta: Pheromone increment (default 0.1).
            by: Name of the reinforcing agent (for audit).

        Returns:
            True if the trace was found and reinforced, False otherwise.
        """
        async with self._lock:
            trace = self._traces.get(trace_id)
            if trace is None:
                return False
            trace.reinforce(delta, by=by)
            
            # Check for convergence (swarm intelligence)
            if self._swarm_intelligence and len(trace.interacting_agents) >= 3:
                self._swarm_intelligence.record_decision(
                    trace_id=trace_id,
                    agents=trace.interacting_agents,
                    outcome="convergence",
                    success_score=trace.current_pheromone(),
                )

        if self._spectral_op is not None:
            asyncio.create_task(self._spectral_op.propagate(trace_id, delta))

        self._audit("reinforce", trace_id=str(trace_id), delta=delta, by=by)
        return True

    async def evict(self, trace_id: UUID) -> bool:
        """Manually evict a trace from the blackboard.

        Args:
            trace_id: UUID of the trace to remove.

        Returns:
            True if the trace was found and removed.
        """
        async with self._lock:
            trace = self._traces.pop(trace_id, None)
            if trace is None:
                return False
            self._type_index[trace.type].discard(trace_id)
            self._agent_index[trace.posted_by].discard(trace_id)

        if self._spectral_op is not None:
            asyncio.create_task(self._spectral_op.on_trace_evicted(trace_id))

        self._audit("evict", trace_id=str(trace_id))
        return True

    # ------------------------------------------------------------------
    # Query operations
    # ------------------------------------------------------------------

    async def find_by_type(self, trace_type: TraceType) -> list[Trace]:
        """Return all active traces of the given type, sorted by pheromone descending."""
        async with self._lock:
            ids = self._type_index.get(trace_type, set()).copy()

        traces = [self._traces[tid] for tid in ids if tid in self._traces]
        active = [t for t in traces if t.is_active()]
        return sorted(active, key=lambda t: t.current_pheromone(), reverse=True)

    async def find_by_capability(self, capability: str) -> list[Trace]:
        """Return active task_offer traces that require the given capability."""
        async with self._lock:
            ids = self._type_index.get(TraceType.TASK_OFFER, set()).copy()

        result = []
        for tid in ids:
            trace = self._traces.get(tid)
            if trace is None or not trace.is_active():
                continue
            required = trace.content.get("required_capabilities", [])
            if capability in required:
                result.append(trace)

        return sorted(result, key=lambda t: t.current_pheromone(), reverse=True)

    async def find_hottest(self, n: int = 10) -> list[Trace]:
        """Return the top-N active traces by current pheromone strength.

        Args:
            n: Maximum number of traces to return.
        """
        async with self._lock:
            all_traces = list(self._traces.values())

        active = [t for t in all_traces if t.is_active()]
        return sorted(active, key=lambda t: t.current_pheromone(), reverse=True)[:n]

    async def find_recent(self, window_seconds: float = 60.0) -> list[Trace]:
        """Return active traces posted within the last `window_seconds` seconds.

        Args:
            window_seconds: Lookback window in seconds.
        """
        cutoff = datetime.now(timezone.utc).timestamp() - window_seconds
        async with self._lock:
            all_traces = list(self._traces.values())

        result = [
            t for t in all_traces
            if t.is_active() and t.created_at.timestamp() >= cutoff
        ]
        return sorted(result, key=lambda t: t.created_at, reverse=True)

    async def find_by_agent(self, agent_name: str) -> list[Trace]:
        """Return all active traces posted by a specific agent."""
        async with self._lock:
            ids = self._agent_index.get(agent_name, set()).copy()

        traces = [self._traces[tid] for tid in ids if tid in self._traces]
        return [t for t in traces if t.is_active()]

    async def find_spectral_neighbors(self, trace_id: UUID, k: int = 5) -> list[tuple[Trace, float]]:
        """Return the k nearest semantic neighbors of a trace.

        Requires a SpectralStigmergicOperator to be attached. Returns an empty
        list if the spectral layer is not configured or the trace has no embedding.

        Args:
            trace_id: UUID of the reference trace.
            k: Number of neighbors to return.

        Returns:
            List of (trace, similarity_score) tuples, sorted by similarity descending.
        """
        if self._spectral_op is None:
            logger.warning("blackboard.spectral_neighbors.no_operator")
            return []

        return await self._spectral_op.get_neighbors(trace_id, k)
    
    async def _find_similar_tasks(
        self,
        description: str,
        threshold: float = 0.85,
    ) -> list[Trace]:
        """Find similar active task offers using semantic similarity (Fix #2).
        
        Args:
            description: Task description to compare
            threshold: Similarity threshold [0,1]
        
        Returns:
            List of similar active task offers
        """
        # Get all active task offers
        async with self._lock:
            task_ids = self._type_index.get(TraceType.TASK_OFFER, set()).copy()
        
        active_tasks = [
            self._traces[tid] for tid in task_ids
            if tid in self._traces and self._traces[tid].is_active()
        ]
        
        if not active_tasks:
            return []
        
        # Simple keyword-based similarity (fast fallback)
        # In production, use spectral operator for semantic similarity
        desc_words = set(description.lower().split())
        
        similar = []
        for task in active_tasks:
            task_desc = task.content.get("description", "")
            task_words = set(task_desc.lower().split())
            
            # Jaccard similarity
            if desc_words and task_words:
                intersection = len(desc_words & task_words)
                union = len(desc_words | task_words)
                similarity = intersection / union if union > 0 else 0.0
                
                if similarity >= threshold:
                    similar.append((task, similarity))
        
        # Sort by similarity descending
        similar.sort(key=lambda x: x[1], reverse=True)
        return [t for t, _ in similar]

    async def get(self, trace_id: UUID) -> Trace | None:
        """Retrieve a specific trace by ID."""
        async with self._lock:
            return self._traces.get(trace_id)

    async def snapshot(self) -> list[Trace]:
        """Return a snapshot of all currently active traces."""
        async with self._lock:
            all_traces = list(self._traces.values())
        return [t for t in all_traces if t.is_active()]

    async def stats(self) -> dict[str, Any]:
        """Return blackboard statistics for monitoring and dashboards."""
        async with self._lock:
            total = len(self._traces)
            by_type = {t.value: len(ids) for t, ids in self._type_index.items()}
            active_traces = [tr for tr in self._traces.values() if tr.is_active()]

        pheromones = [t.current_pheromone() for t in active_traces]
        
        # Count deduplication events (Fix #2)
        dedup_events = [e for e in self._event_log if e.get("event") == "duplicate_prevented"]
        
        stats = {
            "total_traces": total,
            "active_traces": len(active_traces),
            "by_type": by_type,
            "avg_pheromone": sum(pheromones) / len(pheromones) if pheromones else 0.0,
            "max_pheromone": max(pheromones) if pheromones else 0.0,
            "audit_events": len(self._event_log),
            "environment": self._environment_condition,
            "duplicates_prevented": len(dedup_events),
            "deduplication_rate": len(dedup_events) / max(1, total) if total > 0 else 0.0,
        }
        
        # Add swarm intelligence stats
        if self._swarm_intelligence:
            stats["swarm_intelligence"] = self._swarm_intelligence.stats()
        
        return stats

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _eviction_loop(self) -> None:
        """Background task: sweep for evaporated/expired traces."""
        while True:
            try:
                await asyncio.sleep(self._eviction_interval)
                await self._sweep()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error("blackboard.eviction_error", error=str(exc))

    async def _sweep(self) -> int:
        """Remove all evaporated or expired traces. Returns count removed."""
        to_remove: list[UUID] = []

        async with self._lock:
            for tid, trace in list(self._traces.items()):
                if not trace.is_active():
                    to_remove.append(tid)

            for tid in to_remove:
                trace = self._traces.pop(tid, None)
                if trace:
                    self._type_index[trace.type].discard(tid)
                    self._agent_index[trace.posted_by].discard(tid)

        if to_remove:
            logger.debug("blackboard.sweep", evicted=len(to_remove))
            if self._spectral_op is not None:
                for tid in to_remove:
                    asyncio.create_task(self._spectral_op.on_trace_evicted(tid))

        return len(to_remove)

    def _audit(self, event: str, **kwargs: Any) -> None:
        """Append a structured audit event."""
        self._event_log.append({
            "event": event,
            "ts": time.time(),
            **kwargs,
        })

    def attach_spectral_operator(self, op: "SpectralStigmergicOperator") -> None:
        """Attach a SpectralStigmergicOperator to enable spectral queries."""
        self._spectral_op = op
        logger.info("blackboard.spectral_operator_attached")
    
    def set_environment(self, condition: str) -> None:
        """Set the blackboard environmental condition.
        
        Inspired by carpenter ants adapting alarm pheromones to weather:
        - normal: Standard decay rates
        - high_activity: 20% faster decay (many agents active)
        - low_activity: 30% slower decay (few agents active)
        - critical: 40% faster decay (urgent tasks)
        - stable: 50% slower decay (long-term planning)
        
        Args:
            condition: One of: normal, high_activity, low_activity, critical, stable
        """
        valid_conditions = {"normal", "high_activity", "low_activity", "critical", "stable"}
        if condition not in valid_conditions:
            logger.warning("blackboard.invalid_environment", condition=condition)
            return
        
        self._environment_condition = condition
        
        # Update all active traces
        for trace in self._traces.values():
            if trace.is_active():
                trace.environment = condition
        
        logger.info("blackboard.environment_changed", condition=condition)
    
    def get_swarm_intelligence(self) -> SwarmIntelligence | None:
        """Return the swarm intelligence tracker."""
        return self._swarm_intelligence

    def get_audit_log(self) -> list[dict[str, Any]]:
        """Return the full audit log (structured JSONL-compatible dicts)."""
        return list(self._event_log)

    def __repr__(self) -> str:
        return f"Blackboard(traces={len(self._traces)}, spectral={'yes' if self._spectral_op else 'no'})"
