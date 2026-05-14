# StigmergicSwarm Architecture

This document provides a comprehensive overview of the StigmergicSwarm architecture, designed for engineers who want to understand how the framework works under the hood.

## Table of Contents

1. [High-Level Overview](#high-level-overview)
2. [Core Components](#core-components)
3. [Data Flow](#data-flow)
4. [The Seven Mechanisms](#the-seven-mechanisms)
5. [Extension Points](#extension-points)
6. [Performance Characteristics](#performance-characteristics)

## High-Level Overview

StigmergicSwarm is a **production-grade multi-agent orchestration framework** that fixes seven concrete failure modes of static-topology frameworks (Agency Swarm, CrewAI, AutoGen, LangGraph).

**Core thesis:** Multi-agent systems should coordinate through **emergent stigmergic patterns** (indirect coordination via shared environment) rather than hardcoded communication graphs.

**Key innovation:** Two novel mechanisms (Spectral Trace Propagation, Counterfactual Replay) built on top of five classical multi-agent patterns (blackboard, contract-net, ensemble, tiered routing, guardrails).

## Core Components

### 1. Blackboard (`blackboard/core.py`)

**Purpose:** Shared memory substrate for agent coordination.

**Key classes:**
- `Blackboard`: Thread-safe trace storage with pheromone lifecycle management
- `Trace`: Typed, pheromone-bearing message (task_offer, bid, finding, etc.)

**Responsibilities:**
- Store and index traces by type, agent, capability
- Manage pheromone decay and evaporation
- Provide rich query primitives (find_by_type, find_hottest, find_spectral_neighbors)
- Integrate with SpectralStigmergicOperator for semantic queries

**Concurrency model:**
- asyncio.Lock for write operations
- Background eviction loop (configurable interval, default 30s)
- Non-blocking spectral propagation (fire-and-forget)

### 2. Agent (`agent/base.py`)

**Purpose:** Stateless worker that executes tasks and participates in bidding.

**Key classes:**
- `StigmergicAgent`: Abstract base class for all agents
- `Capability`: Enum of standard capability tags

**Responsibilities:**
- Declare capabilities (used by Contract-Net bidding)
- Bid on TaskOffer traces (confidence, cost, latency estimates)
- Execute tasks via LLM backend (Gemini by default)
- Post Finding/PartialContribution/Warning traces to blackboard
- Reinforce traces they act on (pheromone economy)

**Design notes:**
- Agents are **stateless** — no conversation history, no internal state
- All context lives in the Blackboard
- LLM call isolated in `_call_llm()` for easy mocking

### 3. Contract-Net (`contract_net/auctioneer.py`)

**Purpose:** Distributed task allocation via bidding.

**Key classes:**
- `Auctioneer`: Runs auctions for TaskOffer traces
- `Bid`: Agent's response to a TaskOffer (confidence, cost, latency)
- `AuctionStrategy`: Enum of bid selection strategies

**Responsibilities:**
- Broadcast TaskOffer to eligible agents
- Collect bids within deadline (configurable timeout, default 5s)
- Select winner using strategy (MaxConfidencePerDollar, MaxConfidence, MinLatency)
- Notify losers (so they can post PartialContribution traces)
- Log all bidding activity to blackboard audit trail

**Strategies:**
- `MaxConfidencePerDollar`: confidence / cost (default)
- `MaxConfidence`: raw confidence regardless of cost
- `MinLatency`: minimize estimated execution time

### 4. Router (`routing/tiered_router.py`)

**Purpose:** Cost-aware routing to Gemini model tiers.

**Key classes:**
- `TieredRouter`: Routes tasks to Flash/Pro/Ultra based on complexity
- `ModelTier`: Enum of Gemini model tiers
- `TaskComplexity`: Enum of complexity levels (simple, moderate, complex, critical)

**Responsibilities:**
- Classify task complexity (via triage agent or heuristic)
- Map complexity to model tier via configurable policy
- Track running spend and enforce budget caps
- Log every routing decision with rationale

**Budget enforcement:**
- Tracks estimated spend per tier (Flash: $0.10/M tokens, Pro: $1.25/M, Ultra: $10/M)
- Refuses escalation past budget threshold
- Falls back to Flash with logged rationale

### 5. Guardrails (`guardrails/engine.py`)

**Purpose:** Policy enforcement at trace_write and tool_call points.

**Key classes:**
- `GuardrailEngine`: Loads and enforces policies
- `GuardrailPolicy`: Single policy (REDACT, DENY, LOG)
- `PolicyScope`: Where policy applies (trace_write, tool_call, *)

**Responsibilities:**
- Load policies from YAML
- Enforce REDACT (regex patterns), DENY (classifier), LOG (audit)
- Detect prompt injection via focused Gemini Flash classifier
- Log all guardrail events to structured JSONL

**Enforcement points:**
1. `check_trace_write`: Before posting to blackboard
2. `check_tool_call`: Before executing a tool
3. `audit`: Log all events

### 6. Spectral Operator (`spectral/operator.py`) ⭐ NOVEL

**Purpose:** Pheromone propagation via spectral diffusion on semantic graph.

**Key classes:**
- `SpectralStigmergicOperator`: Manages embedding graph and Laplacian

**Responsibilities:**
- Compute semantic embeddings for traces (Gemini text-embedding-004)
- Build sparse k-NN graph over embeddings (k=8, threshold=0.6)
- Compute normalized graph Laplacian
- Propagate pheromone via heat-kernel diffusion: `p ← p + Δp · exp(−τL) · e_i`
- Provide spectral query primitives (get_neighbors, compute_neighborhood_heat)

**Mathematical foundation:**
- Shuman et al. (2013) "Signal Processing on Graphs"
- Heat kernel diffusion from PDE solvers
- Connection to SpectralMesh research

**Time complexity:**
- Per propagation: O(n·k) where n = traces, k = neighbors
- Graph rebuild: O(n² log n) every 60s

### 7. Replay (`replay/replayer.py`) ⭐ NOVEL

**Purpose:** Counterfactual debugging via checkpoint-and-replay.

**Key classes:**
- `Timeline`: Append-only log of Checkpoints
- `Checkpoint`: Snapshot of swarm state at a decision point
- `Replayer`: Rewinds, perturbs, and re-executes
- `Differ`: Compares two timelines (cost delta, quality delta, latency delta)

**Responsibilities:**
- Checkpoint every decision point (task post, bid award, routing, policy eval)
- Capture full blackboard snapshot, RNG state, model temps, routing decisions
- Rewind to step N, apply perturbation, replay forward
- Compare original vs. perturbed timeline

**Perturbation types:**
- `OverrideModelTier`: Change routing decision
- `OverrideBidWinner`: Change auction winner
- `OverridePolicyRule`: Change guardrail policy
- `InjectFault`: Inject tool failure
- `ChangeAgentInstruction`: Modify agent system prompt

### 8. Swarm (`swarm.py`)

**Purpose:** Main orchestrator that ties all mechanisms together.

**Key class:**
- `Swarm`: Manages agents, blackboard, auctioneer, router, guardrails, spectral_op

**Responsibilities:**
- Initialize all components
- Execute tasks via full pipeline:
  1. Post TaskOffer to blackboard
  2. Run Contract-Net auction
  3. Route winner to model tier
  4. Execute with guardrail enforcement
  5. Collect partial contributions from losers
  6. Record timeline for replay
- Provide introspection APIs (stats, audit logs)

## Data Flow

### Task Execution Pipeline

```
User
  ↓
Swarm.execute_task(description, capabilities)
  ↓
1. Post TaskOffer trace to Blackboard
  ↓
2. Auctioneer.run_auction(task_offer, agents)
   - Broadcast to eligible agents
   - Collect bids (parallel, timeout=5s)
   - Select winner (strategy=MaxConfidencePerDollar)
  ↓
3. TieredRouter.route(task)
   - Classify complexity (triage agent or heuristic)
   - Map to tier (Flash/Pro/Ultra)
   - Check budget, fallback if exceeded
  ↓
4. GuardrailEngine.check_trace_write(content)
   - Enforce REDACT policies (PII)
   - Enforce DENY policies (injection detection)
   - Log audit events
  ↓
5. Winner.execute(task, context_traces)
   - Call LLM backend (Gemini)
   - Post Finding trace to blackboard
   - Reinforce related traces (pheromone economy)
  ↓
6. SpectralOperator.propagate(trace_id, delta)
   - Compute semantic neighbors
   - Propagate pheromone via heat-kernel diffusion
  ↓
7. Collect partial contributions from losers
  ↓
8. Return structured result (winner, cost, latency, bids)
```

### Pheromone Lifecycle

```
Trace posted
  ↓
Initial pheromone (type-based default)
  ↓
Exponential decay (half-life=120s)
  ↓
Reinforcement when agent acts on it (+0.1, capped at 1.0)
  ↓
Spectral propagation to semantic neighbors
  ↓
Evaporation when below threshold (0.05)
  ↓
Removed from blackboard
```

### Spectral Propagation

```
Trace posted
  ↓
Compute embedding (Gemini text-embedding-004)
  ↓
Add to embedding cache
  ↓
Trigger graph rebuild (if interval elapsed)
  - Build k-NN graph (k=8, threshold=0.6)
  - Compute normalized Laplacian L
  ↓
On reinforcement:
  - Compute exp(−τL) · e_i
  - Apply to top-k neighbors
  ↓
Synthesizer queries spectral-hot neighborhoods
  ↓
Identifies cross-cutting themes
```

## The Seven Mechanisms

### 1. Stigmergic Blackboard
**Fixes:** No shared memory → agents repeat work

**How:** Typed traces with pheromone lifecycle

### 2. Contract-Net Protocol
**Fixes:** Static topology → cannot adapt to task variation

**How:** Dynamic bidding based on capabilities

### 3. Parallel Execution
**Fixes:** Serial send_message → latency is sum, not max

**How:** fan_out, ensemble, debate primitives

### 4. Tiered Routing
**Fixes:** Flat model usage → every task pays Pro/Ultra prices

**How:** Complexity classification → Flash/Pro/Ultra routing

### 5. Guardrails
**Fixes:** Unguarded comms → poisoned output propagates

**How:** Policy enforcement at trace_write and tool_call points

### 6. Spectral Propagation ⭐
**Fixes:** No spatial coordination → traces are isolated

**How:** Semantic graph + heat-kernel diffusion

### 7. Counterfactual Replay ⭐
**Fixes:** No debugging → replay everything from scratch

**How:** Checkpoint + perturb + replay + diff

## Extension Points

### 1. Custom Agents

Subclass `StigmergicAgent`:

```python
class MyAgent(StigmergicAgent):
    @property
    def system_prompt(self) -> str:
        return "Your role description"
    
    async def execute(self, task_content, context_traces):
        # Your logic here
        return {"result": "..."}
```

### 2. Custom Auction Strategies

Implement scoring function in `Bid`:

```python
def score_custom(self) -> float:
    return self.confidence * math.log(1 + self.estimated_cost)
```

### 3. Custom Aggregators

For `ensemble()` primitive:

```python
def custom_aggregator(results: list[dict]) -> dict:
    # Your aggregation logic
    return {"aggregated": "..."}
```

### 4. Custom Guardrail Detectors

Implement detector function:

```python
async def custom_detector(content: str) -> float:
    # Return confidence [0,1]
    return 0.5
```

Register in policy YAML:

```yaml
- name: my_policy
  detector: custom_detector
  threshold: 0.7
```

### 5. Custom Perturbations

Extend `PerturbationType` enum and implement in `Replayer._apply_perturbation()`.

## Performance Characteristics

### Scalability

| Component | Complexity | Bottleneck | Mitigation |
|-----------|------------|------------|------------|
| Blackboard | O(n) traces | Lock contention | Sharded blackboards |
| Auction | O(m) agents | Bid timeout | Parallel bid collection |
| Spectral | O(n²) rebuild | Graph construction | Incremental updates |
| Replay | O(k) checkpoints | Checkpoint size | Compression |

### Latency Budget

Typical task execution (n=10 agents, m=100 traces):

- Auction: 5s (bid timeout)
- Routing: <100ms (triage classification)
- Guardrails: <50ms (injection detection)
- Execution: 2-10s (LLM call)
- Spectral propagation: <10ms (async, non-blocking)
- **Total: ~7-15s**

### Memory Footprint

- Blackboard: ~1KB per trace
- Embeddings: ~3KB per trace (768-dim float32)
- Checkpoints: ~10KB per checkpoint (compressed)
- **Total for 1000 traces: ~4MB**

### Cost Estimation

Gemini pricing (as of May 2026):

- Flash: $0.10 / 1M tokens
- Pro: $1.25 / 1M tokens
- Ultra: $10 / 1M tokens

Typical task (5K tokens):

- Flash: $0.0005
- Pro: $0.00625
- Ultra: $0.05

**Router budget enforcement prevents runaway costs.**

## Deployment Considerations

### Production Checklist

- [ ] Set `GOOGLE_API_KEY` environment variable
- [ ] Configure guardrail policies (`policies.yaml`)
- [ ] Set router budget (`TieredRouter(budget_usd=...)`)
- [ ] Enable replay (`enable_replay=True`)
- [ ] Set up observability (structured logging)
- [ ] Configure blackboard eviction interval
- [ ] Tune spectral operator parameters (k, threshold, τ)

### Monitoring

Key metrics to track:

- Blackboard: active traces, avg pheromone, eviction rate
- Auction: bid count, winner distribution, timeout rate
- Router: spend by tier, budget utilization, escalation rate
- Guardrails: deny rate, redact rate, injection detection rate
- Spectral: embedding count, graph density, propagation latency

### Failure Modes

| Failure | Symptom | Mitigation |
|---------|---------|------------|
| Embedding API down | No spectral propagation | Falls back to isolated traces |
| Budget exceeded | All tasks routed to Flash | Increase budget or optimize routing |
| No bids | Task fails | Broaden required_capabilities |
| Guardrail too strict | All tasks denied | Tune threshold or disable policy |
| Graph too sparse | No spectral propagation | Lower similarity_threshold |

---

**For more details, see:**
- [Spectral Propagation (Mathematical Spec)](docs/spectral_propagation.md)
- [Research Notes (What's Novel)](docs/research_notes.md)
- [API Reference](docs/api.md)
