"""
Memory Store — Persistent storage for swarm memories.

Stores:
- Task execution history
- Agent performance metrics
- Successful patterns
- Failed approaches
- Inter-agent interactions
- Environmental conditions

Uses ChromaDB for semantic search over memories.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not available - memory features will be limited")


class MemoryStore:
    """Persistent memory storage for swarm using ChromaDB.
    
    Memories are stored as documents with embeddings for semantic search.
    Each memory has metadata: timestamp, agents involved, task type, outcome, etc.
    """
    
    def __init__(
        self,
        storage_path: str | None = None,
        collection_name: str = "swarm_memories",
    ) -> None:
        if storage_path is None:
            storage_path = os.path.expanduser("~/.stigmergic_swarm/memory")
        
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.collection_name = collection_name
        self._client = None
        self._collection = None
        
        if CHROMADB_AVAILABLE:
            self._init_chromadb()
        else:
            logger.warning("memory_store.chromadb_unavailable")
    
    def _init_chromadb(self) -> None:
        """Initialize ChromaDB client and collection."""
        try:
            self._client = chromadb.PersistentClient(
                path=str(self.storage_path),
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True,
                ),
            )
            
            # Get or create collection
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "StigmergicSwarm memory store"},
            )
            
            logger.info("memory_store.initialized", path=str(self.storage_path))
        except Exception as exc:
            logger.error("memory_store.init_failed", error=str(exc))
            self._client = None
            self._collection = None
    
    def store_task_memory(
        self,
        task_id: UUID,
        task_description: str,
        agents_involved: list[str],
        outcome: dict[str, Any],
        duration_sec: float,
        cost_usd: float,
        success: bool,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        """Store a memory of a task execution.
        
        Returns:
            Memory ID if stored successfully, None otherwise
        """
        if not CHROMADB_AVAILABLE or self._collection is None:
            return None
        
        # Create memory document
        memory_text = f"""Task: {task_description}
Agents: {', '.join(agents_involved)}
Outcome: {'Success' if success else 'Failure'}
Duration: {duration_sec:.2f}s
Cost: ${cost_usd:.4f}
Result: {json.dumps(outcome, indent=2)}"""
        
        # Create memory ID
        memory_id = f"task_{task_id}_{int(time.time())}"
        
        # Prepare metadata
        memory_metadata = {
            "task_id": str(task_id),
            "task_description": task_description[:500],  # Truncate for metadata
            "agents": ",".join(agents_involved),
            "success": success,
            "duration_sec": duration_sec,
            "cost_usd": cost_usd,
            "timestamp": time.time(),
            "memory_type": "task_execution",
        }
        
        if metadata:
            memory_metadata.update(metadata)
        
        try:
            self._collection.add(
                documents=[memory_text],
                ids=[memory_id],
                metadatas=[memory_metadata],
            )
            logger.debug("memory_store.task_stored", memory_id=memory_id)
            return memory_id
        except Exception as exc:
            logger.error("memory_store.store_failed", error=str(exc))
            return None
    
    def store_agent_interaction(
        self,
        agent_a: str,
        agent_b: str,
        interaction_type: str,
        context: str,
        outcome: str,
    ) -> str | None:
        """Store a memory of agent-to-agent interaction."""
        if not CHROMADB_AVAILABLE or self._collection is None:
            return None
        
        memory_text = f"""Interaction: {agent_a} ↔ {agent_b}
Type: {interaction_type}
Context: {context}
Outcome: {outcome}"""
        
        memory_id = f"interaction_{hashlib.sha256(f'{agent_a}{agent_b}{time.time()}'.encode()).hexdigest()[:16]}"
        
        memory_metadata = {
            "agent_a": agent_a,
            "agent_b": agent_b,
            "interaction_type": interaction_type,
            "timestamp": time.time(),
            "memory_type": "agent_interaction",
        }
        
        try:
            self._collection.add(
                documents=[memory_text],
                ids=[memory_id],
                metadatas=[memory_metadata],
            )
            return memory_id
        except Exception as exc:
            logger.error("memory_store.interaction_store_failed", error=str(exc))
            return None
    
    def store_pattern(
        self,
        pattern_name: str,
        description: str,
        success_rate: float,
        usage_count: int,
        agents_involved: list[str],
    ) -> str | None:
        """Store a successful pattern for future reuse."""
        if not CHROMADB_AVAILABLE or self._collection is None:
            return None
        
        memory_text = f"""Pattern: {pattern_name}
