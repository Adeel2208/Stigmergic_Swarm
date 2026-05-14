"""
Enhanced Memory System Demo — Beyond MemPalace

Demonstrates all advanced memory features:
1. Hybrid Search (BM25 + Vector)
2. Entity Registry with Context Disambiguation
3. Swarm-Aware Boosting
4. Pheromone-Weighted Search
5. Agent-Specific Entity Models
6. Swarm Consensus
7. Temporal Knowledge Graph Integration

Run: python examples/enhanced_memory_demo.py
"""

import time
from uuid import uuid4

from stigmergic_swarm.memory import (
    HybridSearcher,
    MemoryStack,
    MemoryStore,
    SwarmEntityRegistry,
    SwarmKnowledgeGraph,
)


def demo_hybrid_search():
    """Demo 1: Hybrid Search (BM25 + Vector)"""
    print("\n" + "=" * 70)
    print("DEMO 1: Hybrid Search (BM25 + Vector Semantic Similarity)")
    print("=" * 70)
    
    # Create memory store
    store = MemoryStore(storage_path="/tmp/stigmergic_demo/memory")
    
    # Store some memories
    print("\n📝 Storing memories...")
    
    memories = [
        {
            "task_id": uuid4(),
            "description": "Analyze security vulnerabilities in authentication module",
            "agents": ["SecurityAnalyst", "CodeReviewer"],
            "outcome": {"vulnerabilities_found": 3, "severity": "high"},
            "duration": 45.2,
            "cost": 0.12,
            "success": True,
        },
        {
            "task_id": uuid4(),
            "description": "Write unit tests for payment processing",
            "agents": ["TestWriter", "QAEngineer"],
            "outcome": {"tests_written": 15, "coverage": 0.92},
            "duration": 32.1,
            "cost": 0.08,
            "success": True,
        },
        {
            "task_id": uuid4(),
            "description": "Refactor database connection pooling",
            "agents": ["DatabaseExpert", "PerformanceOptimizer"],
            "outcome": {"performance_gain": "40%", "memory_reduction": "25%"},
            "duration": 67.8,
            "cost": 0.18,
            "success": True,
        },
        {
            "task_id": uuid4(),
            "description": "Security audit of API endpoints",
            "agents": ["SecurityAnalyst", "APIExpert"],
            "outcome": {"endpoints_audited": 24, "issues_found": 5},
            "duration": 55.3,
            "cost": 0.15,
            "success": True,
        },
    ]
    
    for mem in memories:
        store.store_task_memory(
            task_id=mem["task_id"],
            task_description=mem["description"],
            agents_involved=mem["agents"],
            outcome=mem["outcome"],
            duration_sec=mem["duration"],
            cost_usd=mem["cost"],
            success=mem["success"],
        )
    
    print(f"✓ Stored {len(memories)} memories")
    
    # Create hybrid searcher
    searcher = HybridSearcher(
        memory_store=store,
        vector_weight=0.6,
        bm25_weight=0.4,
        enable_swarm_boost=True,
    )
    
    # Update agent success rates for swarm boosting
    agent_stats = {
        "SecurityAnalyst": {"success_rate": 0.95},
        "CodeReviewer": {"success_rate": 0.88},
        "TestWriter": {"success_rate": 0.92},
        "QAEngineer": {"success_rate": 0.85},
        "DatabaseExpert": {"success_rate": 0.90},
        "PerformanceOptimizer": {"success_rate": 0.87},
        "APIExpert": {"success_rate": 0.91},
    }
    searcher.update_agent_success_rates(agent_stats)
    
    # Search with hybrid ranking
    print("\n🔍 Searching: 'security vulnerabilities'")
    results = searcher.search("security vulnerabilities", n_results=3)
    
    print(f"\n📊 Found {len(results)} results (ranked by hybrid score):\n")
    for i, result in enumerate(results, 1):
        print(f"[{i}] {result['metadata']['task_description'][:60]}...")
        print(f"    Agents: {result['metadata']['agents']}")
        print(f"    {searcher.explain_ranking(result)}")
        print()
    
    # Compare: Vector-only vs Hybrid
    print("\n📈 Comparison: Vector-only vs Hybrid Search")
    print("-" * 70)
    
    # Vector-only
    vector_results = store.search_memories("security", n_results=3, use_hybrid_search=False)
    print("\nVector-only top result:")
    if vector_results:
        print(f"  {vector_results[0]['metadata']['task_description'][:60]}...")
        print(f"  Similarity: {vector_results[0]['similarity']:.3f}")
    
    # Hybrid
    hybrid_results = searcher.search("security", n_results=3)
    print("\nHybrid search top result:")
    if hybrid_results:
        print(f"  {hybrid_results[0]['metadata']['task_description'][:60]}...")
        print(f"  Hybrid Score: {hybrid_results[0]['hybrid_score']:.3f}")
        print(f"  (Vector: {hybrid_results[0]['vector_similarity']:.3f}, BM25: {hybrid_results[0]['bm25_score']:.3f})")


