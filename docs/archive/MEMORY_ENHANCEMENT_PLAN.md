# Memory Enhancement Plan: Building Beyond MemPalace

## Status: IN PROGRESS

## Goal
Build a memory system that is **better than MemPalace** by combining its best features with novel swarm-specific enhancements.

---

## Phase 1: MemPalace Feature Analysis ✅ COMPLETE

### Key Features Identified:

1. **Hybrid Search (BM25 + Vector)**
   - Okapi-BM25 for keyword matching
   - Vector semantic similarity
   - Rank-based fusion with configurable weights
   - Handles both exact matches and semantic similarity

2. **Entity Registry**
   - Context-aware disambiguation (e.g., "Riley" as person vs "ever" as adverb)
   - Wikipedia lookup for unknown entities
   - Onboarding-based seeding
   - Learned entities from session history
   - Ambiguous word detection with context patterns

3. **Closet System (Topic Indexing)**
   - Topic-based pointers to drawers
   - Format: `topic|entities|→drawer_ids`
   - Separate searchable collection
   - Boosts search relevance for topic matches

4. **Hardware-Accelerated Embeddings**
   - CUDA (NVIDIA GPUs)
   - CoreML (Apple Neural Engine)
   - DirectML (Windows/AMD/Intel GPUs)
   - Auto-detection with CPU fallback

5. **Advanced Entity Detection**
   - LLM refinement for ambiguous candidates
   - Multi-provider support (Ollama, OpenAI-compat, Anthropic)
   - Batch processing with progress tracking
   - Corpus-origin detection (AI dialogue vs code)

6. **Resilient Search**
   - FTS5 SQLite fallback for corrupted vector indices
   - Neighbor chunk expansion for context
   - Candidate strategy: vector-only vs union (BM25+vector)

7. **Conversation Mining**
   - Exchange-pair chunking (Q+A = one unit)
   - General memory extraction (decisions, preferences, problems)
   - Topic-based room detection

---

## Phase 2: Novel Swarm-Specific Enhancements 🚀 NEW

### What Makes Our System BETTER:

1. **Swarm-Aware Memory Architecture**
   - Multi-agent collaboration tracking
   - Pheromone-memory integration
   - Agent performance correlation with memory
   - Collective learning patterns

2. **Temporal Knowledge Graph** ✅ IMPLEMENTED
   - Already superior to MemPalace's entity registry
   - Temporal validity (valid_from, valid_to)
   - Relationship tracking with provenance
   - Time-travel queries

3. **4-Layer Memory Stack** ✅ IMPLEMENTED
   - L0: Identity (~100 tokens)
   - L1: Essential Story (~500-800 tokens)
   - L2: On-Demand retrieval
   - L3: Deep Search
   - More structured than MemPalace's flat approach

4. **Swarm Intelligence Integration**
   - Memory influences pheromone decay rates
   - Successful patterns strengthen traces
   - Failed approaches create repellent traces
   - Convergence detection affects memory retrieval

5. **Dynamic Agent Lifecycle Memory**
   - Track when agents spawn/despawn
   - Memory of agent effectiveness
   - Capability-based agent selection from memory
   - Agent collaboration history

---

## Phase 3: Implementation Roadmap

### 3.1 Hybrid Search Enhancement 🔄 IN PROGRESS

**File**: `stigmergic-swarm/src/stigmergic_swarm/memory/hybrid_search.py`

Features to implement:
- [ ] BM25 scoring function (Okapi-BM25)
- [ ] Hybrid rank fusion (vector + BM25)
- [ ] Configurable weights (default: 0.6 vector, 0.4 BM25)
- [ ] Candidate strategy: vector-only vs union
- [ ] FTS5 SQLite fallback for resilience

**Improvements over MemPalace**:
- Swarm-aware boosting (recent agent successes boost relevance)
- Pheromone-weighted search (high-pheromone areas boost results)
- Multi-agent query expansion (agents suggest related queries)

### 3.2 Entity Registry Enhancement 🔄 IN PROGRESS

**File**: `stigmergic-swarm/src/stigmergic_swarm/memory/entity_registry.py`

Features to implement:
- [ ] Context-aware disambiguation
- [ ] Wikipedia lookup (opt-in, privacy-first)
- [ ] Ambiguous word detection
- [ ] Entity learning from swarm sessions
- [ ] Multi-language support (i18n patterns)

**Improvements over MemPalace**:
- Agent-specific entity recognition (each agent learns its domain)
- Swarm-wide entity sharing (collective knowledge)
- Entity relationship tracking (integrated with knowledge graph)
- Confidence scoring based on agent consensus

### 3.3 Topic Indexing System 🔄 IN PROGRESS

