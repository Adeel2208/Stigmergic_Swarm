# API Reference

Complete API documentation for StigmergicSwarm v0.1.

## Core Classes

### Swarm

Main orchestrator that ties all mechanisms together.

```python
from stigmergic_swarm import Swarm

swarm = Swarm(
    name="MySwarm",
    agents=[agent1, agent2],
    blackboard=blackboard,
    auctioneer=auctioneer,
    router=router,
    guardrails=guardrails,
    spectral_op=spectral_op,
)
```

**Methods:**

- `async start()` — Start background tasks
- `async stop()` — Stop and cleanup
- `async execute_task(description, required_capabilities, deadline_seconds, enable_replay)` — Execute a task
- `async stats()` — Get comprehensive statistics

---

### StigmergicAgent

Base class for all agents.

```python
from stigmergic_swarm import StigmergicAgent, Capability

class MyAgent(StigmergicAgent):
    @property
    def system_prompt(self) -> str:
        return "Your role description"
    
    async def execute(self, task_content, context_traces):
        # Your logic
        return {"result": "..."}

agent = MyAgent(
    name="MyAgent",
    capabilities=[Capability.STATIC_ANALYSIS],
    model="gemini-2.0-flash",
)
```

**Methods:**

- `make_bid(task_offer_trace)` — Create a bid for a task
- `async post_finding(task_offer_id, result, severity)` — Post a finding trace
- `async post_partial_contribution(task_offer_id, contribution)` — Post partial contribution
- `async post_warning(message, context)` — Post a warning trace
- `stats()` — Get agent statistics

**Override Methods:**

- `bid_confidence(task_content)` — Return confidence [0,1]
- `estimated_cost(task_content)` — Return estimated cost in USD
- `estimated_latency(task_content)` — Return estimated seconds

---

### Blackboard

Shared memory substrate with pheromone lifecycle.

```python
from stigmergic_swarm import Blackboard

blackboard = Blackboard(
    eviction_interval=30.0,
    spectral_op=spectral_op,
)
```

**Methods:**

- `async start()` — Start background eviction loop
- `async stop()` — Stop background tasks
- `async post(trace)` — Post a trace
- `async reinforce(trace_id, delta, by)` — Reinforce pheromone
- `async evict(trace_id)` — Manually evict a trace
- `async find_by_type(trace_type)` — Query by type
- `async find_by_capability(capability)` — Query by capability
- `async find_hottest(n)` — Get top-N by pheromone
- `async find_recent(window_seconds)` — Get recent traces
- `async find_spectral_neighbors(trace_id, k)` — Get semantic neighbors
- `async get(trace_id)` — Get specific trace
- `async snapshot()` — Get all active traces
- `async stats()` — Get statistics

---

### Trace

Typed, pheromone-bearing message.

```python
from stigmergic_swarm import Trace, TraceType

trace = Trace(
    type=TraceType.FINDING,
    content={"result": "..."},
    posted_by="AgentName",
    pheromone=0.7,
    ttl_seconds=600,
)
```

**Attributes:**

- `id: UUID` — Unique identifier
- `type: TraceType` — Semantic type
- `content: dict` — Payload
- `pheromone: float` — Current strength [0,1]
- `embedding: list[float] | None` — Semantic embedding
- `created_at: datetime` — Creation timestamp
- `ttl_seconds: int` — Time-to-live
- `posted_by: str` — Agent name
- `metadata: dict` — Extensible metadata

**Methods:**

- `current_pheromone()` — Get decayed pheromone
- `reinforce(delta)` — Increase pheromone
- `is_evaporated()` — Check if below threshold
- `is_expired()` — Check if past TTL
- `is_active()` — Check if alive
- `summary()` — Get compact summary

---

### Auctioneer

Contract-Net auction runner.

```python
from stigmergic_swarm import Auctioneer, AuctionStrategy

auctioneer = Auctioneer(
    strategy=AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR,
    bid_timeout=5.0,
    blackboard=blackboard,
)
```

**Methods:**

- `async run_auction(task_offer_trace, agents)` — Run full auction
- `get_history()` — Get auction history

**Strategies:**

