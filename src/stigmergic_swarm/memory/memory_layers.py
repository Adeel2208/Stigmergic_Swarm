"""
Memory Layers — 4-Layer Memory Stack for StigmergicSwarm

Inspired by MemPalace architecture:
- Layer 0: Identity (~100 tokens) — Who is this swarm?
- Layer 1: Essential Story (~500-800 tokens) — Top moments from swarm history
- Layer 2: On-Demand (~200-500 tokens) — Task-specific memory retrieval
- Layer 3: Deep Search (unlimited) — Full semantic search

Load only what you need, when you need it.
Wake-up cost: ~600-900 tokens (L0+L1). Leaves 95%+ of context free.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import structlog

from .memory_store import MemoryStore

logger = structlog.get_logger(__name__)


class SwarmIdentity:
    """Layer 0: Identity (~100 tokens). Always loaded.
    
    Reads from ~/.stigmergic_swarm/identity.txt — a plain-text file defining:
    - Swarm purpose
    - Key traits
    - Primary agents
    - Project context
    """
    
    def __init__(self, identity_path: str | None = None):
        if identity_path is None:
            identity_path = os.path.expanduser("~/.stigmergic_swarm/identity.txt")
        self.path = identity_path
        self._text = None
    
    def render(self) -> str:
        """Return the identity text, or a sensible default."""
        if self._text is not None:
            return self._text
        
        if os.path.exists(self.path):
            with open(self.path, "r") as f:
                self._text = f.read().strip()
        else:
            self._text = """## L0 — SWARM IDENTITY
No identity configured. Create ~/.stigmergic_swarm/identity.txt

