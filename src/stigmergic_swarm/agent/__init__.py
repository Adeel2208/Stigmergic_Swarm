"""StigmergicSwarm agent layer."""

from .base import StigmergicAgent
from .capabilities import Capability
from .exploration import ColonyExplorationManager, ExplorationStrategy, ForagingMode

__all__ = [
    "StigmergicAgent",
    "Capability",
    "ExplorationStrategy",
    "ForagingMode",
    "ColonyExplorationManager",
]