- `MAX_CONFIDENCE_PER_DOLLAR` — Maximize confidence / cost (default)
- `MAX_CONFIDENCE` — Maximize raw confidence
- `MIN_LATENCY` — Minimize estimated latency

---

### TieredRouter

Cost-aware routing to model tiers.

```python
from stigmergic_swarm import TieredRouter, ModelTier

router = TieredRouter(
    budget_usd=10.0,
    routing_policy=None,  # Use default
    triage_agent=None,  # Use heuristic
)
```

**Methods:**

- `async route(task)` — Route task to tier, returns `(ModelTier, rationale)`
- `record_spend(tier, tokens)` — Record estimated spend
- `get_routing_log()` — Get decision log
- `stats()` — Get statistics

**Model Tiers:**

- `ModelTier.FLASH` — gemini-2.0-flash
- `ModelTier.PRO` — gemini-2.0-pro
- `ModelTier.ULTRA` — gemini-2.0-ultra

---

### GuardrailEngine

Policy enforcement engine.

```python
from stigmergic_swarm import GuardrailEngine

# From YAML
guardrails = GuardrailEngine.from_yaml("policies.yaml")

# Programmatic
from stigmergic_swarm import GuardrailPolicy, PolicyAction, PolicyScope

policy = GuardrailPolicy(
    name="redact_pii",
    applies_to=PolicyScope.TRACE_WRITE,
    action=PolicyAction.REDACT,
    patterns=["email", "ssn"],
)
guardrails = GuardrailEngine(policies=[policy])
```

**Methods:**

- `async check_trace_write(content, posted_by)` — Enforce before posting
- `async check_tool_call(tool_name, args, agent_name)` — Enforce before tool call
- `get_audit_log()` — Get structured audit log
- `stats()` — Get statistics

---

### SpectralStigmergicOperator

Spectral trace propagation (NOVEL).

```python
from stigmergic_swarm import SpectralStigmergicOperator

spectral_op = SpectralStigmergicOperator(
    k=8,
    similarity_threshold=0.6,
    diffusion_time=0.5,
    embedding_model="text-embedding-004",
    rebuild_interval=60.0,
)
```

**Methods:**

- `async on_trace_posted(trace)` — Compute embedding
- `async on_trace_evicted(trace_id)` — Remove embedding
- `async propagate(trace_id, delta)` — Propagate pheromone
- `async get_neighbors(trace_id, k)` — Get semantic neighbors
- `async compute_neighborhood_heat(trace_id)` — Get aggregate pheromone
- `stats()` — Get statistics

---

### Timeline & Replayer

Counterfactual replay (NOVEL).

```python
from stigmergic_swarm import Timeline, Checkpoint, Replayer, Perturbation, PerturbationType

# Timeline is created automatically by Swarm
timeline = swarm.timeline

# Create perturbation
perturbation = Perturbation(
    type=PerturbationType.OVERRIDE_MODEL_TIER,
    step=7,
    params={"tier": "gemini-2.0-flash"},
)

# Replay
replayer = Replayer(swarm)
new_timeline = await replayer.replay(timeline, perturbation)
```

**Perturbation Types:**

- `OVERRIDE_MODEL_TIER` — Change routing decision
- `OVERRIDE_BID_WINNER` — Change auction winner
- `OVERRIDE_POLICY_RULE` — Change guardrail policy
- `INJECT_FAULT` — Inject tool failure
- `CHANGE_AGENT_INSTRUCTION` — Modify agent prompt

---

### Differ

Timeline comparison.

```python
from stigmergic_swarm import Differ

differ = Differ(judge_agent=judge)
diff = await differ.compare(original_timeline, perturbed_timeline)

print(diff.summary())
# {
#   "divergence_step": 7,
#   "cost_delta_usd": -0.0050,
#   "quality_delta": -0.05,
#   "latency_delta_sec": -2.3,
#   "trace_diffs": 3
# }
```

---

## Parallel Execution Primitives

```python
from stigmergic_swarm import fan_out, ensemble, debate
from stigmergic_swarm import majority_vote_aggregator, average_confidence_aggregator

# Fan-out
results = await fan_out(task, agents=[a1, a2, a3], timeout=10.0)

# Ensemble
consensus = await ensemble(task, agents, majority_vote_aggregator)

# Debate
judgment = await debate(
    task=task,
    advocate=agent1,
    critic=agent2,
    judge=agent3,
    max_rounds=3,
)
```