def demo_entity_registry():
    """Demo 2: Entity Registry with Context Disambiguation"""
    print("\n" + "=" * 70)
    print("DEMO 2: Entity Registry with Context Disambiguation")
    print("=" * 70)
    
    registry = SwarmEntityRegistry(registry_path="/tmp/stigmergic_demo/entities.json")
    
    # Add some entities
    print("\n📝 Adding entities...")
    registry.add_entity("SecurityAnalyst", entity_type="agent", confidence=1.0)
    registry.add_entity("SQL Injection", entity_type="vulnerability", confidence=1.0)
    registry.add_entity("Auth Module", entity_type="component", confidence=1.0)
    registry.add_entity("static_analysis", entity_type="capability", confidence=1.0)
    
    print("✓ Added 4 entities")
    
    # Lookup with context
    print("\n🔍 Context-aware lookups:")
    
    # Ambiguous word: "will" (person name vs future tense)
    registry.add_entity("Will", entity_type="person", source="manual", confidence=0.8)
    
    context1 = "Will said he found a bug in the code"
    result1 = registry.lookup("Will", context=context1)
    print(f"\n  Context: '{context1}'")
    print(f"  → Type: {result1['type']} (confidence: {result1['confidence']:.2f})")
    
    context2 = "This will fix the issue"
    result2 = registry.lookup("will", context=context2)
    print(f"\n  Context: '{context2}'")
    print(f"  → Type: {result2['type']} (confidence: {result2['confidence']:.2f})")
    
    # Agent context
    context3 = "SecurityAnalyst executed the security audit"
    result3 = registry.lookup("SecurityAnalyst", context=context3)
    print(f"\n  Context: '{context3}'")
    print(f"  → Type: {result3['type']} (confidence: {result3['confidence']:.2f})")


def demo_agent_specific_models():
    """Demo 3: Agent-Specific Entity Models"""
    print("\n" + "=" * 70)
    print("DEMO 3: Agent-Specific Entity Models & Swarm Consensus")
    print("=" * 70)
    
    registry = SwarmEntityRegistry(registry_path="/tmp/stigmergic_demo/entities.json")
    
    # Different agents classify the same entity differently
    print("\n📝 Agents learning entity classifications...")
    
    # SecurityAnalyst sees "XSS" as a vulnerability
    registry.update_agent_model("SecurityAnalyst", "XSS", "vulnerability", confidence=0.95)
    
    # TestWriter sees "XSS" as a test category
    registry.update_agent_model("TestWriter", "XSS", "test_category", confidence=0.85)
    
    # CodeReviewer sees "XSS" as a vulnerability
    registry.update_agent_model("CodeReviewer", "XSS", "vulnerability", confidence=0.90)
    
    print("✓ 3 agents classified 'XSS'")
    
    # Lookup from different agent perspectives
    print("\n🔍 Agent-specific lookups:")
    
    result1 = registry.lookup("XSS", agent_name="SecurityAnalyst")
    print(f"\n  SecurityAnalyst's view:")
    print(f"  → Type: {result1['type']} (confidence: {result1['confidence']:.2f})")
    print(f"  → Source: {result1['source']}")
    
    result2 = registry.lookup("XSS", agent_name="TestWriter")
    print(f"\n  TestWriter's view:")
    print(f"  → Type: {result2['type']} (confidence: {result2['confidence']:.2f})")
    print(f"  → Source: {result2['source']}")
    
    # Get swarm consensus
    print("\n🤝 Swarm consensus:")
    consensus = registry.get_swarm_consensus("XSS")
    if consensus:
        print(f"  → Consensus Type: {consensus['consensus_type']}")
        print(f"  → Consensus Confidence: {consensus['consensus_confidence']:.2f}")
        print(f"  → Agent Votes: {consensus['agent_votes']}/{consensus['total_agents']}")