Description: {description}
Success Rate: {success_rate:.2%}
Usage Count: {usage_count}
Agents: {', '.join(agents_involved)}"""
        
        memory_id = f"pattern_{hashlib.sha256(pattern_name.encode()).hexdigest()[:16]}"
        
        memory_metadata = {
            "pattern_name": pattern_name,
            "success_rate": success_rate,
            "usage_count": usage_count,
            "agents": ",".join(agents_involved),
            "timestamp": time.time(),
            "memory_type": "pattern",
        }
        
        try:
            self._collection.upsert(
                documents=[memory_text],
                ids=[memory_id],
                metadatas=[memory_metadata],
            )
            return memory_id
        except Exception as exc:
            logger.error("memory_store.pattern_store_failed", error=str(exc))
            return None
    
    def search_memories(
        self,
        query: str,
        memory_type: str | None = None,
        n_results: int = 5,
        filter_metadata: dict[str, Any] | None = None,
        use_hybrid_search: bool = True,
    ) -> list[dict[str, Any]]:
        """Semantic search over stored memories with optional hybrid search.
        
        Args:
            query: Search query
            memory_type: Filter by memory type (task_execution, agent_interaction, pattern)
            n_results: Number of results to return
            filter_metadata: Additional metadata filters
            use_hybrid_search: Use hybrid BM25+vector search (default True)
            
        Returns:
            List of memory dicts with text, metadata, and similarity score
        """
        if not CHROMADB_AVAILABLE or self._collection is None:
            return []
        
        # Build where filter
        where = {}
        if memory_type:
            where["memory_type"] = memory_type
        if filter_metadata:
            where.update(filter_metadata)
        
        try:
            # Get more results for hybrid re-ranking
            fetch_count = n_results * 3 if use_hybrid_search else n_results
            
            results = self._collection.query(
                query_texts=[query],
                n_results=fetch_count,
                where=where if where else None,
                include=["documents", "metadatas", "distances"],
            )
            
            memories = []
            if results["documents"] and results["documents"][0]:
                for doc, meta, dist in zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0],
                ):
                    memories.append({
                        "text": doc,
                        "metadata": meta,
                        "distance": dist,
                        "similarity": 1.0 - dist,  # Convert distance to similarity
                    })
            
            # Apply hybrid search if enabled
            if use_hybrid_search and memories:
                try:
                    from .hybrid_search import hybrid_rank
                    memories = hybrid_rank(
                        memories,
                        query,
                        vector_weight=0.6,
                        bm25_weight=0.4,
                    )
                except ImportError:
                    logger.debug("hybrid_search not available, using vector-only")
            
            return memories[:n_results]
        except Exception as exc:
            logger.error("memory_store.search_failed", error=str(exc))
            return []
    
    def get_recent_memories(
        self,
        n_results: int = 10,
        memory_type: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get most recent memories."""
        if not CHROMADB_AVAILABLE or self._collection is None:
            return []
        
        where = {}
        if memory_type:
            where["memory_type"] = memory_type
        
        try:
            # Get all and sort by timestamp
            results = self._collection.get(
                where=where if where else None,
                include=["documents", "metadatas"],
                limit=n_results * 2,  # Get more to sort
            )
            
            if not results["documents"]:
                return []
            
            # Sort by timestamp
            memories = []
            for doc, meta in zip(results["documents"], results["metadatas"]):
                memories.append({
                    "text": doc,
                    "metadata": meta,
                    "timestamp": meta.get("timestamp", 0),
                })
            
            memories.sort(key=lambda x: x["timestamp"], reverse=True)
            return memories[:n_results]
        except Exception as exc:
            logger.error("memory_store.recent_failed", error=str(exc))
            return []
    
    def get_successful_patterns(self, min_success_rate: float = 0.7) -> list[dict[str, Any]]:
        """Get patterns with high success rates."""
        if not CHROMADB_AVAILABLE or self._collection is None:
            return []
        
        try:
            results = self._collection.get(
                where={"memory_type": "pattern"},
                include=["documents", "metadatas"],
            )
            
            if not results["documents"]:
                return []
            
            patterns = []
            for doc, meta in zip(results["documents"], results["metadatas"]):
                success_rate = meta.get("success_rate", 0.0)
                if success_rate >= min_success_rate:
                    patterns.append({
                        "text": doc,
                        "metadata": meta,
                        "success_rate": success_rate,
                    })
            
            patterns.sort(key=lambda x: x["success_rate"], reverse=True)
            return patterns
        except Exception as exc:
            logger.error("memory_store.patterns_failed", error=str(exc))
            return []
    
    def stats(self) -> dict[str, Any]:
        """Get memory store statistics."""
        if not CHROMADB_AVAILABLE or self._collection is None:
            return {"available": False}
        
        try:
            total = self._collection.count()
            
            # Count by type
            type_counts = {}
            for mem_type in ["task_execution", "agent_interaction", "pattern"]:
                try:
                    count = len(self._collection.get(
                        where={"memory_type": mem_type},
                        include=[],
                    )["ids"])
                    type_counts[mem_type] = count
                except:
                    type_counts[mem_type] = 0
            
            return {
                "available": True,
                "total_memories": total,
                "by_type": type_counts,
                "storage_path": str(self.storage_path),
            }
        except Exception as exc:
            logger.error("memory_store.stats_failed", error=str(exc))
            return {"available": False, "error": str(exc)}
    
    def clear(self) -> None:
        """Clear all memories (use with caution!)."""
        if not CHROMADB_AVAILABLE or self._client is None:
            return
        
        try:
            self._client.delete_collection(self.collection_name)
            self._collection = self._client.create_collection(
                name=self.collection_name,
                metadata={"description": "StigmergicSwarm memory store"},
            )
            logger.info("memory_store.cleared")
        except Exception as exc:
            logger.error("memory_store.clear_failed", error=str(exc))