---

## Enums

### TraceType

```python
from stigmergic_swarm import TraceType

TraceType.TASK_OFFER
TraceType.BID
TraceType.FINDING
TraceType.PARTIAL_CONTRIBUTION
TraceType.WARNING
TraceType.SYNTHESIS
TraceType.AUDIT
```

### Capability

```python
from stigmergic_swarm import Capability

Capability.STATIC_ANALYSIS
Capability.SECURITY_SCAN
Capability.TEST_COVERAGE
Capability.COMPLEXITY_ANALYSIS
Capability.SYNTHESIS
Capability.PRD_DRAFTING
# ... and more
```

### AuctionStrategy

```python
from stigmergic_swarm import AuctionStrategy

AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR
AuctionStrategy.MAX_CONFIDENCE
AuctionStrategy.MIN_LATENCY
```

### ModelTier

```python
from stigmergic_swarm import ModelTier

ModelTier.FLASH
ModelTier.PRO
ModelTier.ULTRA
```

### PolicyAction

```python
from stigmergic_swarm import PolicyAction

PolicyAction.REDACT
PolicyAction.DENY
PolicyAction.LOG
```

### PolicyScope

```python
from stigmergic_swarm import PolicyScope

PolicyScope.TRACE_WRITE
PolicyScope.TOOL_CALL
PolicyScope.ALL
```

---

## Type Hints

All classes use comprehensive type hints:

```python
from typing import Any
from uuid import UUID

async def execute_task(
    self,
    task_description: str,
    required_capabilities: list[str] | None = None,
    deadline_seconds: float = 30.0,
    enable_replay: bool = True,
) -> dict[str, Any]:
    ...
```

---

## Error Handling

### GuardrailViolation

```python
from stigmergic_swarm import GuardrailViolation

try:
    await guardrails.check_trace_write(content, agent_name)
except GuardrailViolation as e:
    print(f"Policy: {e.policy_name}")
    print(f"Message: {e.message}")
```

---

## Configuration

### Environment Variables

```bash
GOOGLE_API_KEY=your_key
LOG_LEVEL=INFO
SWARM_BUDGET_USD=10.0
SPECTRAL_K_NEIGHBORS=8
SPECTRAL_SIMILARITY_THRESHOLD=0.6
SPECTRAL_DIFFUSION_TIME=0.5
```

### Guardrail Policy YAML

```yaml
policies:
  - name: redact_pii
    applies_to: trace_write
    action: REDACT
    patterns: [email, ssn, credit_card, api_key]
  
  - name: detect_injection
    applies_to: trace_write
    action: DENY
    detector: injection_classifier
    threshold: 0.7
```

---

## Complete Example

```python
import asyncio
from stigmergic_swarm import (
    Swarm,
    StigmergicAgent,
    Capability,
    Blackboard,
    Auctioneer,
    TieredRouter,
    GuardrailEngine,
    SpectralStigmergicOperator,
)

class MyAgent(StigmergicAgent):
    @property
    def system_prompt(self) -> str:
        return "You are a helpful agent."
    
    async def execute(self, task_content, context_traces):
        prompt = f"Task: {task_content['description']}"
        result = await self._call_llm(prompt)
        return {"result": result}

async def main():
    agent = MyAgent(
        name="MyAgent",
        capabilities=[Capability.STATIC_ANALYSIS],
    )
    
    swarm = Swarm(
        agents=[agent],
        blackboard=Blackboard(),
        auctioneer=Auctioneer(),
        router=TieredRouter(budget_usd=10.0),
        guardrails=GuardrailEngine(),
        spectral_op=SpectralStigmergicOperator(),
    )
    
    await swarm.start()
    
    result = await swarm.execute_task(
        "Analyze this code",
        required_capabilities=["static_analysis"],
    )
    
    print(result)
    await swarm.stop()

asyncio.run(main())
```

---

For more examples, see:
- [examples/basic_swarm.py](../examples/basic_swarm.py)
- [examples/advanced_swarm.py](../examples/advanced_swarm.py)
- [QUICKSTART.md](../QUICKSTART.md)
