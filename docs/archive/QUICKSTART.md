# StigmergicSwarm Quick Start Guide

Get up and running with StigmergicSwarm in 5 minutes.

## Prerequisites

- Python 3.12 or higher
- Google Gemini API key ([Get one here](https://ai.google.dev/))

## Installation

```bash
# Install from PyPI (when published)
pip install stigmergic-swarm

# Or install from source
git clone https://github.com/stigmergic-swarm/stigmergic-swarm.git
cd stigmergic-swarm
pip install -e .
```

## Setup

1. **Set your API key:**

```bash
export GOOGLE_API_KEY=your_api_key_here
```

Or create a `.env` file:

```bash
cp .env.example .env
# Edit .env and add your API key
```

2. **Verify installation:**

```bash
python -c "import stigmergic_swarm; print(stigmergic_swarm.__version__)"
```

## Your First Swarm

Create a file `my_swarm.py`:

```python
import asyncio
from stigmergic_swarm import Swarm, StigmergicAgent, Capability

# Define a simple agent
class AnalystAgent(StigmergicAgent):
    @property
    def system_prompt(self) -> str:
        return "You are a code analyst. Analyze code for quality issues."
    
    async def execute(self, task_content, context_traces):
        prompt = f"Analyze: {task_content['description']}"
        result = await self._call_llm(prompt)
        return {"analysis": result}

async def main():
    # Create agent
    agent = AnalystAgent(
        name="CodeAnalyst",
        capabilities=[Capability.STATIC_ANALYSIS],
    )
    
    # Create swarm
    swarm = Swarm(agents=[agent])
    await swarm.start()
    
    # Execute task
    result = await swarm.execute_task(
        "Analyze this codebase for refactoring opportunities",
        required_capabilities=["static_analysis"],
    )
    
    print(f"Winner: {result['winner']}")
    print(f"Result: {result['result']}")
    
    await swarm.stop()

if __name__ == "__main__":
    asyncio.run(main())
```

Run it:

```bash
python my_swarm.py
```

## Run the Example

```bash
python examples/basic_swarm.py
```

This demonstrates:
- Multiple agents with different capabilities
- Contract-Net bidding
- Cost-aware routing
- Guardrail enforcement
- Spectral propagation
- Statistics collection

## Key Concepts

### 1. Agents

Agents are stateless workers that:
- Declare capabilities
- Bid on tasks
- Execute via LLM
- Post findings to blackboard

```python
class MyAgent(StigmergicAgent):
    @property
    def system_prompt(self) -> str:
        return "Your role description"
    
    async def execute(self, task_content, context_traces):
        # Your logic here
        return {"result": "..."}
```

### 2. Blackboard

Shared memory where agents post typed traces:

```python
from stigmergic_swarm import Trace, TraceType

trace = Trace(
    type=TraceType.FINDING,
    content={"result": "High complexity detected"},
    posted_by="AnalystAgent",
)
await blackboard.post(trace)
```

### 3. Contract-Net

Tasks are auctioned to agents:

```python
from stigmergic_swarm import Auctioneer, AuctionStrategy

auctioneer = Auctioneer(
    strategy=AuctionStrategy.MAX_CONFIDENCE_PER_DOLLAR,
)
result = await auctioneer.run_auction(task_offer, agents)
```

### 4. Tiered Routing

Tasks routed to appropriate model tier:

```python
from stigmergic_swarm import TieredRouter

router = TieredRouter(budget_usd=10.0)
tier, rationale = await router.route(task)
```

### 5. Guardrails

Policies enforce safety:

```python
from stigmergic_swarm import GuardrailEngine

guardrails = GuardrailEngine.from_yaml("policies.yaml")
content = await guardrails.check_trace_write(content, agent_name)
```

## Configuration

### Environment Variables

```bash
# Required
GOOGLE_API_KEY=your_key

# Optional
LOG_LEVEL=INFO
SWARM_BUDGET_USD=10.0
SPECTRAL_K_NEIGHBORS=8
```

### Guardrail Policies

Create `policies.yaml`:

```yaml
policies:
  - name: redact_pii
    applies_to: trace_write
    action: REDACT
    patterns: [email, ssn, credit_card]
  
  - name: detect_injection
    applies_to: trace_write
    action: DENY
    detector: injection_classifier
    threshold: 0.7
```

Load in code:

```python
guardrails = GuardrailEngine.from_yaml("policies.yaml")
```

## Common Patterns

### Multiple Agents

```python
agents = [
    AnalystAgent(name="Analyst", capabilities=["analysis"]),
    SecurityAgent(name="Security", capabilities=["security"]),
    SynthesizerAgent(name="Synthesizer", capabilities=["synthesis"]),
]

swarm = Swarm(agents=agents)
```

### Parallel Execution

```python
from stigmergic_swarm import fan_out, ensemble, majority_vote_aggregator

# Execute on multiple agents
results = await fan_out(task, agents=[agent1, agent2, agent3])

# With aggregation
consensus = await ensemble(task, agents, majority_vote_aggregator)
```

### Counterfactual Replay

```python
from stigmergic_swarm import Replayer, Perturbation, PerturbationType

replayer = Replayer(swarm)
perturbation = Perturbation(
    type=PerturbationType.OVERRIDE_MODEL_TIER,
    step=7,
    params={"tier": "gemini-2.0-flash"},
)

new_timeline = await replayer.replay(original_timeline, perturbation)
```

## Troubleshooting

### API Key Not Found

```
Error: GOOGLE_API_KEY or GEMINI_API_KEY not set
```

**Solution:** Set environment variable or create `.env` file.

### No Bids Received

```
Warning: No agents bid on this task
```

**Solution:** Check that agents have required capabilities.

### Budget Exceeded

```
Warning: Budget exceeded, downgrading to Flash
```

**Solution:** Increase budget or optimize routing policy.

### Import Error

```
ImportError: No module named 'stigmergic_swarm'
```

**Solution:** Install package: `pip install stigmergic-swarm`

## Next Steps

- Read the [full README](README.md) for architecture details
- Explore [examples/](examples/) for more patterns
- Check [ARCHITECTURE.md](ARCHITECTURE.md) for technical deep-dive
- Read [docs/spectral_propagation.md](docs/spectral_propagation.md) for math spec
- See [CONTRIBUTING.md](CONTRIBUTING.md) to contribute

## Getting Help

- **Issues**: [GitHub Issues](https://github.com/stigmergic-swarm/stigmergic-swarm/issues)
- **Discussions**: [GitHub Discussions](https://github.com/stigmergic-swarm/stigmergic-swarm/discussions)
- **Email**: hello@stigmergicswarm.ai

---

**Happy swarming! 🐝**
