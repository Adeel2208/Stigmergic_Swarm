"""
Contract-Net Protocol — Auctioneer.

The Auctioneer collects bids for a TaskOffer and selects a winner using a
configurable strategy. Losing bidders are notified so they can post
PartialContribution traces.

Reference:
    Smith (1980) "The Contract Net Protocol: High-Level Communication
    and Control in a Distributed Problem Solver"
"""

from __future__ import annotations

import asyncio
import logging
import time
from enum import Enum
from typing import TYPE_CHECKING, Any
from uuid import UUID

import structlog

from ..blackboard.trace import Trace, TraceType
from .bid import Bid

if TYPE_CHECKING:
    from ..agent.base import StigmergicAgent
    from ..blackboard.core import Blackboard

logger = structlog.get_logger(__name__)


class AuctionStrategy(str, Enum):
    """Bid selection strategy for the Auctioneer.

    MAX_CONFIDENCE_PER_DOLLAR: Maximize confidence / cost (default).
    MAX_CONFIDENCE: Maximize raw confidence regardless of cost.
    MIN_LATENCY: Minimize estimated execution time.
    """

    MAX_CONFIDENCE_PER_DOLLAR = "max_confidence_per_dollar"
    MAX_CONFIDENCE = "max_confidence"
    MIN_LATENCY = "min_latency"


class AuctionResult:
    """Result of a completed auction.

    Attributes:
        task_offer_id: UUID of the auctioned TaskOffer.
        winner: The winning Bid, or None if no bids were received.
        all_bids: All submitted bids (including losers).
        strategy: Strategy used for selection.
        elapsed_ms: Time taken to run the auction in milliseconds.
    """

    def __init__(
        self,
        task_offer_id: UUID,
        winner: Bid | None,
        all_bids: list[Bid],
        strategy: AuctionStrategy,
        elapsed_ms: float,
    ) -> None:
        self.task_offer_id = task_offer_id
        self.winner = winner
        self.all_bids = all_bids
        self.losers = [b for b in all_bids if b != winner]
        self.strategy = strategy
        self.elapsed_ms = elapsed_ms

    def __repr__(self) -> str:
        winner_str = self.winner.agent_name if self.winner else "none"
        return (
            f"AuctionResult(task={str(self.task_offer_id)[:8]}…, "
            f"winner={winner_str!r}, bids={len(self.all_bids)}, "
            f"strategy={self.strategy.value}, elapsed={self.elapsed_ms:.1f}ms)"
        )


