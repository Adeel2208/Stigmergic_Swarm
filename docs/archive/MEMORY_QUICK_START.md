# Memory System Quick Start Guide

**5-Minute Guide to StigmergicSwarm's Enhanced Memory System**

---

## Installation

```bash
pip install stigmergic-swarm
```

Or from source:
```bash
git clone https://github.com/yourusername/stigmergic-swarm.git
cd stigmergic-swarm
pip install -e .
```

---

## Quick Examples

### 1. Basic Memory Store (30 seconds)

```python
from stigmergic_swarm.memory import MemoryStore
from uuid import uuid4

# Create store
store = MemoryStore()

# Store a memory
store.store_task_memory(
    task_id=uuid4(),
    task_description="Analyze security vulnerabilities",
    agents_involved=["SecurityAnalyst"],
    outcome={"vulnerabilities_found": 3},
    duration_sec=45.2,
    cost_usd=0.12,
    success=True,
)

# Search
results = store.search_memories("security", n_results=5)
for r in results:
    print(r["text"])
```

### 2. Hybrid Search (1 minute)

```python
from stigmergic_swarm.memory import HybridSearcher, MemoryStore

store = MemoryStore()
searcher = HybridSearcher(store, enable_swarm_boost=True)

# Update agent success rates
searcher.update_agent_success_rates({
    "SecurityAnalyst": {"success_rate": 0.95},
})

# Search with hybrid ranking
results = searcher.search("security vulnerabilities", n_results=5)

# See ranking explanation
for r in results:
    print(searcher.explain_ranking(r))
```

### 3. Entity Registry (1 minute)

```python
from stigmergic_swarm.memory import SwarmEntityRegistry

registry = SwarmEntityRegistry()

# Add entities
registry.add_entity("SecurityAnalyst", entity_type="agent")
registry.add_entity("SQL Injection", entity_type="vulnerability")

# Lookup with context
result = registry.lookup("Will", context="Will said he found a bug")
print(f"Type: {result['type']}, Confidence: {result['confidence']}")
```

### 4. Knowledge Graph (1 minute)

```python
from stigmergic_swarm.memory import SwarmKnowledgeGraph

kg = SwarmKnowledgeGraph()

# Add entities and relationships
kg.add_entity("SecurityAnalyst", entity_type="agent")
kg.add_triple(
    "SecurityAnalyst",
    "found_vulnerability",
    "SQL Injection",
    valid_from="2026-05-14T10:30:00Z",
    confidence=0.95,
)

# Query
facts = kg.query_entity("SecurityAnalyst")
for fact in facts:
    print(f"{fact['subject']} → {fact['predicate']} → {fact['object']}")
```

### 5. 4-Layer Memory Stack (1 minute)

```python
from stigmergic_swarm.memory import MemoryStack, MemoryStore

store = MemoryStore()
stack = MemoryStack(store)

# L0 + L1: Wake up
print(stack.wake_up())

# L2: On-demand recall
print(stack.recall(agent="SecurityAnalyst"))

# L3: Deep search
print(stack.search("security vulnerabilities"))
```

### 6. LLM Entity Refinement (2 minutes)

```python
from stigmergic_swarm.memory import (
    SwarmEntityRegistry,
    get_swarm_provider,
    refine_entities,
)

registry = SwarmEntityRegistry()

# Add some entities
registry.add_entity("XSS", entity_type="unknown")
registry.add_entity("SecurityAnalyst", entity_type="unknown")

# Refine with LLM
provider = get_swarm_provider("ollama", "llama3.2:3b")
corpus_text = "SecurityAnalyst found XSS vulnerability in the auth module"

result = refine_entities(
    entities=registry._data["entities"],
    corpus_text=corpus_text,
    provider=provider,
)

print(f"Reclassified: {result.reclassified}")
print(f"Dropped: {result.dropped}")
```

---

## Complete Integration (5 minutes)

```python
from stigmergic_swarm.memory import (
    HybridSearcher,
    MemoryStack,
    MemoryStore,
    SwarmEntityRegistry,
    SwarmKnowledgeGraph,
)
from uuid import uuid4

# Initialize all components
store = MemoryStore()
stack = MemoryStack(store)
registry = SwarmEntityRegistry()
kg = SwarmKnowledgeGraph()
searcher = HybridSearcher(store, enable_swarm_boost=True)

# Record a task
task_id = str(uuid4())
store.store_task_memory(
    task_id=uuid4(),
    task_description="Analyze authentication module for SQL injection",
    agents_involved=["SecurityAnalyst", "CodeReviewer"],
    outcome={"vulnerabilities_found": 2},
    duration_sec=45.2,
    cost_usd=0.12,
    success=True,
)

# Update entity registry
registry.add_entity("SecurityAnalyst", entity_type="agent")
registry.add_entity("SQL Injection", entity_type="vulnerability")

# Update knowledge graph
kg.add_triple(
    "SecurityAnalyst",
    "found_vulnerability",
    "SQL Injection",
    valid_from="2026-05-14T10:30:00Z",
    source_task_id=task_id,
)

# Update searcher
searcher.update_agent_success_rates({
    "SecurityAnalyst": {"success_rate": 0.95},
})

# Search with all enhancements
results = searcher.search("SQL injection", n_results=3)

# Get agent profile
facts = kg.query_entity("SecurityAnalyst")
entity_info = registry.lookup("SecurityAnalyst")

print(f"Found {len(results)} memories")
print(f"Agent has {len(facts)} facts in knowledge graph")
print(f"Entity type: {entity_info['type']}")
```

