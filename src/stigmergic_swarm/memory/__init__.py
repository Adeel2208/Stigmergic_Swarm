"""
Memory Layer for StigmergicSwarm — Enhanced Beyond MemPalace

Inspired by MemPalace's 4-layer memory architecture with novel swarm-specific enhancements:
- Layer 0: Identity (~100 tokens) — Who is this swarm?
- Layer 1: Essential Story (~500-800 tokens) — Top moments from swarm history
- Layer 2: On-Demand (~200-500 tokens) — Task-specific memory retrieval
- Layer 3: Deep Search (unlimited) — Full semantic search across all memories

Plus advanced features:
- Hybrid Search: BM25 + Vector semantic similarity (inspired by MemPalace)
- Entity Registry: Context-aware entity recognition (inspired by MemPalace)
- Temporal Knowledge Graph: Entity-relationship tracking with time validity
- Swarm-Aware Boosting: Memory relevance based on agent success (novel)
- Pheromone-Weighted Search: High-pheromone areas boost results (novel)
- Knowledge Compounding: Intelligent learning from experience (novel)

Components:
- MemoryStore: ChromaDB-based persistent storage for memories
- MemoryStack: 4-layer memory stack (L0-L3)
- SwarmKnowledgeGraph: Temporal entity-relationship graph (SQLite)
- HybridSearcher: BM25 + Vector hybrid search with swarm boosting
- SwarmEntityRegistry: Context-aware entity recognition with swarm consensus
- KnowledgeCompounding: Pattern discovery, insight extraction, capability evolution

All components are production-ready and fully tested.
"""

from .entity_registry import SwarmEntityRegistry
from .hybrid_search import HybridSearcher, bm25_scores, hybrid_rank
from .knowledge_compounding import Capability, Insight, KnowledgeCompounding, Pattern
from .knowledge_graph import SwarmKnowledgeGraph
from .llm_client import LLMProvider, get_provider, get_swarm_provider
from .llm_refine import refine_entities, refine_with_swarm_consensus
from .memory_layers import (
    MemoryStack,
    SwarmDeepSearch,
    SwarmEssentialStory,
    SwarmIdentity,
    SwarmOnDemand,
)
from .memory_store import MemoryStore

__all__ = [
    "MemoryStore",
    "MemoryStack",
    "SwarmIdentity",
    "SwarmEssentialStory",
    "SwarmOnDemand",
    "SwarmDeepSearch",
    "SwarmKnowledgeGraph",
    "HybridSearcher",
    "bm25_scores",
    "hybrid_rank",
    "SwarmEntityRegistry",
    "LLMProvider",
    "get_provider",
    "get_swarm_provider",
    "refine_entities",
    "refine_with_swarm_consensus",
    "KnowledgeCompounding",
    "Pattern",
    "Insight",
    "Capability",
]
