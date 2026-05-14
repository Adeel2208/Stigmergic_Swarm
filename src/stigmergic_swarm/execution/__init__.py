"""Parallel execution primitives."""

from .parallel import (
    average_confidence_aggregator,
    concatenate_aggregator,
    debate,
    ensemble,
    fan_out,
    majority_vote_aggregator,
)

__all__ = [
    "fan_out",
    "ensemble",
    "debate",
    "majority_vote_aggregator",
    "average_confidence_aggregator",
    "concatenate_aggregator",
]