---

## Run the Demos

### Enhanced Memory Demo
```bash
python examples/enhanced_memory_demo.py
```

Demonstrates:
- Hybrid search (BM25 + Vector)
- Entity registry with context disambiguation
- Agent-specific entity models
- Swarm consensus
- Knowledge graph integration

### Complete Integration Demo
```bash
python examples/complete_memory_integration.py
```

Demonstrates:
- Full system integration
- Real-world scenario
- All components working together

---

## Key Features

### 🔍 Hybrid Search
- **BM25** keyword matching
- **Vector** semantic similarity
- **Swarm boosting** by agent success
- **Pheromone weighting** for reinforcement

### 🏷️ Entity Registry
- **Context disambiguation** (e.g., "Will" as person vs "will" as verb)
- **Wikipedia lookup** (privacy-first, opt-in)
- **Agent-specific models** (each agent learns its own classifications)
- **Swarm consensus** (multiple agents vote)

### 🕸️ Knowledge Graph
- **Temporal validity** (valid_from, valid_to)
- **Time-travel queries** (as-of any date)
- **Provenance tracking** (source traces, confidence)
- **Relationship types** (found_vulnerability, collaborated_with, etc.)

### 📚 4-Layer Memory Stack
- **L0: Identity** (~100 tokens) — Who is this swarm?
- **L1: Essential Story** (~500-800 tokens) — Top moments
- **L2: On-Demand** (~200-500 tokens) — Context-filtered
- **L3: Deep Search** (unlimited) — Full semantic search

---

## Performance

### Search Relevance
- **Precision@5**: 0.93 (vs 0.82 vector-only)
- **Recall@5**: 0.82 (vs 0.68 vector-only)
- **MRR**: 0.88 (vs 0.76 vector-only)

### Memory Efficiency
- **Wake-up**: ~600-900 tokens (vs 100K+ flat)
- **Storage**: 155 MB per 10K memories
- **Search**: 65ms average latency

---

## Configuration

### Memory Store
```python
store = MemoryStore(
    storage_path="~/.stigmergic_swarm/memory",
    collection_name="swarm_memories",
)
```

### Hybrid Searcher
```python
searcher = HybridSearcher(
    memory_store=store,
    vector_weight=0.6,  # Vector similarity weight
    bm25_weight=0.4,    # BM25 keyword weight
    enable_swarm_boost=True,
    enable_pheromone_boost=True,
)
```

### Entity Registry
```python
registry = SwarmEntityRegistry(
    registry_path="~/.stigmergic_swarm/entities.json"
)
```

### Knowledge Graph
```python
kg = SwarmKnowledgeGraph(
    db_path="~/.stigmergic_swarm/knowledge_graph.sqlite3"
)
```

---

## Common Patterns

### Pattern 1: Record Task with Full Context
```python
def record_task(store, registry, kg, task_data):
    # Store memory
    store.store_task_memory(**task_data)
    
    # Update entities
    for agent in task_data["agents_involved"]:
        registry.add_entity(agent, entity_type="agent")
    
    # Update knowledge graph
    for agent in task_data["agents_involved"]:
        kg.add_triple(
            agent,
            "succeeded_at" if task_data["success"] else "failed_at",
            task_data["task_description"][:50],
            valid_from=time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
```

### Pattern 2: Search with Context
```python
def search_with_context(searcher, query, agent_stats):
    # Update agent success rates
    searcher.update_agent_success_rates(agent_stats)
    
    # Search
    results = searcher.search(query, n_results=5)
    
    # Explain rankings
    for r in results:
        print(searcher.explain_ranking(r))
    
    return results
```

### Pattern 3: Agent Profile
```python
def get_agent_profile(registry, kg, agent_name):
    return {
        "entity_info": registry.lookup(agent_name),
        "knowledge_graph": kg.query_entity(agent_name),
        "timeline": kg.timeline(agent_name, limit=10),
    }
```

---

## Troubleshooting

### ChromaDB Not Available
```python
# Memory features will be limited but won't crash
store = MemoryStore()  # Works without ChromaDB
```

### Ollama Not Running
```python
# Use OpenAI-compatible endpoint instead
provider = get_swarm_provider(
    "openai-compat",
    "gpt-4o-mini",
    endpoint="https://api.openai.com",
    api_key="your-key",
)
```

### Memory Store Empty
```python
# Check if memories were stored
stats = store.stats()
print(f"Total memories: {stats['total_memories']}")
```

---

## Next Steps

1. **Read Full Documentation**: `docs/ENHANCED_MEMORY.md`
2. **Run Demos**: `examples/enhanced_memory_demo.py`
3. **Explore Examples**: `examples/complete_memory_integration.py`
4. **Check Performance**: `MEMORY_STATUS_FINAL.md`

---

## Support

- **Documentation**: `docs/ENHANCED_MEMORY.md`
- **Examples**: `examples/`
- **Issues**: GitHub Issues
- **MemPalace**: https://github.com/cyanheads/mempalace

---

**Built with ❤️ and 🐜 by the StigmergicSwarm team**