Example:
    I am a StigmergicSwarm for software development.
    Purpose: Analyze codebases, write tests, refactor code.
    Traits: Collaborative, thorough, learns from experience.
    Key Agents: Analyst, Tester, Refactorer, Synthesizer."""
        
        return self._text
    
    def token_estimate(self) -> int:
        """Estimate token count (~4 chars per token)."""
        return len(self.render()) // 4


class SwarmEssentialStory:
    """Layer 1: Essential Story (~500-800 tokens). Always loaded.
    
    Auto-generated from the highest-weight memories in the swarm.
    Shows top successful tasks, patterns, and agent collaborations.
    """
    
    MAX_MEMORIES = 15  # Top 15 moments in wake-up
    MAX_CHARS = 3200  # Hard cap (~800 tokens)
    
    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store
    
    def generate(self) -> str:
        """Generate L1 text from top memories."""
        # Get recent successful tasks
        recent = self.memory_store.get_recent_memories(
            n_results=self.MAX_MEMORIES,
            memory_type="task_execution",
        )
        
        if not recent:
            return "## L1 — ESSENTIAL STORY\nNo memories yet. Execute some tasks to build history."
        
        lines = ["## L1 — ESSENTIAL STORY"]
        total_len = 0
        
        # Group by success/failure
        successes = [m for m in recent if m["metadata"].get("success", False)]
        failures = [m for m in recent if not m["metadata"].get("success", False)]
        
        if successes:
            lines.append("\n### Recent Successes")
            for mem in successes[:10]:
                meta = mem["metadata"]
                task_desc = meta.get("task_description", "Unknown task")[:80]
                agents = meta.get("agents", "").split(",")[:3]
                duration = meta.get("duration_sec", 0)
                
                entry = f"  - {task_desc} ({', '.join(agents)}, {duration:.1f}s)"
                
                if total_len + len(entry) > self.MAX_CHARS:
                    lines.append("  ... (more in L3 search)")
                    break
                
                lines.append(entry)
                total_len += len(entry)
        
        if failures:
            lines.append("\n### Recent Failures (Learn From)")
            for mem in failures[:3]:
                meta = mem["metadata"]
                task_desc = meta.get("task_description", "Unknown task")[:80]
                entry = f"  - {task_desc}"
                
                if total_len + len(entry) > self.MAX_CHARS:
                    break
                
                lines.append(entry)
                total_len += len(entry)
        
        # Add successful patterns
        patterns = self.memory_store.get_successful_patterns(min_success_rate=0.7)
        if patterns:
            lines.append("\n### Successful Patterns")
            for pattern in patterns[:5]:
                meta = pattern["metadata"]
                name = meta.get("pattern_name", "Unknown")
                success_rate = meta.get("success_rate", 0)
                entry = f"  - {name} ({success_rate:.0%} success)"
                
                if total_len + len(entry) > self.MAX_CHARS:
                    break
                
                lines.append(entry)
                total_len += len(entry)
        
        return "\n".join(lines)


class SwarmOnDemand:
    """Layer 2: On-Demand (~200-500 tokens per retrieval).
    
    Loaded when a specific context comes up in conversation.
    Filters memories by agent, task type, or time period.
    """
    
    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store
    
    def retrieve(
        self,
        agent: str | None = None,
        task_type: str | None = None,
        n_results: int = 10,
    ) -> str:
        """Retrieve memories filtered by context."""
        filter_meta = {}
        if agent:
            filter_meta["agents"] = agent
        
        memories = self.memory_store.search_memories(
            query=task_type or "recent tasks",
            memory_type="task_execution",
            n_results=n_results,
            filter_metadata=filter_meta if filter_meta else None,
        )
        
        if not memories:
            label = f"agent={agent}" if agent else ""
            if task_type:
                label += f" type={task_type}" if label else f"type={task_type}"
            return f"## L2 — ON-DEMAND\nNo memories found for {label}."
        
        lines = [f"## L2 — ON-DEMAND ({len(memories)} memories)"]
        for mem in memories:
            meta = mem["metadata"]
            task_desc = meta.get("task_description", "Unknown")[:100]
            agents = meta.get("agents", "").split(",")[:2]
            success = "✓" if meta.get("success") else "✗"
            similarity = mem.get("similarity", 0)
            
            entry = f"  [{success}] {task_desc} ({', '.join(agents)}, sim={similarity:.2f})"
            lines.append(entry)
        
        return "\n".join(lines)


class SwarmDeepSearch:
    """Layer 3: Deep Search (unlimited depth).
    
    Full semantic search against all memories.
    Find similar past tasks, successful patterns, agent interactions.
    """
    
    def __init__(self, memory_store: MemoryStore):
        self.memory_store = memory_store
    
    def search(
        self,
        query: str,
        memory_type: str | None = None,
        n_results: int = 5,
    ) -> str:
        """Semantic search over all memories."""
        memories = self.memory_store.search_memories(
            query=query,
            memory_type=memory_type,
            n_results=n_results,
        )
        
        if not memories:
            return f'## L3 — SEARCH RESULTS\nNo results found for "{query}".'
        
        lines = [f'## L3 — SEARCH RESULTS for "{query}"']
        for i, mem in enumerate(memories, 1):
            meta = mem["metadata"]
            mem_type = meta.get("memory_type", "unknown")
            similarity = mem.get("similarity", 0)
            
            lines.append(f"\n[{i}] {mem_type} (similarity={similarity:.3f})")
            
            # Show snippet of memory text
            text = mem["text"][:300]
            if len(mem["text"]) > 300:
                text += "..."
            lines.append(f"    {text}")
        
        return "\n".join(lines)
    
    def search_raw(
        self,
        query: str,
        memory_type: str | None = None,
        n_results: int = 5,
    ) -> list[dict[str, Any]]:
        """Return raw memory dicts instead of formatted text."""
        return self.memory_store.search_memories(
            query=query,
            memory_type=memory_type,
            n_results=n_results,
        )


class MemoryStack:
    """Unified interface to all 4 memory layers.
    
    One class, one swarm, everything works.
    
    Usage:
        stack = MemoryStack(memory_store)
        print(stack.wake_up())                # L0 + L1 (~600-900 tokens)
        print(stack.recall(agent="Analyst"))  # L2 on-demand
        print(stack.search("security bugs"))  # L3 deep search
    """
    
    def __init__(
        self,
        memory_store: MemoryStore,
        identity_path: str | None = None,
    ):
        self.memory_store = memory_store
        self.identity_path = identity_path or os.path.expanduser("~/.stigmergic_swarm/identity.txt")
        
        self.l0 = SwarmIdentity(self.identity_path)
        self.l1 = SwarmEssentialStory(self.memory_store)
        self.l2 = SwarmOnDemand(self.memory_store)
        self.l3 = SwarmDeepSearch(self.memory_store)
    
    def wake_up(self) -> str:
        """Generate wake-up text: L0 (identity) + L1 (essential story).
        
        Typically ~600-900 tokens. Inject into system prompt or first message.
        """
        parts = []
        
        # L0: Identity
        parts.append(self.l0.render())
        parts.append("")
        
        # L1: Essential Story
        parts.append(self.l1.generate())
        
        return "\n".join(parts)
    
    def recall(
        self,
        agent: str | None = None,
        task_type: str | None = None,
        n_results: int = 10,
    ) -> str:
        """On-demand L2 retrieval filtered by context."""
        return self.l2.retrieve(agent=agent, task_type=task_type, n_results=n_results)
    
    def search(
        self,
        query: str,
        memory_type: str | None = None,
        n_results: int = 5,
    ) -> str:
        """Deep L3 semantic search."""
        return self.l3.search(query, memory_type=memory_type, n_results=n_results)
    
    def search_raw(
        self,
        query: str,
        memory_type: str | None = None,
        n_results: int = 5,
    ) -> list[dict[str, Any]]:
        """Deep L3 search returning raw dicts."""
        return self.l3.search_raw(query, memory_type=memory_type, n_results=n_results)
    
    def status(self) -> dict[str, Any]:
        """Status of all layers."""
        mem_stats = self.memory_store.stats()
        
        return {
            "L0_identity": {
                "path": self.identity_path,
                "exists": os.path.exists(self.identity_path),
                "tokens": self.l0.token_estimate(),
            },
            "L1_essential": {
                "description": "Auto-generated from top memories",
            },
            "L2_on_demand": {
                "description": "Context-filtered retrieval",
            },
            "L3_deep_search": {
                "description": "Full semantic search",
            },
            "memory_store": mem_stats,
        }
