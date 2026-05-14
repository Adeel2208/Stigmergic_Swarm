"""
StigmergicSwarm v0.1

A production-grade multi-agent orchestration framework with emergent coordination,
spectral trace propagation, and counterfactual replay.

Built for the post-static-topology era of LLM agents.

References:
    - Grassé (1959): Stigmergy in termite construction
    - Dorigo & Stützle (2004): Ant Colony Optimization
    - Hayes-Roth (1985): Blackboard Architecture for Control
    - Smith (1980): Contract Net Protocol
    - Shuman et al. (2013): Signal Processing on Graphs
    - Dietterich (2000): Ensemble Methods in Machine Learning
"""

from dotenv import load_dotenv

load_dotenv(override=True)

from .blackboard.core import Blackboard  # noqa: E402
from .blackboard.trace import Trace, TraceType  # noqa: E402
from .agent.base import StigmergicAgent  # noqa: E402
from .agent.capabilities import Capability  # noqa: E402
from .contract_net.auctioneer import Auctioneer, AuctionStrategy  # noqa: E402
from .contract_net.bid import Bid  # noqa: E402
from .execution.parallel import fan_out, ensemble, debate  # noqa: E402
from .routing.tiered_router import TieredRouter, ModelTier  # noqa: E402
from .guardrails.engine import GuardrailEngine  # noqa: E402
from .spectral.operator import SpectralStigmergicOperator  # noqa: E402
from .replay.timeline import Timeline, Checkpoint  # noqa: E402
from .replay.replayer import Replayer  # noqa: E402
from .swarm import Swarm  # noqa: E402

__version__ = "0.1.0"
__all__ = [
    # Core
    "Swarm",
    "StigmergicAgent",
    "Capability",
    # Blackboard
    "Blackboard",
    "Trace",
    "TraceType",
    # Contract-Net
    "Auctioneer",
    "AuctionStrategy",
    "Bid",
    # Execution primitives
    "fan_out",
    "ensemble",
    "debate",
    # Routing
    "TieredRouter",
    "ModelTier",
    # Guardrails
    "GuardrailEngine",
    # Spectral
    "SpectralStigmergicOperator",
    # Replay
    "Timeline",
    "Checkpoint",
    "Replayer",
]
