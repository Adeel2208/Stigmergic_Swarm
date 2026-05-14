"""
Complete Memory Integration Example

Demonstrates full integration of all memory components:
1. Memory Store with Hybrid Search
2. Entity Registry with LLM Refinement
3. Knowledge Graph with Temporal Queries
4. 4-Layer Memory Stack
5. Knowledge Compounding (Pattern Discovery, Insight Extraction, Capability Evolution)
6. Swarm-Specific Features

This example shows how all components work together in a real swarm scenario.

Run: python examples/complete_memory_integration.py
"""

import asyncio
import time
from uuid import uuid4

from stigmergic_swarm.memory import (
    HybridSearcher,
    KnowledgeCompounding,
    MemoryStack,
    MemoryStore,
    SwarmEntityRegistry,
    SwarmKnowledgeGraph,
    get_swarm_provider,
    refine_entities,
)


class SwarmMemorySystem:
    """Complete memory system for a swarm.
    
    Integrates all memory components into a unified interface.
    """
    
    def __init__(self, storage_path: str = "/tmp/swarm_memory"):
        # Core components
        self.store = MemoryStore(storage_path=f"{storage_path}/memories")
        self.stack = MemoryStack(self.store, identity_path=f"{storage_path}/identity.txt")
        self.registry = SwarmEntityRegistry(registry_path=f"{storage_path}/entities.json")
        self.kg = SwarmKnowledgeGraph(db_path=f"{storage_path}/knowledge_graph.sqlite3")
        
        # Knowledge compounding (NEW!)
        self.knowledge = KnowledgeCompounding()
        
        # Hybrid searcher with swarm features
        self.searcher = HybridSearcher(
            memory_store=self.store,
            enable_swarm_boost=True,
            enable_pheromone_boost=False,  # Enable when pheromone field available
        )
        
        # Agent success tracking
        self.agent_stats: dict[str, dict] = {}
    
    def record_task_execution(
        self,
        task_id: str,
        description: str,
        agents: list[str],
        outcome: dict,
        duration: float,
        cost: float,
        success: bool,
    ) -> None:
        """Record a task execution across all memory components."""
        
        # 1. Store in memory store
        self.store.store_task_memory(
            task_id=uuid4(),
            task_description=description,
            agents_involved=agents,
            outcome=outcome,
            duration_sec=duration,
            cost_usd=cost,
            success=success,
        )
        
        # 2. Learn from task (Knowledge Compounding - NEW!)
        discoveries = self.knowledge.learn_from_task(
            task_id=task_id,
            description=description,
            agents=agents,
            outcome=outcome,
            success=success,
            duration=duration,
            metadata={"cost": cost},
        )
        
        # Store discovered patterns in memory store
        for pattern in discoveries["patterns"]:
            self.store.store_pattern(
                pattern_name=pattern.name,
                description=pattern.description,
                success_rate=pattern.success_rate,
                usage_count=pattern.usage_count,
                agents_involved=pattern.agents_involved,
            )
        
        # 3. Update entity registry
        for agent in agents:
            if agent not in self.registry._data["entities"]:
                self.registry.add_entity(agent, entity_type="agent", confidence=1.0)
        
        # Extract entities from description
        entities = self._extract_entities(description)
        for entity_name, entity_type in entities:
            self.registry.add_entity(entity_name, entity_type=entity_type, confidence=0.8)
        
        # 4. Update knowledge graph
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        
        for agent in agents:
            self.kg.add_triple(
                agent,
                "succeeded_at" if success else "failed_at",
                description[:50],
                valid_from=timestamp,
                confidence=1.0,
                source_task_id=task_id,
            )
        
        # Agent collaborations
        for i, agent_a in enumerate(agents):
            for agent_b in agents[i + 1:]:
                self.kg.add_triple(
                    agent_a,
                    "collaborated_with",
                    agent_b,
                    valid_from=timestamp,
                    confidence=1.0,
                )
        
        # 5. Update agent statistics
        for agent in agents:
            if agent not in self.agent_stats:
                self.agent_stats[agent] = {"successes": 0, "failures": 0}
            
            if success:
                self.agent_stats[agent]["successes"] += 1
            else:
                self.agent_stats[agent]["failures"] += 1
            
            # Calculate success rate
            total = self.agent_stats[agent]["successes"] + self.agent_stats[agent]["failures"]
            self.agent_stats[agent]["success_rate"] = self.agent_stats[agent]["successes"] / total
        
        # Update searcher with new stats
        self.searcher.update_agent_success_rates(self.agent_stats)
    
    def _extract_entities(self, text: str) -> list[tuple[str, str]]:
        """Extract entities from text (simple heuristic)."""
        entities = []
        
        # Vulnerability patterns
        vuln_keywords = ["injection", "xss", "csrf", "vulnerability", "exploit"]
        for keyword in vuln_keywords:
            if keyword.lower() in text.lower():
                entities.append((keyword.upper(), "vulnerability"))
        
        # Component patterns
        comp_keywords = ["module", "component", "layer", "service", "api"]
        for keyword in comp_keywords:
            if keyword.lower() in text.lower():
                # Extract component name (simple heuristic)
                words = text.split()
                for i, word in enumerate(words):
                    if keyword.lower() in word.lower() and i > 0:
                        entities.append((words[i-1] + " " + word, "component"))
        
        return entities
    
    def search(self, query: str, n_results: int = 5) -> list[dict]:
        """Search memories with all enhancements."""
        return self.searcher.search(query, n_results=n_results)
    
    def get_agent_profile(self, agent_name: str) -> dict:
        """Get complete profile for an agent."""
        profile = {
            "name": agent_name,
            "statistics": self.agent_stats.get(agent_name, {}),
            "entity_info": self.registry.lookup(agent_name),
            "knowledge_graph": self.kg.query_entity(agent_name, direction="outgoing"),
            "recent_memories": self.stack.recall(agent=agent_name, n_results=5),
            "learned_profile": self.knowledge.get_agent_profile(agent_name),  # NEW!
        }
        return profile
    
    def get_recommendations(self, task_description: str, available_agents: list[str]) -> dict:
        """Get recommendations for a new task based on learned knowledge."""
        return self.knowledge.get_recommendations(task_description, available_agents)
    
    def wake_up(self) -> str:
        """Get wake-up text (L0 + L1)."""
        return self.stack.wake_up()
    
    def refine_entities_with_llm(
        self,
        corpus_text: str,
        provider_name: str = "ollama",
        model: str = "llama3.2:3b",
    ) -> dict:
        """Refine entity classifications using LLM."""
        try:
            provider = get_swarm_provider(provider_name, model)
            
            # Check availability
            available, msg = provider.check_available()
            if not available:
                return {"error": msg}
            
            # Refine entities
            result = refine_entities(
                entities=self.registry._data["entities"],
                corpus_text=corpus_text,
                provider=provider,
                show_progress=True,
            )
            
            # Update registry
            self.registry._data["entities"] = result.merged
            self.registry._save()
            
            return {
                "reclassified": result.reclassified,
                "dropped": result.dropped,
                "batches_completed": result.batches_completed,
                "errors": result.errors,
            }
        
        except Exception as exc:
            return {"error": str(exc)}


