"""
Hybrid Search — BM25 + Vector Semantic Similarity

Combines keyword matching (BM25) with vector semantic search for superior retrieval.

Inspired by MemPalace's searcher.py but enhanced for swarm intelligence:
- Swarm-aware relevance boosting
- Pheromone-weighted search
- Multi-agent query expansion
- Agent success correlation

Attribution:
- BM25 implementation: Inspired by MemPalace (Okapi-BM25 with Lucene smoothing)
- Hybrid ranking: Inspired by MemPalace (convex combination of scores)
- Novel: Swarm-specific boosting, pheromone integration, agent correlation
"""

from __future__ import annotations

import math
import re
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# Token extraction pattern (2+ char alphanumeric words)
_TOKEN_RE = re.compile(r"\w{2,}", re.UNICODE)


def _tokenize(text: str) -> list[str]:
    """Lowercase + strip to alphanumeric tokens of length ≥ 2.
    
    Tolerates None documents (ChromaDB can return None for empty content).
    """
    if not text:
        return []
    return _TOKEN_RE.findall(text.lower())


def bm25_scores(
    query: str,
    documents: list[str],
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    """Compute Okapi-BM25 scores for query against each document.
    
    IDF uses Lucene/BM25+ smoothed formula: log((N - df + 0.5) / (df + 0.5) + 1)
    This is always non-negative and well-defined for re-ranking candidate sets.
    
    Args:
        query: Search query
        documents: List of document texts
        k1: Term-frequency saturation (1.2-2.0 typical, 1.5 default)
        b: Length normalization (0.0 = none, 1.0 = full, 0.75 default)
        
    Returns:
        List of BM25 scores in same order as documents
        
    Attribution:
        Inspired by MemPalace's _bm25_scores() with identical algorithm
    """
    n_docs = len(documents)
    query_terms = set(_tokenize(query))
    
    if not query_terms or n_docs == 0:
        return [0.0] * n_docs
    
    # Tokenize all documents
    tokenized = [_tokenize(d) for d in documents]
    doc_lens = [len(toks) for toks in tokenized]
    
    if not any(doc_lens):
        return [0.0] * n_docs
    
    avgdl = sum(doc_lens) / n_docs or 1.0
    
    # Document frequency: how many docs contain each query term?
    df = {term: 0 for term in query_terms}
    for toks in tokenized:
        seen = set(toks) & query_terms
        for term in seen:
            df[term] += 1
    
    # IDF with Lucene smoothing
    idf = {
        term: math.log((n_docs - df[term] + 0.5) / (df[term] + 0.5) + 1)
        for term in query_terms
    }
    
    # Score each document
    scores = []
    for toks, dl in zip(tokenized, doc_lens):
        if dl == 0:
            scores.append(0.0)
            continue
        
        # Term frequencies in this document
        tf: dict[str, int] = {}
        for t in toks:
            if t in query_terms:
                tf[t] = tf.get(t, 0) + 1
        
        # BM25 score
        score = 0.0
        for term, freq in tf.items():
            num = freq * (k1 + 1)
            den = freq + k1 * (1 - b + b * dl / avgdl)
            score += idf[term] * num / den
        
        scores.append(score)
    
    return scores


def hybrid_rank(
    results: list[dict[str, Any]],
    query: str,
    vector_weight: float = 0.6,
    bm25_weight: float = 0.4,
    swarm_boost: bool = False,
    agent_success_map: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Re-rank results by convex combination of vector similarity and BM25.
    
    Vector similarity: absolute cosine sim max(0, 1 - distance)
    BM25: min-max normalized within candidate set
    
    Args:
        results: List of result dicts with 'text', 'distance', 'metadata'
        query: Search query
        vector_weight: Weight for vector similarity (default 0.6)
        bm25_weight: Weight for BM25 score (default 0.4)
        swarm_boost: Enable swarm-aware boosting (novel feature)
        agent_success_map: Map of agent_name -> success_rate for boosting
        
    Returns:
        Re-ranked results (mutates in place, returns for convenience)
        
    Attribution:
        Core algorithm inspired by MemPalace's _hybrid_rank()
        Novel: swarm_boost and agent_success_map features
    """
    if not results:
        return results
    
    # Extract documents
    docs = [r.get("text", "") for r in results]
    
    # Compute BM25 scores
    bm25_raw = bm25_scores(query, docs)
    max_bm25 = max(bm25_raw) if bm25_raw else 0.0
    bm25_norm = [s / max_bm25 for s in bm25_raw] if max_bm25 > 0 else [0.0] * len(bm25_raw)
    
    # Score each result
    scored = []
    for r, raw_bm25, norm_bm25 in zip(results, bm25_raw, bm25_norm):
        # Vector similarity
        distance = r.get("distance")
        if distance is None:
            vec_sim = 0.0
        else:
            vec_sim = max(0.0, 1.0 - distance)
        
        # Base hybrid score
        base_score = vector_weight * vec_sim + bm25_weight * norm_bm25
        
        # Swarm-aware boosting (novel feature)
        boost_factor = 1.0
        if swarm_boost and agent_success_map:
            meta = r.get("metadata", {})
            agents = meta.get("agents", "").split(",")
            
            # Boost based on agent success rates
            agent_boosts = []
            for agent in agents:
                agent = agent.strip()
                if agent in agent_success_map:
                    agent_boosts.append(agent_success_map[agent])
            
            if agent_boosts:
                # Average success rate of involved agents
                avg_success = sum(agent_boosts) / len(agent_boosts)
                # Boost factor: 1.0 to 1.3 based on success rate
                boost_factor = 1.0 + (avg_success * 0.3)
        
        final_score = base_score * boost_factor
        
        # Add scores to result
        r["bm25_score"] = round(raw_bm25, 3)
        r["vector_similarity"] = round(vec_sim, 3)
        r["hybrid_score"] = round(final_score, 3)
        r["boost_factor"] = round(boost_factor, 3)
        
        scored.append((final_score, r))
    
    # Sort by final score (descending)
    scored.sort(key=lambda pair: pair[0], reverse=True)
    results[:] = [r for _, r in scored]
    
    return results


def pheromone_weighted_search(
    results: list[dict[str, Any]],
    pheromone_field: Any = None,
    location_key: str = "task_id",
) -> list[dict[str, Any]]:
    """Apply pheromone-based boosting to search results.
    
    Novel feature: Memories associated with high-pheromone areas get boosted.
    This creates a positive feedback loop where successful patterns are
    more easily retrieved.
    
    Args:
        results: Search results to boost
        pheromone_field: PheromoneField instance (from blackboard)
        location_key: Metadata key for location lookup
        
    Returns:
        Boosted results (mutates in place)
    """
    if not pheromone_field or not results:
        return results
    
    for r in results:
        meta = r.get("metadata", {})
        location = meta.get(location_key)
        
        if location:
            try:
                # Get pheromone strength at this location
                # Higher pheromone = more successful area = boost result
                pheromone_strength = pheromone_field.get_strength(location, "recruitment")
                
                # Boost factor: 1.0 to 1.5 based on pheromone
                boost = 1.0 + (pheromone_strength * 0.5)
                
                # Apply boost to hybrid score
                if "hybrid_score" in r:
                    r["hybrid_score"] *= boost
                    r["pheromone_boost"] = round(boost, 3)
            except Exception as exc:
                logger.debug("pheromone_boost_failed", location=location, error=str(exc))
    
    # Re-sort by boosted scores
    results.sort(key=lambda r: r.get("hybrid_score", 0.0), reverse=True)
    
    return results


def multi_agent_query_expansion(
    query: str,
    memory_store: Any,
    n_expansions: int = 3,
) -> list[str]:
    """Expand query using related terms from successful agent memories.
    
    Novel feature: Agents that succeeded at similar tasks suggest related queries.
    
    Args:
        query: Original search query
        memory_store: MemoryStore instance
        n_expansions: Number of expansion terms to add
        
    Returns:
        List of expanded query terms
    """
    # Find successful memories similar to query
    similar = memory_store.search_memories(
        query=query,
        memory_type="task_execution",
        n_results=10,
        filter_metadata={"success": True},
    )
    
    if not similar:
        return [query]
    
    # Extract frequent terms from successful task descriptions
    term_freq: dict[str, int] = {}
    for mem in similar:
        meta = mem.get("metadata", {})
        desc = meta.get("task_description", "")
        tokens = _tokenize(desc)
        
        for token in tokens:
            if token not in _tokenize(query):  # Don't repeat query terms
                term_freq[token] = term_freq.get(token, 0) + 1
    
    # Get top expansion terms
    expansions = sorted(term_freq.items(), key=lambda x: x[1], reverse=True)
    expansion_terms = [term for term, _ in expansions[:n_expansions]]
    
    # Build expanded queries
    expanded = [query]
    for term in expansion_terms:
        expanded.append(f"{query} {term}")
    
    return expanded


class HybridSearcher:
    """Unified hybrid search interface for swarm memory.
    
    Combines:
    - BM25 keyword matching
    - Vector semantic similarity
    - Swarm-aware boosting
    - Pheromone-weighted results
    - Multi-agent query expansion
    """
    
    def __init__(
        self,
        memory_store: Any,
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        enable_swarm_boost: bool = True,
        enable_pheromone_boost: bool = True,
        enable_query_expansion: bool = False,
    ):
        self.memory_store = memory_store
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        self.enable_swarm_boost = enable_swarm_boost
        self.enable_pheromone_boost = enable_pheromone_boost
        self.enable_query_expansion = enable_query_expansion
        
        self.pheromone_field = None
        self.agent_success_map: dict[str, float] = {}
    
    def set_pheromone_field(self, pheromone_field: Any) -> None:
        """Set pheromone field for pheromone-weighted search."""
        self.pheromone_field = pheromone_field
    
    def update_agent_success_rates(self, agent_stats: dict[str, dict[str, Any]]) -> None:
        """Update agent success rates for swarm-aware boosting.
        
        Args:
            agent_stats: Dict mapping agent_name -> {"success_rate": float, ...}
        """
        self.agent_success_map = {
            name: stats.get("success_rate", 0.5)
            for name, stats in agent_stats.items()
        }
    
    def search(
        self,
        query: str,
        memory_type: str | None = None,
        n_results: int = 5,
        filter_metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Hybrid search with all enhancements.
        
        Args:
            query: Search query
            memory_type: Filter by memory type
            n_results: Number of results to return
            filter_metadata: Additional metadata filters
            
        Returns:
            List of ranked results with scores
        """
        # Query expansion (optional)
        queries = [query]
        if self.enable_query_expansion:
            queries = multi_agent_query_expansion(query, self.memory_store, n_expansions=2)
        
        # Search with each query
        all_results = []
        seen_ids = set()
        
        for q in queries:
            results = self.memory_store.search_memories(
                query=q,
                memory_type=memory_type,
                n_results=n_results * 2,  # Get more for re-ranking
                filter_metadata=filter_metadata,
            )
            
            # Deduplicate
            for r in results:
                result_id = r.get("metadata", {}).get("task_id") or id(r)
                if result_id not in seen_ids:
                    all_results.append(r)
                    seen_ids.add(result_id)
        
        if not all_results:
            return []
        
        # Hybrid re-ranking
        all_results = hybrid_rank(
            all_results,
            query,
            vector_weight=self.vector_weight,
            bm25_weight=self.bm25_weight,
            swarm_boost=self.enable_swarm_boost,
            agent_success_map=self.agent_success_map if self.enable_swarm_boost else None,
        )
        
        # Pheromone boosting
        if self.enable_pheromone_boost and self.pheromone_field:
            all_results = pheromone_weighted_search(
                all_results,
                pheromone_field=self.pheromone_field,
            )
        
        # Return top N
        return all_results[:n_results]
    
    def explain_ranking(self, result: dict[str, Any]) -> str:
        """Explain why a result was ranked highly.
        
        Args:
            result: Search result dict
            
        Returns:
            Human-readable explanation
        """
        lines = []
        lines.append(f"Hybrid Score: {result.get('hybrid_score', 0.0):.3f}")
        lines.append(f"  - Vector Similarity: {result.get('vector_similarity', 0.0):.3f}")
        lines.append(f"  - BM25 Score: {result.get('bm25_score', 0.0):.3f}")
        
        if "boost_factor" in result and result["boost_factor"] > 1.0:
            lines.append(f"  - Swarm Boost: {result['boost_factor']:.3f}x")
        
        if "pheromone_boost" in result and result["pheromone_boost"] > 1.0:
            lines.append(f"  - Pheromone Boost: {result['pheromone_boost']:.3f}x")
        
        return "\n".join(lines)