class Auctioneer:
    """Runs Contract-Net auctions for TaskOffer traces.

    The Auctioneer:
    1. Broadcasts a TaskOffer to all eligible agents.
    2. Collects bids within a deadline.
    3. Selects a winner using the configured strategy.
    4. Notifies losers so they can post PartialContribution traces.
    5. Logs all bidding activity to the blackboard audit trail.

    Attributes:
        strategy: Bid selection strategy.
        bid_timeout: Maximum seconds to wait for bids.
        blackboard: Shared blackboard for posting bid traces.
    """

    def __init__(
        self,
        strategy: AuctionStrategy = AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR,
        bid_timeout: float = 5.0,
        blackboard: "Blackboard | None" = None,
    ) -> None:
        self.strategy = strategy
        self.bid_timeout = bid_timeout
        self.blackboard = blackboard
        self._auction_history: list[AuctionResult] = []

    async def run_auction(
        self,
        task_offer_trace: Trace,
        agents: list["StigmergicAgent"],
        recommended_agents: list[str] | None = None,
        recommendation_boost: float = 0.0,
    ) -> AuctionResult:
        """Run a full auction for a TaskOffer trace.

        Args:
            task_offer_trace: The TaskOffer trace to auction.
            agents: All agents eligible to bid.
            recommended_agents: List of agent names recommended by knowledge compounding (NEW).
            recommendation_boost: Confidence boost for recommended agents (NEW).

        Returns:
            AuctionResult with winner and all bids.
        """
        assert task_offer_trace.type == TraceType.TASK_OFFER, (
            f"Expected TASK_OFFER trace, got {task_offer_trace.type}"
        )

        start = time.monotonic()
        logger.info(
            "auction.start",
            task_id=str(task_offer_trace.id)[:8],
            strategy=self.strategy.value,
            agents=len(agents),
            recommended=len(recommended_agents) if recommended_agents else 0,
        )

        # Collect bids concurrently with timeout
        bids = await self._collect_bids(task_offer_trace, agents)

        # NEW: Boost recommended agents (Fix #1)
        if recommended_agents and recommendation_boost > 0:
            for bid in bids:
                if bid.agent_name in recommended_agents:
                    original_confidence = bid.confidence
                    bid.confidence = min(1.0, bid.confidence * (1.0 + recommendation_boost))
                    logger.debug(
                        "auction.recommendation_boost",
                        agent=bid.agent_name,
                        original=f"{original_confidence:.2f}",
                        boosted=f"{bid.confidence:.2f}",
                    )

        # Select winner
        winner = self._select_winner(bids)

        elapsed_ms = (time.monotonic() - start) * 1000
        result = AuctionResult(
            task_offer_id=task_offer_trace.id,
            winner=winner,
            all_bids=bids,
            strategy=self.strategy,
            elapsed_ms=elapsed_ms,
        )

        # Post bid traces to blackboard
        if self.blackboard is not None:
            await self._post_bid_traces(bids, task_offer_trace)

        # Notify losers
        await self._notify_losers(result, task_offer_trace)

        self._auction_history.append(result)
        logger.info(
            "auction.complete",
            task_id=str(task_offer_trace.id)[:8],
            winner=winner.agent_name if winner else "none",
            bids=len(bids),
            elapsed_ms=round(elapsed_ms, 1),
        )
        return result

    async def _collect_bids(
        self,
        task_offer_trace: Trace,
        agents: list["StigmergicAgent"],
    ) -> list[Bid]:
        """Collect bids from all eligible agents concurrently."""

        async def _get_bid(agent: "StigmergicAgent") -> Bid | None:
            try:
                return await asyncio.wait_for(
                    asyncio.to_thread(agent.make_bid, task_offer_trace),
                    timeout=self.bid_timeout,
                )
            except asyncio.TimeoutError:
                logger.warning("auction.bid_timeout", agent=agent.name)
                return None
            except Exception as exc:
                logger.error("auction.bid_error", agent=agent.name, error=str(exc))
                return None

        results = await asyncio.gather(*[_get_bid(a) for a in agents])
        bids = [b for b in results if b is not None]
        logger.debug("auction.bids_collected", count=len(bids))
        return bids

    def _select_winner(self, bids: list[Bid]) -> Bid | None:
        """Select the winning bid using the configured strategy."""
        if not bids:
            return None

        if self.strategy == AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR:
            return max(bids, key=lambda b: b.score_max_confidence_per_dollar())
        elif self.strategy == AuctionStrategy.MAX_CONFIDENCE:
            return max(bids, key=lambda b: b.score_max_confidence())
        elif self.strategy == AuctionStrategy.MIN_LATENCY:
            return max(bids, key=lambda b: b.score_min_latency())
        else:
            return max(bids, key=lambda b: b.score_max_confidence_per_dollar())

    async def _post_bid_traces(self, bids: list[Bid], task_offer_trace: Trace) -> None:
        """Post Bid traces to the blackboard for audit and spectral analysis."""
        if self.blackboard is None:
            return

        from ..blackboard.trace import Trace as T

        for bid in bids:
            bid_trace = T(
                type=TraceType.BID,
                content={
                    "task_offer_id": str(task_offer_trace.id),
                    "agent_name": bid.agent_name,
                    "confidence": bid.confidence,
                    "estimated_cost": bid.estimated_cost,
                    "estimated_latency": bid.estimated_latency,
                    "capabilities_offered": bid.capabilities_offered,
                },
                posted_by=bid.agent_name,
                pheromone=bid.confidence * 0.3,  # Bids have lower pheromone than findings
            )
            await self.blackboard.post(bid_trace)

    async def _notify_losers(
        self,
        result: AuctionResult,
        task_offer_trace: Trace,
    ) -> None:
        """Notify losing agents so they can post PartialContribution traces."""
        # Losers are tracked in result.losers; the Swarm executor handles
        # calling post_partial_contribution on losing agents.
        # This hook is for future extension (e.g., direct agent callbacks).
        pass

    def get_history(self) -> list[AuctionResult]:
        """Return the full auction history."""
        return list(self._auction_history)

    def __repr__(self) -> str:
        return f"Auctioneer(strategy={self.strategy.value}, auctions={len(self._auction_history)})"
