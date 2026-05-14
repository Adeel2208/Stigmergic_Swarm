"""
Tests for the Contract-Net Protocol implementation.

Run with: pytest tests/test_contract_net.py
"""

import pytest

from stigmergic_swarm.agent.base import StigmergicAgent
from stigmergic_swarm.agent.capabilities import Capability
from stigmergic_swarm.blackboard.trace import Trace, TraceType
from stigmergic_swarm.contract_net.auctioneer import Auctioneer, AuctionStrategy
from stigmergic_swarm.contract_net.bid import Bid


class MockAgent(StigmergicAgent):
    """Mock agent for testing."""

    @property
    def system_prompt(self) -> str:
        return "Mock agent"

    async def execute(self, task_content, context_traces):
        return {"result": "mock"}


@pytest.mark.asyncio
async def test_bid_creation():
    """Test creating a bid."""
    agent = MockAgent(name="TestAgent", capabilities=[Capability.STATIC_ANALYSIS])

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={"required_capabilities": ["static_analysis"]},
        posted_by="Swarm",
    )

    bid = agent.make_bid(task_offer)

    assert bid is not None
    assert bid.agent_name == "TestAgent"
    assert bid.confidence > 0.0
    assert bid.estimated_cost >= 0.0
    assert bid.estimated_latency >= 0.0


@pytest.mark.asyncio
async def test_bid_ineligible():
    """Test that agents don't bid on tasks they can't handle."""
    agent = MockAgent(name="TestAgent", capabilities=[Capability.STATIC_ANALYSIS])

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={"required_capabilities": ["security_scan"]},  # Different capability
        posted_by="Swarm",
    )

    bid = agent.make_bid(task_offer)
    assert bid is None


@pytest.mark.asyncio
async def test_auction_no_bids():
    """Test auction with no eligible agents."""
    auctioneer = Auctioneer()

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={"required_capabilities": ["nonexistent_capability"]},
        posted_by="Swarm",
    )

    agents = [
        MockAgent(name="Agent1", capabilities=[Capability.STATIC_ANALYSIS]),
        MockAgent(name="Agent2", capabilities=[Capability.SECURITY_SCAN]),
    ]

    result = await auctioneer.run_auction(task_offer, agents)

    assert result.winner is None
    assert len(result.all_bids) == 0


@pytest.mark.asyncio
async def test_auction_single_bidder():
    """Test auction with single eligible agent."""
    auctioneer = Auctioneer()

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={"required_capabilities": ["static_analysis"]},
        posted_by="Swarm",
    )

    agents = [
        MockAgent(name="Agent1", capabilities=[Capability.STATIC_ANALYSIS]),
        MockAgent(name="Agent2", capabilities=[Capability.SECURITY_SCAN]),
    ]

    result = await auctioneer.run_auction(task_offer, agents)

    assert result.winner is not None
    assert result.winner.agent_name == "Agent1"
    assert len(result.all_bids) == 1


@pytest.mark.asyncio
async def test_auction_multiple_bidders():
    """Test auction with multiple eligible agents."""
    auctioneer = Auctioneer(strategy=AuctionStrategy.MAX_CONFIDENCE)

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={"required_capabilities": ["static_analysis"]},
        posted_by="Swarm",
    )

    agents = [
        MockAgent(name="Agent1", capabilities=[Capability.STATIC_ANALYSIS]),
        MockAgent(name="Agent2", capabilities=[Capability.STATIC_ANALYSIS, Capability.COMPLEXITY_ANALYSIS]),
        MockAgent(name="Agent3", capabilities=[Capability.STATIC_ANALYSIS]),
    ]

    result = await auctioneer.run_auction(task_offer, agents)

    assert result.winner is not None
    assert len(result.all_bids) == 3
    assert len(result.losers) == 2


@pytest.mark.asyncio
async def test_auction_strategy_max_confidence():
    """Test MaxConfidence auction strategy."""
    auctioneer = Auctioneer(strategy=AuctionStrategy.MAX_CONFIDENCE)

    # Create bids with different confidence levels
    bids = [
        Bid(
            agent_name="Agent1",
            task_offer_id=task_offer.id,
            confidence=0.5,
            estimated_cost=1.0,
            estimated_latency=5.0,
        ),
        Bid(
            agent_name="Agent2",
            task_offer_id=task_offer.id,
            confidence=0.9,
            estimated_cost=2.0,
            estimated_latency=10.0,
        ),
        Bid(
            agent_name="Agent3",
            task_offer_id=task_offer.id,
            confidence=0.7,
            estimated_cost=0.5,
            estimated_latency=3.0,
        ),
    ]

    winner = auctioneer._select_winner(bids)
    assert winner.agent_name == "Agent2"  # Highest confidence


@pytest.mark.asyncio
async def test_auction_strategy_max_confidence_per_dollar():
    """Test MaxConfidencePerDollar auction strategy."""
    auctioneer = Auctioneer(strategy=AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR)

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={},
        posted_by="Swarm",
    )

    bids = [
        Bid(
            agent_name="Agent1",
            task_offer_id=task_offer.id,
            confidence=0.5,
            estimated_cost=1.0,
            estimated_latency=5.0,
        ),  # 0.5 / 1.0 = 0.5
        Bid(
            agent_name="Agent2",
            task_offer_id=task_offer.id,
            confidence=0.7,
            estimated_cost=0.5,
            estimated_latency=3.0,
        ),  # 0.7 / 0.5 = 1.4 (best)
        Bid(
            agent_name="Agent3",
            task_offer_id=task_offer.id,
            confidence=0.9,
            estimated_cost=2.0,
            estimated_latency=10.0,
        ),  # 0.9 / 2.0 = 0.45
    ]

    winner = auctioneer._select_winner(bids)
    assert winner.agent_name == "Agent2"  # Best confidence per dollar


@pytest.mark.asyncio
async def test_auction_strategy_min_latency():
    """Test MinLatency auction strategy."""
    auctioneer = Auctioneer(strategy=AuctionStrategy.MIN_LATENCY)

    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={},
        posted_by="Swarm",
    )

    bids = [
        Bid(
            agent_name="Agent1",
            task_offer_id=task_offer.id,
            confidence=0.5,
            estimated_cost=1.0,
            estimated_latency=10.0,
        ),
        Bid(
            agent_name="Agent2",
            task_offer_id=task_offer.id,
            confidence=0.7,
            estimated_cost=2.0,
            estimated_latency=3.0,
        ),  # Fastest
        Bid(
            agent_name="Agent3",
            task_offer_id=task_offer.id,
            confidence=0.9,
            estimated_cost=0.5,
            estimated_latency=7.0,
        ),
    ]

    winner = auctioneer._select_winner(bids)
    assert winner.agent_name == "Agent2"  # Lowest latency


@pytest.mark.asyncio
async def test_bid_scoring():
    """Test bid scoring functions."""
    task_offer = Trace(
        type=TraceType.TASK_OFFER,
        content={},
        posted_by="Swarm",
    )

    bid = Bid(
        agent_name="TestAgent",
        task_offer_id=task_offer.id,
        confidence=0.8,
        estimated_cost=2.0,
        estimated_latency=5.0,
    )

    # Test scoring functions
    assert bid.score_max_confidence() == 0.8
    assert bid.score_max_confidence_per_dollar() == 0.8 / 2.0
    assert bid.score_min_latency() == -5.0  # Negated for sorting


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