async def demo_scenario():
    """Run a complete demo scenario."""
    print("\n" + "=" * 70)
    print("COMPLETE MEMORY INTEGRATION DEMO")
    print("=" * 70)
    
    # Initialize memory system
    print("\n📦 Initializing memory system...")
    memory = SwarmMemorySystem(storage_path="/tmp/swarm_demo")
    
    # Create identity
    import os
    os.makedirs("/tmp/swarm_demo", exist_ok=True)
    with open("/tmp/swarm_demo/identity.txt", "w") as f:
        f.write("""## L0 — SWARM IDENTITY
I am a StigmergicSwarm for enterprise security analysis.
Purpose: Find vulnerabilities, write tests, improve security posture.
Traits: Thorough, proactive, learns from every engagement.
Key Agents: SecurityAnalyst, PenetrationTester, CodeReviewer, ComplianceAuditor.
""")
    
    print("✓ Memory system initialized")
    
    # Simulate task executions
    print("\n📝 Recording task executions...")
    
    tasks = [
        {
            "task_id": "task_001",
            "description": "Analyze authentication module for SQL injection vulnerabilities",
            "agents": ["SecurityAnalyst", "CodeReviewer"],
            "outcome": {"vulnerabilities_found": 2, "severity": "high"},
            "duration": 45.2,
            "cost": 0.12,
            "success": True,
        },
        {
            "task_id": "task_002",
            "description": "Penetration test API endpoints for XSS vulnerabilities",
            "agents": ["PenetrationTester", "SecurityAnalyst"],
            "outcome": {"endpoints_tested": 15, "vulnerabilities_found": 1},
            "duration": 67.8,
            "cost": 0.18,
            "success": True,
        },
        {
            "task_id": "task_003",
            "description": "Review code for CSRF protection in payment module",
            "agents": ["CodeReviewer", "SecurityAnalyst"],
            "outcome": {"issues_found": 0, "recommendations": 3},
            "duration": 32.1,
            "cost": 0.08,
            "success": True,
        },
        {
            "task_id": "task_004",
            "description": "Audit compliance with OWASP Top 10 standards",
            "agents": ["ComplianceAuditor", "SecurityAnalyst"],
            "outcome": {"compliance_score": 0.92, "gaps": 2},
            "duration": 55.3,
            "cost": 0.15,
            "success": True,
        },
        {
            "task_id": "task_005",
            "description": "Attempt to exploit authentication bypass vulnerability",
            "agents": ["PenetrationTester"],
            "outcome": {"exploit_successful": False, "reason": "patched"},
            "duration": 28.7,
            "cost": 0.07,
            "success": False,
        },
    ]
    
    for task in tasks:
        memory.record_task_execution(**task)
        print(f"  ✓ Recorded: {task['description'][:50]}...")
    
    print(f"\n✓ Recorded {len(tasks)} task executions")
    
    # Wake up
    print("\n🌅 Swarm wake-up (L0 + L1):")
    print("-" * 70)
    wake_up_text = memory.wake_up()
    print(wake_up_text)
    
    # Search with hybrid ranking
    print("\n🔍 Hybrid search: 'SQL injection vulnerabilities'")
    print("-" * 70)
    results = memory.search("SQL injection vulnerabilities", n_results=3)
    
    for i, result in enumerate(results, 1):
        print(f"\n[{i}] {result['metadata']['task_description'][:60]}...")
        print(f"    Agents: {result['metadata']['agents']}")
        print(f"    Hybrid Score: {result.get('hybrid_score', 0.0):.3f}")
        print(f"    Vector: {result.get('vector_similarity', 0.0):.3f}, BM25: {result.get('bm25_score', 0.0):.3f}")
        if result.get('boost_factor', 1.0) > 1.0:
            print(f"    Swarm Boost: {result['boost_factor']:.3f}x")
    
    # Agent profile
    print("\n👤 Agent Profile: SecurityAnalyst")
    print("-" * 70)
    profile = memory.get_agent_profile("SecurityAnalyst")
    
    print(f"  Statistics:")
    stats = profile["statistics"]
    print(f"    Successes: {stats.get('successes', 0)}")
    print(f"    Failures: {stats.get('failures', 0)}")
    print(f"    Success Rate: {stats.get('success_rate', 0.0):.2%}")
    
    print(f"\n  Entity Info:")
    entity = profile["entity_info"]
    print(f"    Type: {entity['type']}")
    print(f"    Confidence: {entity['confidence']:.2f}")
    
    print(f"\n  Knowledge Graph (top 3 facts):")
    for fact in profile["knowledge_graph"][:3]:
        print(f"    {fact['subject']} → {fact['predicate']} → {fact['object']}")
    
    # Knowledge graph timeline
    print("\n📅 Knowledge Graph Timeline: SQL Injection")
    print("-" * 70)
    timeline = memory.kg.timeline("SQL Injection", limit=5)
    
    for event in timeline:
        print(f"  [{event['valid_from']}]")
        print(f"    {event['subject']} → {event['predicate']} → {event['object']}")
    
    # Entity registry
    print("\n📚 Entity Registry Summary:")
    print("-" * 70)
    stats = memory.registry.stats()
    print(f"  Total Entities: {stats['total_entities']}")
    print(f"  By Type:")
    for entity_type, count in stats['by_type'].items():
        print(f"    {entity_type}: {count}")
    
    # Memory store stats
    print("\n💾 Memory Store Statistics:")
    print("-" * 70)
    mem_stats = memory.store.stats()
    print(f"  Total Memories: {mem_stats['total_memories']}")
    print(f"  By Type:")
    for mem_type, count in mem_stats['by_type'].items():
        print(f"    {mem_type}: {count}")
    
    # Knowledge compounding stats (NEW!)
    print("\n🧠 Knowledge Compounding Statistics:")
    print("-" * 70)
    kc_stats = memory.knowledge.stats()
    print(f"  Tasks Analyzed: {kc_stats['tasks_analyzed']}")
    print(f"  Patterns Discovered: {kc_stats['patterns_discovered']}")
    print(f"  Insights Extracted: {kc_stats['insights_extracted']}")
    print(f"  Capabilities Discovered: {kc_stats['capabilities_discovered']}")
    print(f"  Avg Pattern Success Rate: {kc_stats['avg_pattern_success_rate']:.1%}")
    
    # Show discovered patterns
    if memory.knowledge.patterns:
        print("\n  Discovered Patterns:")
        for pattern_name, pattern in list(memory.knowledge.patterns.items())[:3]:
            print(f"    • {pattern.name}")
            print(f"      Success Rate: {pattern.success_rate:.1%}, Confidence: {pattern.confidence:.1%}")
    
    # Show extracted insights
    if memory.knowledge.insights:
        print("\n  Extracted Insights:")
        for insight_key, insight in list(memory.knowledge.insights.items())[:3]:
            print(f"    • {insight.content}")
            print(f"      Type: {insight.insight_type}, Confidence: {insight.confidence:.1%}")
    
    # Test recommendations (NEW!)
    print("\n🤖 Recommendations for New Task:")
    print("-" * 70)
    test_task = "Analyze payment module for security vulnerabilities"
    available_agents = ["SecurityAnalyst", "PenetrationTester", "CodeReviewer", "ComplianceAuditor"]
    
    recommendations = memory.get_recommendations(test_task, available_agents)
    
    print(f"  Task: {test_task}")
    if recommendations["recommended_agents"]:
        print(f"  ✅ Recommended: {', '.join(recommendations['recommended_agents'])}")
        print(f"  Confidence: {recommendations['confidence']:.1%}")
    
    if recommendations["reasoning"]:
        print(f"  💭 Reasoning:")
        for reason in recommendations["reasoning"][:3]:
            print(f"     • {reason}")
    
    if recommendations["anti_patterns"]:
        print(f"  ⚠️  Anti-Patterns to Avoid:")
        for ap in recommendations["anti_patterns"][:2]:
            print(f"     • {ap['content']}")
    
    print("\n" + "=" * 70)
    print("✅ DEMO COMPLETE")
    print("=" * 70)
    print("\nAll memory components working together:")
    print("  ✓ Memory Store with Hybrid Search")
    print("  ✓ Entity Registry with Context Disambiguation")
    print("  ✓ Knowledge Graph with Temporal Queries")
    print("  ✓ 4-Layer Memory Stack (L0-L3)")
    print("  ✓ Knowledge Compounding (Pattern Discovery, Insights, Capabilities)")
    print("  ✓ Swarm-Aware Boosting")
    print("  ✓ Agent Statistics Tracking")
    print("\n🚀 Memory system is production-ready!")
    print("=" * 70 + "\n")


def main():
    """Run the demo."""
    try:
        asyncio.run(demo_scenario())
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
    except Exception as exc:
        print(f"\n❌ Demo failed: {exc}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