**File**: `stigmergic-swarm/src/stigmergic_swarm/memory/topic_index.py`

Features to implement:
- [ ] Topic extraction from memories
- [ ] Topic-to-memory pointers
- [ ] Separate topic collection
- [ ] Topic-based search boost

**Improvements over MemPalace**:
- Dynamic topic evolution (topics emerge from swarm activity)
- Agent-topic affinity (agents specialize in topics)
- Topic clustering (related topics grouped)
- Temporal topic tracking (topics hot/cold over time)

### 3.4 Hardware Acceleration 🔄 IN PROGRESS

**File**: `stigmergic-swarm/src/stigmergic_swarm/memory/embedding_accelerated.py`

Features to implement:
- [ ] CUDA support (NVIDIA GPUs)
- [ ] CoreML support (Apple Neural Engine)
- [ ] DirectML support (Windows/AMD/Intel)
- [ ] Auto-detection with fallback
- [ ] Execution provider selection

**Improvements over MemPalace**:
- Batch embedding optimization for swarm operations
- Distributed embedding across multiple agents
- Caching strategy for repeated queries
- Memory-efficient streaming for large corpora

### 3.5 LLM-Assisted Entity Refinement 🔄 IN PROGRESS

**File**: `stigmergic-swarm/src/stigmergic_swarm/memory/llm_refine.py`

Features to implement:
- [ ] Multi-provider LLM client (Ollama, OpenAI-compat, Anthropic)
- [ ] Batch entity classification
- [ ] Progress tracking with cancellation
- [ ] Corpus-origin detection
- [ ] Entity type refinement (PERSON/PROJECT/TOPIC/COMMON_WORD)

**Improvements over MemPalace**:
- Swarm consensus for entity classification
- Agent-specific entity models
- Incremental learning from corrections
- Privacy-first local-only mode (default)

### 3.6 Conversation Mining 🔄 IN PROGRESS

**File**: `stigmergic-swarm/src/stigmergic_swarm/memory/conversation_miner.py`

Features to implement:
- [ ] Exchange-pair chunking
- [ ] General memory extraction
- [ ] Topic detection
- [ ] Temporal metadata

**Improvements over MemPalace**:
- Agent dialogue tracking
- Multi-agent conversation analysis
- Decision point extraction
- Collaboration pattern mining

---

## Phase 4: Integration & Testing

### 4.1 Swarm Integration
- [ ] Update `Swarm` class to use enhanced memory
- [ ] Memory-aware agent spawning
- [ ] Memory-influenced pheromone updates
- [ ] Memory-based agent selection

### 4.2 Performance Optimization
- [ ] Benchmark hybrid search vs pure vector
- [ ] Optimize batch operations
- [ ] Cache frequently accessed memories
- [ ] Lazy loading for large memory stores

### 4.3 Testing
- [ ] Unit tests for each component
- [ ] Integration tests with swarm
- [ ] Performance benchmarks
- [ ] Memory leak detection

### 4.4 Documentation
- [ ] API documentation
- [ ] Usage examples
- [ ] Migration guide from basic memory
- [ ] Performance tuning guide

---

## Phase 5: Novel Features (Beyond MemPalace)

### 5.1 Swarm Memory Visualization
- Real-time memory graph visualization
- Agent-memory relationship display
- Topic evolution timeline
- Memory influence on swarm behavior

### 5.2 Collective Memory Compounding
- Cross-task learning
- Pattern emergence detection
- Automatic capability discovery
- Swarm intelligence metrics

### 5.3 Memory-Driven Agent Evolution
- Agent capability growth from experience
- Specialization based on success patterns
- Collaboration preference learning
- Adaptive agent lifecycle

---

## Success Metrics

### Quantitative:
- [ ] Search relevance: >90% precision@5
- [ ] Entity disambiguation: >95% accuracy
- [ ] Memory retrieval: <100ms for L0+L1
- [ ] Hardware acceleration: 3-10x speedup on GPU

### Qualitative:
- [ ] More intuitive than MemPalace
- [ ] Better swarm-specific features
- [ ] Cleaner API
- [ ] Superior documentation

---

## Timeline

- **Phase 1**: ✅ Complete (May 14, 2026)
- **Phase 2**: ✅ Complete (May 14, 2026)
- **Phase 3**: 🔄 In Progress (Target: May 16, 2026)
- **Phase 4**: 📅 Planned (Target: May 17, 2026)
- **Phase 5**: 📅 Planned (Target: May 18, 2026)

**Hackathon Deadline**: May 19, 2026

---

## Notes

- All features must be 100% backward compatible
- Privacy-first: local-only by default, network opt-in
- Production-ready code quality
- Comprehensive documentation
- Clear attribution of MemPalace-inspired vs novel features
