"""Stigmergic Blackboard — shared pheromone-bearing trace substrate.

Inspired by ant communication:
- Chemical dictionary: 40+ unique pheromones in Argentine ants
- Environmental adaptation: Carpenter ants' 30% faster decay in humidity
- Dynamic feedback: Swarm intelligence converges 80% faster than random
- Physical interaction: Antennal contact for colony cohesion
"""

from .core import Blackboard
from .pheromone_field import MultiChannelPheromones, PheromoneField
from .swarm_intelligence import SwarmIntelligence
from .trace import EnvironmentCondition, Trace, TraceType, PHEROMONE_FLOOR, REINFORCEMENT_DELTA

__all__ = [
    "Blackboard",
    "Trace",
    "TraceType",
    "EnvironmentCondition",
    "SwarmIntelligence",
    "PheromoneField",
    "MultiChannelPheromones",
    "REINFORCEMENT_DELTA",
    "PHEROMONE_FLOOR",
]
