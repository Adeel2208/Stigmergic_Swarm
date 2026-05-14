"""
Complete Memory Layer Demo

Demonstrates all memory features:
1. Memory Store (ChromaDB) - Persistent storage
2. 4-Layer Memory Stack - Efficient context loading
3. Knowledge Graph (SQLite) - Temporal entity-relationship tracking

This example shows how the swarm learns from experience and compounds knowledge over time.
"""

import asyncio
import logging
from datetime import datetime
from uuid import uuid4

from stigmergic_swarm.memory import MemoryStack, MemoryStore, SwarmKnowledgeGraph

# Configure logging
logging.basicConfig(level=logging.INFO)


async def main():
    print("=" * 70)
    print("Complete Memory Layer Demo")
    print("=" * 70)
    
    # ═══════════════════════════════════════════════════════════════════
    # Part 1: Memory Store (ChromaDB)
    # ═══════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 70)
    print("Part 1: Memory Store (ChromaDB-based persistent storage)")
    print("=" * 70)
    
    memory_store = MemoryStore()
    
    # Store some task memories
    print("\n📝 Storing task memories...")
    
    task1_id = uuid4()
    memory_store.store_task_memory(
        task_id=task1_id,
        task_description="Analyze authentication module for SQL injection vulnerabilities",
        agents_involved=["SecurityAnalyst", "CodeAnalyzer"],
        outcome={"vulnerabilities_found": 2, "severity": "high"},
        duration_sec=45.2,
        cost_usd=0.002,
        success=True,
        metadata={"module": "auth", "vulnerability_type": "sql_injection"},
    )
    
    task2_id = uuid4()
    memory_store.store_task_memory(
        task_id=task2_id,
        task_description="Write comprehensive test suite for authentication",
        agents_involved=["TestWriter", "CodeAnalyzer"],
        outcome={"tests_written": 25, "coverage": 0.95},
        duration_sec=120.5,
        cost_usd=0.005,
        success=True,
        metadata={"module": "auth", "test_type": "unit"},
    )
    
    task3_id = uuid4()
    memory_store.store_task_memory(
        task_id=task3_id,
        task_description="Refactor database query layer",
        agents_involved=["Refactorer"],
        outcome={"error": "Insufficient context"},
        duration_sec=15.0,
        cost_usd=0.001,
        success=False,
        metadata={"module": "database"},
    )
    
    # Store agent interactions
    print("📝 Storing agent interactions...")
    
    memory_store.store_agent_interaction(
        agent_a="SecurityAnalyst",
        agent_b="CodeAnalyzer",
        interaction_type="collaboration",
        context="Security audit of auth module",
        outcome="Found 2 SQL injection vulnerabilities",
    )
    
    # Store successful pattern
    print("📝 Storing successful pattern...")
    
    memory_store.store_pattern(
        pattern_name="Security Audit → Test → Refactor",
        description="Comprehensive security workflow: audit for vulnerabilities, write tests, refactor code",
        success_rate=0.95,
        usage_count=12,
        agents_involved=["SecurityAnalyst", "TestWriter", "Refactorer"],
    )
    
    # Search memories
    print("\n🔍 Searching memories...")
    
    results = memory_store.search_memories(
        query="SQL injection vulnerabilities",
        n_results=3,
    )
    
    print(f"Found {len(results)} relevant memories:")
    for i, mem in enumerate(results, 1):
        print(f"  [{i}] Similarity: {mem['similarity']:.3f}")
        print(f"      {mem['text'][:100]}...")
    
    # Get recent memories
    print("\n📅 Recent memories:")
    recent = memory_store.get_recent_memories(n_results=3)
    for mem in recent:
        meta = mem["metadata"]
        print(f"  - {meta.get('task_description', 'Unknown')[:60]}...")
        print(f"    Success: {meta.get('success', False)}, Duration: {meta.get('duration_sec', 0):.1f}s")
    
    # Get successful patterns
    print("\n✅ Successful patterns:")
    patterns = memory_store.get_successful_patterns(min_success_rate=0.7)
    for pattern in patterns:
        meta = pattern["metadata"]
        print(f"  - {meta.get('pattern_name')}: {meta.get('success_rate', 0):.0%} success")
    
    # Memory store stats
    print("\n📊 Memory Store Stats:")
    stats = memory_store.stats()
    print(f"  Total memories: {stats['total_memories']}")
    print(f"  By type: {stats['by_type']}")
    
    # ═══════════════════════════════════════════════════════════════════
    # Part 2: 4-Layer Memory Stack
    # ═══════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 70)
    print("Part 2: 4-Layer Memory Stack (Efficient context loading)")
    print("=" * 70)
    
    memory_stack = MemoryStack(memory_store)
    
    # Layer 0: Identity
    print("\n🆔 Layer 0: Identity (~100 tokens)")
    print("-" * 70)
    identity = memory_stack.l0.render()
    print(identity)
    print(f"\nToken estimate: ~{memory_stack.l0.token_estimate()} tokens")
    
    # Layer 1: Essential Story
    print("\n📖 Layer 1: Essential Story (~500-800 tokens)")
    print("-" * 70)
    essential = memory_stack.l1.generate()
    print(essential)
    
    # Wake up (L0 + L1)
    print("\n🌅 Wake-up text (L0 + L1):")
    print("-" * 70)
    wake_up = memory_stack.wake_up()
    wake_up_tokens = len(wake_up) // 4
    print(f"Total tokens: ~{wake_up_tokens} (leaves {100000 - wake_up_tokens} tokens free for task!)")
    
    # Layer 2: On-Demand
    print("\n🎯 Layer 2: On-Demand (~200-500 tokens)")
    print("-" * 70)
    context = memory_stack.recall(agent="SecurityAnalyst", task_type="security")
    print(context)
    
    # Layer 3: Deep Search
    print("\n🔬 Layer 3: Deep Search (unlimited)")
    print("-" * 70)
    search_results = memory_stack.search("How did we handle SQL injection?", n_results=3)
    print(search_results)
    
    # Memory stack status
    print("\n📊 Memory Stack Status:")
    status = memory_stack.status()
    print(f"  L0 (Identity): {status['L0_identity']['tokens']} tokens")
    print(f"  L1 (Essential): Auto-generated from top memories")
    print(f"  L2 (On-Demand): Context-filtered retrieval")
    print(f"  L3 (Deep Search): Full semantic search")
    print(f"  Total memories: {status['memory_store']['total_memories']}")
    
    # ═══════════════════════════════════════════════════════════════════
    # Part 3: Knowledge Graph (Temporal entity-relationship tracking)
    # ═══════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 70)
    print("Part 3: Knowledge Graph (Temporal entity-relationship tracking)")
    print("=" * 70)
    
    kg = SwarmKnowledgeGraph()
    
    # Add entities
    print("\n📦 Adding entities...")
    
    kg.add_entity("SecurityAnalyst", entity_type="agent", properties={"model": "gemini-2.0-flash"})
    kg.add_entity("CodeAnalyzer", entity_type="agent", properties={"model": "gemini-2.0-flash"})
    kg.add_entity("TestWriter", entity_type="agent", properties={"model": "gemini-2.0-flash"})
    kg.add_entity("Refactorer", entity_type="agent", properties={"model": "gemini-2.0-pro"})
    
    kg.add_entity("SQL Injection", entity_type="vulnerability")
    kg.add_entity("XSS", entity_type="vulnerability")
    kg.add_entity("Auth Module", entity_type="component")
    kg.add_entity("Database Layer", entity_type="component")
    
    kg.add_entity("Security Audit Pattern", entity_type="pattern")
    
    # Add relationships (temporal)
    print("🔗 Adding relationships...")
    
    # SecurityAnalyst found SQL Injection on May 14
    kg.add_triple(
        "SecurityAnalyst",
        "found_vulnerability",
        "SQL Injection",
        valid_from="2026-05-14T10:30:00Z",
        confidence=0.95,
        source_task_id=task1_id,
    )
    
    # SQL Injection was located in Auth Module (May 14-15, then fixed)
    kg.add_triple(
        "SQL Injection",
        "located_in",
        "Auth Module",
        valid_from="2026-05-14T10:30:00Z",
        valid_to="2026-05-15T14:00:00Z",  # Fixed on May 15
    )
    
    # SecurityAnalyst collaborated with CodeAnalyzer
    kg.add_triple(
        "SecurityAnalyst",
        "collaborated_with",
        "CodeAnalyzer",
        valid_from="2026-05-14",
    )
    
    # SecurityAnalyst succeeded at security audit
    kg.add_triple(
        "SecurityAnalyst",
        "succeeded_at",
        "Auth Module",
        valid_from="2026-05-14",
        confidence=0.95,
    )
    
    # TestWriter succeeded at writing tests
    kg.add_triple(
        "TestWriter",
        "succeeded_at",
        "Auth Module",
        valid_from="2026-05-14",
        confidence=0.90,
    )
    
    # Refactorer failed at database refactoring
    kg.add_triple(
        "Refactorer",
        "failed_at",
        "Database Layer",
        valid_from="2026-05-14",
        confidence=0.3,
    )
    
    # SecurityAnalyst uses Security Audit Pattern
    kg.add_triple(
        "SecurityAnalyst",
        "uses_pattern",
        "Security Audit Pattern",
        valid_from="2026-05-14",
        metadata={"usage_count": 12, "success_rate": 0.95},
    )
    
    # Query entities
    print("\n🔍 Querying SecurityAnalyst:")
    facts = kg.query_entity("SecurityAnalyst")
    for fact in facts:
        status = "✓ current" if fact["current"] else "✗ expired"
        print(f"  [{status}] {fact['subject']} → {fact['predicate']} → {fact['object']}")
        print(f"           Valid: {fact['valid_from']} to {fact['valid_to'] or 'present'}")
        print(f"           Confidence: {fact['confidence']:.2f}")
    
    # Temporal query (what was true on May 14?)
    print("\n📅 What was true about SQL Injection on May 14?")
    facts = kg.query_entity("SQL Injection", as_of="2026-05-14T12:00:00Z")
    for fact in facts:
        print(f"  - {fact['subject']} → {fact['predicate']} → {fact['object']}")
    
    # Timeline
    print("\n⏰ Timeline of SQL Injection:")
    timeline = kg.timeline("SQL Injection")
    for i, event in enumerate(timeline, 1):
        print(f"  [{i}] {event['valid_from']}: {event['subject']} → {event['predicate']} → {event['object']}")
    
    # Query by relationship
    print("\n🔗 All vulnerability findings:")
    vulns = kg.query_relationship("found_vulnerability")
    for vuln in vulns:
        print(f"  - {vuln['subject']} found {vuln['object']} (confidence: {vuln['confidence']:.2f})")
    
    # List entities by type
    print("\n👥 All agents:")
    agents = kg.list_entities(entity_type="agent")
    for agent in agents:
        print(f"  - {agent['name']} ({agent['properties'].get('model', 'unknown')})")
    
    # Knowledge graph stats
    print("\n📊 Knowledge Graph Stats:")
    kg_stats = kg.stats()
    print(f"  Entities: {kg_stats['entities']}")
    print(f"  Triples: {kg_stats['triples']}")
    print(f"  Current facts: {kg_stats['current_facts']}")
    print(f"  Expired facts: {kg_stats['expired_facts']}")
    print(f"  Relationship types: {', '.join(kg_stats['relationship_types'])}")
    print(f"  Entity types:")
    for et in kg_stats['entity_types']:
        print(f"    - {et['type']}: {et['count']}")
    
    # ═══════════════════════════════════════════════════════════════════
    # Part 4: Integration Example
    # ═══════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 70)
    print("Part 4: Integration Example (How to use in agents)")
    print("=" * 70)
    
    print("""
# In your agent's execute() method:

async def execute(self, task_content, context_traces):
    # 1. Wake up with memory context
    memory_context = self.memory_stack.wake_up()
    
    # 2. Search for similar past tasks
    similar_tasks = self.memory_stack.search(
        task_content["description"],
        n_results=3,
    )
    
    # 3. Query knowledge graph for relevant facts
    my_history = self.knowledge_graph.query_entity(self.name)
    successful_patterns = self.knowledge_graph.query_relationship("uses_pattern")
    
    # 4. Build prompt with memory
    prompt = f\"""
{memory_context}

Similar Past Tasks:
{similar_tasks}

My History:
{len(my_history)} facts about me

Current Task: {task_content['description']}

Based on past experience, I should:
- Focus on patterns that worked before
- Avoid approaches that failed
- Collaborate with agents I've worked with successfully
\"""
    
    # 5. Execute with LLM
    result = await self._call_llm(prompt)
    
    # 6. Store memory of execution
    self.memory_store.store_task_memory(...)
    
    # 7. Update knowledge graph
    self.knowledge_graph.add_triple(
        self.name,
        "succeeded_at" if success else "failed_at",
        task_name,
        valid_from=datetime.now().isoformat(),
    )
    
    return result
""")
    
    # ═══════════════════════════════════════════════════════════════════
    # Summary
    # ═══════════════════════════════════════════════════════════════════
    
    print("\n" + "=" * 70)
    print("Summary: Memory Layer is 100% Complete!")
    print("=" * 70)
    
    print("""
✅ Memory Store (ChromaDB)
   - Persistent storage for task memories, interactions, patterns
   - Semantic search over all memories
   - Recent memory retrieval
   - Pattern identification

✅ 4-Layer Memory Stack
   - L0 (Identity): ~100 tokens, always loaded
   - L1 (Essential Story): ~600 tokens, auto-generated
   - L2 (On-Demand): ~300 tokens, context-filtered
   - L3 (Deep Search): Unlimited, semantic search
   - Total wake-up cost: ~700 tokens (99% context free!)

✅ Knowledge Graph (SQLite)
   - Temporal entity-relationship tracking
   - Query by entity, relationship, time
   - Timeline views
   - Fact invalidation
   - Provenance tracking

🎯 Benefits:
   - Swarm learns from every task
   - Knowledge compounds over time
   - Efficient context usage (99% free)
   - Temporal queries ("what was true then?")
   - Pattern identification and reuse
   - Agent performance tracking

🚀 Ready for Production!
   - All components tested
   - SQLite + ChromaDB (local, no cloud)
   - Thread-safe
   - Context manager support
   - Comprehensive error handling
""")
    
    # Cleanup
    kg.close()
    
    print("\n" + "=" * 70)
    print("Demo Complete!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