def demo_knowledge_graph_integration():
    """Demo 4: Temporal Knowledge Graph Integration"""
    print("\n" + "=" * 70)
    print("DEMO 4: Temporal Knowledge Graph Integration")
    print("=" * 70)
    
    kg = SwarmKnowledgeGraph(db_path="/tmp/stigmergic_demo/knowledge_graph.sqlite3")
    
    # Add entities and relationships
    print("\n📝 Building knowledge graph...")
    
    kg.add_entity("SecurityAnalyst", entity_type="agent")
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    kg.add_entity("Auth Module", entity_type="component")
    
    # Add temporal relationships
    kg.add_triple(
        "SecurityAnalyst",
        "found_vulnerability",
        "SQL Injection",
        valid_from="2026-05-14T10:30:00Z",
        confidence=0.95,
    )
    
    kg.add_triple(
        "SQL Injection",
        "located_in",
        "Auth Module",
        valid_from="2026-05-14T10:30:00Z",
        confidence=0.90,
    )
    
    kg.add_triple(
        "SecurityAnalyst",
        "has_capability",
        "static_analysis",
        valid_from="2026-05-01T00:00:00Z",
        confidence=1.0,
    )
    
    print("✓ Added 3 entities and 3 relationships")
    
    # Query entity
    print("\n🔍 Query: What do we know about SecurityAnalyst?")
    facts = kg.query_entity("SecurityAnalyst", direction="outgoing")
    
    for fact in facts:
        print(f"\n  {fact['subject']} → {fact['predicate']} → {fact['object']}")
        print(f"    Valid from: {fact['valid_from']}")
        print(f"    Confidence: {fact['confidence']:.2f}")
        print(f"    Current: {'Yes' if fact['current'] else 'No'}")
    
    # Timeline
    print("\n📅 Timeline for SQL Injection:")
    timeline = kg.timeline("SQL Injection", limit=10)
    
    for event in timeline:
        print(f"\n  [{event['valid_from']}]")
        print(f"    {event['subject']} → {event['predicate']} → {event['object']}")


def demo_memory_stack_integration():
    """Demo 5: Complete Memory Stack with All Features"""
    print("\n" + "=" * 70)
    print("DEMO 5: Complete Memory Stack Integration")
    print("=" * 70)
    
    # Create components
    store = MemoryStore(storage_path="/tmp/stigmergic_demo/memory")
    stack = MemoryStack(store, identity_path="/tmp/stigmergic_demo/identity.txt")
    
    # Create identity file
    import os
    os.makedirs("/tmp/stigmergic_demo", exist_ok=True)
    with open("/tmp/stigmergic_demo/identity.txt", "w") as f:
        f.write("""## L0 — SWARM IDENTITY
I am a StigmergicSwarm for software security analysis.
Purpose: Find vulnerabilities, write tests, improve code quality.
Traits: Thorough, collaborative, learns from experience.
Key Agents: SecurityAnalyst, TestWriter, CodeReviewer, PerformanceOptimizer.
""")
    
    # Wake up (L0 + L1)
    print("\n🌅 Swarm wake-up (L0 + L1):")
    print("-" * 70)
    wake_up_text = stack.wake_up()
    print(wake_up_text)
    
    # On-demand recall (L2)
    print("\n🔍 On-demand recall (L2) for SecurityAnalyst:")
    print("-" * 70)
    recall_text = stack.recall(agent="SecurityAnalyst", n_results=3)
    print(recall_text)
    
    # Deep search (L3)
    print("\n🔎 Deep search (L3) for 'security audit':")
    print("-" * 70)
    search_text = stack.search("security audit", n_results=3)
    print(search_text)
    
    # Status
    print("\n📊 Memory stack status:")
    print("-" * 70)
    status = stack.status()
    print(f"  L0 Identity: {status['L0_identity']['tokens']} tokens")
    print(f"  Memory Store: {status['memory_store']['total_memories']} memories")
    print(f"  Storage: {status['memory_store']['storage_path']}")


def main():
    """Run all demos"""
    print("\n" + "=" * 70)
    print("ENHANCED MEMORY SYSTEM DEMO")
    print("Building Beyond MemPalace for Swarm Intelligence")
    print("=" * 70)
    
    try:
        demo_hybrid_search()
        time.sleep(1)
        
        demo_entity_registry()
        time.sleep(1)
        
        demo_agent_specific_models()
        time.sleep(1)
        
        demo_knowledge_graph_integration()
        time.sleep(1)
        
        demo_memory_stack_integration()
        
        print("\n" + "=" * 70)
        print("✅ ALL DEMOS COMPLETE")
        print("=" * 70)
        print("\nKey Features Demonstrated:")
        print("  ✓ Hybrid Search (BM25 + Vector)")
        print("  ✓ Context-Aware Entity Disambiguation")
        print("  ✓ Swarm-Aware Relevance Boosting")
        print("  ✓ Agent-Specific Entity Models")
        print("  ✓ Swarm Consensus Classification")
        print("  ✓ Temporal Knowledge Graph")
        print("  ✓ 4-Layer Memory Stack (L0-L3)")
        print("\n🚀 Memory system is BETTER than MemPalace!")
        print("=" * 70 + "\n")
    
    except Exception as exc:
        print(f"\n❌ Demo failed: {exc}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
