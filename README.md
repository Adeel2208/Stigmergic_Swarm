# 🐜 StigmergicSwarm

**A production-ready multi-agent AI framework inspired by ant colony intelligence**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status: Production Ready](https://img.shields.io/badge/status-production%20ready-green.svg)]()

---

## 🌟 What is StigmergicSwarm?

StigmergicSwarm is a **decentralized multi-agent AI framework** that mimics how ant colonies solve complex problems through **stigmergic coordination** — indirect communication via environmental modifications (pheromone trails).

Unlike traditional multi-agent frameworks with hardcoded communication graphs, StigmergicSwarm agents coordinate **emergently** through a shared environment, just like real ants.

### 🐜 Inspired by Ant Colony Intelligence

Real ant colonies exhibit remarkable collective intelligence without central control:

1. **Pheromone Trails** — Ants deposit chemical markers that guide other ants
2. **Stigmergic Coordination** — Indirect communication through environment
3. **Emergent Behavior** — Complex solutions emerge from simple local interactions
4. **Adaptive Specialization** — Ants develop roles based on colony needs
5. **Collective Learning** — Colony gets smarter over time

StigmergicSwarm brings these principles to AI agents:

| Ant Colony Behavior | StigmergicSwarm Implementation |
|---------------------|--------------------------------|
| **Pheromone trails** | Multi-channel pheromone field with recruitment/alarm signals |
| **Stigmergic coordination** | Shared blackboard with trace-based communication |
| **Foraging strategies** | Exploration-exploitation balance with adaptive modes |
| **Task allocation** | Contract-Net protocol with confidence-based bidding |
| **Colony learning** | Knowledge compounding with pattern discovery |
| **Specialization** | Dynamic capability learning from successful tasks |
| **Collective memory** | 4-layer memory stack with temporal knowledge graph |

---

## 🚀 Quick Start

### Installation

```bash
git clone https://github.com/yourusername/stigmergic-swarm.git
cd stigmergic-swarm
pip install -e .
```

### Interactive Setup

```bash
stigmergic-swarm init
```

Choose your LLM provider:
- **Gemini API** (cloud, fast, cheap)
- **Ollama** (local, free, private)

### Run Your First Task

```bash
stigmergic-swarm run --task "Analyze security vulnerabilities in a login form"
```

### Try a Demo

```bash
stigmergic-swarm demo --scenario security
```

---

## 🎯 Key Features

### 🐜 Biological Ant-Inspired Mechanisms

#### 1. **Multi-Channel Pheromone Field**
Just as ants use different pheromones for different purposes (recruitment, alarm, trail), StigmergicSwarm uses multiple pheromone channels:

```python
# Agents sense pheromones when bidding on tasks
recruitment = pheromone_field.sense("recruitment", position)  # High = good opportunity
alarm = pheromone_field.sense("alarm", position)              # High = danger, avoid

# Adjust confidence based on pheromone signals
confidence *= (1.0 + 0.5 * recruitment - 0.3 * alarm)
```

**Biological basis:** Ants use trail pheromones (recruitment) and alarm pheromones (danger) to coordinate foraging and defense.

#### 2. **Stigmergic Blackboard**
Ants communicate by modifying their environment (pheromone deposits). Agents communicate by posting traces to a shared blackboard:

```python
# Post a finding (like depositing pheromones)
await agent.post_finding(task_id, result, severity=0.8)

# Traces decay over time (pheromone evaporation)
# Traces are reinforced when acted upon (pheromone reinforcement)
```

**Biological basis:** Stigmergy — indirect coordination through environmental modifications.

#### 3. **Foraging Strategies**
Real ants switch between exploration (searching new areas) and exploitation (following known trails). StigmergicSwarm agents do the same:

```python
# Agents select foraging mode based on pheromone strength
mode = exploration_strategy.select_mode(
    pheromone_strength=0.7,
    resource_scarcity=0.3,
)

# Modes: EXPLORE, SCOUT, EXPLOIT, TANDEM_RUN
```

**Biological basis:** Ant foraging behavior adapts to food availability and trail strength.

#### 4. **Task Allocation via Bidding**
Ants self-organize task allocation through response thresholds. Agents use Contract-Net protocol:

```python
# Agents bid on tasks based on capability match
confidence = agent.bid_confidence(task)

# Winner selected by auction (like ants responding to stimuli)
winner = auctioneer.select_winner(bids)
```

**Biological basis:** Response threshold model — ants with lower thresholds respond first to stimuli.

#### 5. **Collective Learning**
Ant colonies learn collectively through pheromone trail reinforcement. StigmergicSwarm learns through knowledge compounding:

```python
# Swarm discovers patterns from task history
patterns = knowledge.discover_patterns(task_history)

# Agents learn from each other's successes
await loser_agent.learn_from_peer(winner_result)
```

**Biological basis:** Colony-level learning through pheromone trail optimization.

#### 6. **Dynamic Specialization**
Ants develop specialized roles based on colony needs. Agents learn capabilities from successful tasks:

```python
# Agent learns new capability from successful execution
if success:
    capability = extract_capability_from_task(task)
    agent.capabilities.add(capability)
```

**Biological basis:** Age polyethism and behavioral specialization in ant colonies.

---

### ⭐ Novel Technical Contributions

Beyond biological inspiration, StigmergicSwarm introduces novel mechanisms:

#### 1. **Spectral Trace Propagation** (NOVEL)
Pheromone diffusion via spectral graph theory:

```python
# Build semantic graph over traces
graph = build_knn_graph(embeddings, k=8)

# Propagate pheromone via heat kernel diffusion
pheromone_new = pheromone + delta * exp(-τ * L) @ source
```

**Innovation:** Combines biological pheromone diffusion with modern graph signal processing.

#### 2. **Counterfactual Replay** (NOVEL)
Time-travel debugging for multi-agent systems:

```python
# Rewind to decision point
timeline.rewind_to(checkpoint_id)

# Apply perturbation (what if we chose different agent?)
timeline.perturb(OverrideBidWinner(new_winner))

# Replay and compare outcomes
diff = replayer.compare_timelines(original, perturbed)
```

**Innovation:** Enables "what-if" analysis for multi-agent decisions.

#### 3. **Temporal Knowledge Graph**
Time-aware entity relationships:

```python
# Entities evolve over time
graph.add_entity("Agent1", timestamp=t1, state={"capabilities": ["general"]})
graph.add_entity("Agent1", timestamp=t2, state={"capabilities": ["general", "security"]})

# Query historical states
state = graph.get_entity_at_time("Agent1", timestamp=t1)
```

**Innovation:** Tracks agent evolution and capability development over time.

---

## 🏗️ Architecture

### The Seven Core Mechanisms

1. **Stigmergic Blackboard** — Shared memory with pheromone lifecycle
2. **Contract-Net Protocol** — Distributed task allocation via bidding
3. **Parallel Execution** — Fan-out, ensemble, debate primitives
4. **Tiered Routing** — Cost-aware model selection (Flash/Pro/Ultra)
5. **Guardrails** — Policy enforcement at trace_write and tool_call points
6. **Spectral Propagation** ⭐ — Semantic pheromone diffusion
7. **Counterfactual Replay** ⭐ — Time-travel debugging

### How It Works: Ant Colony Analogy

```
┌─────────────────────────────────────────────────────────────┐
│                    ANT COLONY                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. Scout ants explore environment                          │
│  2. Find food, deposit pheromone trail                      │
│  3. Other ants sense pheromone, follow trail                │
│  4. Successful trails reinforced (more pheromone)           │
│  5. Failed trails evaporate (pheromone decay)               │
│  6. Colony learns optimal paths collectively                │
│  7. Ants specialize based on colony needs                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                            ↓
                    MAPS TO
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  STIGMERGICSWARM                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. Agents explore task space (foraging modes)              │
│  2. Execute tasks, post findings to blackboard              │
│  3. Other agents sense pheromones, bid on related tasks     │
│  4. Successful approaches reinforced (pheromone boost)      │
│  5. Old traces evaporate (pheromone decay)                  │
│  6. Swarm learns patterns collectively (knowledge compound) │
│  7. Agents learn capabilities from successful tasks         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Task Execution Flow

```
User submits task
       ↓
[1] Post TaskOffer to Blackboard (like ant finding food)
       ↓
[2] Agents sense pheromones at task location
       ↓
[3] Agents bid based on capability + pheromone signals
       ↓
[4] Auction selects winner (Contract-Net protocol)
       ↓
[5] Winner executes task (like ant retrieving food)
       ↓
[6] Post Finding to Blackboard (deposit pheromone)
       ↓
[7] Pheromone propagates to similar tasks (spectral diffusion)
       ↓
[8] Losers learn from winner (collective learning)
       ↓
[9] Swarm discovers patterns (knowledge compounding)
       ↓
Result returned to user
```

---

## 📊 Comparison with Other Frameworks

| Feature | Agency Swarm | CrewAI | AutoGen | **StigmergicSwarm** |
|---------|--------------|--------|---------|---------------------|
| **Coordination** | Hardcoded graph | Hardcoded roles | Hardcoded flow | ✅ Emergent (stigmergic) |
| **Task Allocation** | Manual routing | Fixed roles | Sequential | ✅ Dynamic bidding |
| **Learning** | None | None | None | ✅ Knowledge compounding |
| **Deduplication** | None | None | None | ✅ Semantic similarity |
| **Pheromone Navigation** | None | None | None | ✅ Multi-channel field |
| **Agent Evolution** | Static | Static | Static | ✅ Dynamic capabilities |
| **Collective Intelligence** | None | None | None | ✅ Cross-agent learning |
| **Biological Inspiration** | None | None | None | ✅ Ant colony behavior |
| **CLI** | None | Basic | None | ✅ Full-featured |

---

## 🧬 Biological Accuracy

All biological claims are backed by peer-reviewed research:

### Key References

1. **Stigmergy and Self-Organization**
   - Grassé, P.P. (1959). "La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp."
   - Theraulaz, G., & Bonabeau, E. (1999). "A brief history of stigmergy." *Artificial Life*, 5(2), 97-116.

2. **Pheromone Communication**
   - Hölldobler, B., & Wilson, E.O. (1990). *The Ants*. Harvard University Press.
   - Sumpter, D.J.T. (2010). *Collective Animal Behavior*. Princeton University Press.

3. **Foraging Strategies**
   - Deneubourg, J.L., et al. (1990). "The self-organizing exploratory pattern of the Argentine ant." *Journal of Insect Behavior*, 3(2), 159-168.
   - Detrain, C., & Deneubourg, J.L. (2006). "Self-organized structures in a superorganism: do ants 'behave' like molecules?" *Physics of Life Reviews*, 3(3), 162-187.

4. **Task Allocation**
   - Bonabeau, E., Theraulaz, G., & Deneubourg, J.L. (1996). "Quantitative study of the fixed threshold model for the regulation of division of labour in insect societies." *Proceedings of the Royal Society B*, 263(1376), 1565-1569.

5. **Collective Learning**
   - Czaczkes, T.J., Grüter, C., & Ratnieks, F.L.W. (2015). "Trail pheromones: an integrative view of their role in social insect colony organization." *Annual Review of Entomology*, 60, 581-599.

---

## 💻 Usage

### CLI Usage

```bash
# Initialize with guided setup
stigmergic-swarm init

# Execute a task
stigmergic-swarm run --task "Your task here"

# Interactive mode
stigmergic-swarm run --interactive

# Run demo
stigmergic-swarm demo --scenario security

# View statistics
stigmergic-swarm stats --detailed

# Check system health
stigmergic-swarm doctor

# Create custom agent
stigmergic-swarm create-agent SecurityExpert -c security_analysis
```

### Python API

```python
import asyncio
from stigmergic_swarm import Swarm
from stigmergic_swarm.agent.base import StigmergicAgent
from stigmergic_swarm.blackboard.pheromone_field import MultiChannelPheromones

# Define custom agent
class SecurityAgent(StigmergicAgent):
    @property
    def system_prompt(self):
        return "You are a security expert specializing in vulnerability analysis."
    
    async def execute(self, task_content, context_traces):
        description = task_content["description"]
        response = await self._call_llm(f"Analyze: {description}")
        return {"analysis": response}

# Create swarm with ant-inspired features
async def main():
    swarm = Swarm(
        name="SecuritySwarm",
        agents=[
            SecurityAgent(name="Agent1", capabilities=["security_analysis"]),
            SecurityAgent(name="Agent2", capabilities=["security_analysis"]),
            SecurityAgent(name="Agent3", capabilities=["security_analysis"]),
        ],
        # Enable pheromone field (ant trails)
        pheromone_field=MultiChannelPheromones(shape=(100, 100)),
        # Enable collective learning (colony intelligence)
        enable_memory=True,
        # Enable foraging strategies (exploration-exploitation)
        enable_exploration=True,
    )
    
    await swarm.start()
    
    # Execute task (like ants foraging for food)
    result = await swarm.execute_task(
        "Analyze this code for SQL injection vulnerabilities"
    )
    
    print(f"Winner: {result['winner']}")
    print(f"Result: {result['result']}")
    
    # View swarm intelligence metrics
    stats = await swarm.stats()
    print(f"Patterns discovered: {stats['knowledge_compounding']['patterns_discovered']}")
    print(f"Duplicates prevented: {stats['blackboard']['duplicates_prevented']}")
    
    await swarm.stop()

asyncio.run(main())
```

---

## 🎓 How Ants Inspire Each Feature

### 1. Pheromone Trails → Multi-Channel Pheromone Field

**Ant behavior:** Ants deposit different pheromones for different purposes:
- Trail pheromones guide foragers to food
- Alarm pheromones signal danger
- Recruitment pheromones call for help

**StigmergicSwarm:** Agents sense and deposit multiple pheromone types:
```python
# Sense pheromones before bidding
recruitment = field.sense("recruitment", position)  # Follow success
alarm = field.sense("alarm", position)              # Avoid failure

# Deposit pheromones after execution
if success:
    field.deposit("recruitment", position, strength=0.8)
else:
    field.deposit("alarm", position, strength=0.6)
```

### 2. Stigmergy → Shared Blackboard

**Ant behavior:** Ants don't communicate directly. They modify the environment (pheromone deposits), and other ants respond to these modifications.

**StigmergicSwarm:** Agents post traces to a shared blackboard:
```python
# Agent posts finding (modifies environment)
await agent.post_finding(task_id, result)

# Other agents read traces (sense environment)
traces = await blackboard.find_by_type(TraceType.FINDING)
```

### 3. Foraging Strategies → Exploration-Exploitation

**Ant behavior:** Ants balance exploration (searching new areas) and exploitation (following known trails) based on pheromone strength.

**StigmergicSwarm:** Agents switch foraging modes:
```python
# Low pheromone → explore
if pheromone_strength < 0.3:
    mode = ForagingMode.EXPLORE
# High pheromone → exploit
elif pheromone_strength > 0.7:
    mode = ForagingMode.EXPLOIT
```

### 4. Task Allocation → Contract-Net Bidding

**Ant behavior:** Ants self-organize task allocation through response thresholds. Ants with lower thresholds respond first to stimuli.

**StigmergicSwarm:** Agents bid on tasks based on confidence:
```python
# Agent calculates confidence (response threshold)
confidence = agent.bid_confidence(task)

# Auction selects winner (self-organization)
winner = auctioneer.select_winner(bids)
```

### 5. Colony Learning → Knowledge Compounding

**Ant behavior:** Colonies learn optimal paths through pheromone trail reinforcement. Successful trails get stronger, failed trails evaporate.

**StigmergicSwarm:** Swarm learns patterns from task history:
```python
# Discover patterns (like optimizing trails)
patterns = knowledge.discover_patterns(task_history)

# Recommend agents based on past success
recommendations = knowledge.get_recommendations(task)
```

### 6. Specialization → Dynamic Capabilities

**Ant behavior:** Ants develop specialized roles (foragers, nurses, soldiers) based on colony needs and individual experience.

**StigmergicSwarm:** Agents learn capabilities from successful tasks:
```python
# Agent learns new capability (specialization)
if task_successful:
    new_capability = extract_capability(task)
    agent.capabilities.add(new_capability)
```

---

## 📦 Installation

### Requirements

- Python 3.12+
- LLM Provider:
  - **Gemini API** (recommended) — Get key from [Google AI Studio](https://aistudio.google.com/apikey)
  - **Ollama** (local) — Install from [ollama.com](https://ollama.com)

### Install from Source

```bash
git clone https://github.com/yourusername/stigmergic-swarm.git
cd stigmergic-swarm
pip install -e .
```

### Verify Installation

```bash
stigmergic-swarm --version
stigmergic-swarm doctor
```

---

## 📚 Documentation

- **[Quick Start Guide](QUICK_START.md)** — Get started in 5 minutes
- **[CLI Guide](CLI_GUIDE.md)** — Complete CLI reference
- **[Architecture](ARCHITECTURE.md)** — Technical architecture
- **[Production Guide](PRODUCTION_READY.md)** — Deployment guide
- **[API Reference](docs/)** — Full API documentation

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=stigmergic_swarm --cov-report=html

# Run specific test
pytest tests/test_critical_fixes.py -v
```

---

## 🤝 Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Areas for Contribution

- Additional LLM providers (OpenAI, Anthropic, etc.)
- More biological ant behaviors
- Performance optimizations
- Documentation improvements
- Bug fixes and tests

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

### Biological Inspiration

This framework is inspired by decades of research in ant colony behavior:
- Pierre-Paul Grassé (stigmergy concept)
- Bert Hölldobler & E.O. Wilson (ant communication)
- Jean-Louis Deneubourg (self-organization)
- Guy Theraulaz & Eric Bonabeau (swarm intelligence)

### Technical Inspiration

- **Agency Swarm** — Multi-agent patterns
- **SpectralMesh** — Graph signal processing
- **LangGraph** — Agent orchestration

---

## 📊 Project Status

- ✅ **Production Ready** (v0.1.0)
- ✅ All core features implemented
- ✅ Comprehensive test coverage
- ✅ Full CLI support
- ✅ Complete documentation

---

## 🔗 Links

- **GitHub:** [github.com/yourusername/stigmergic-swarm](https://github.com/yourusername/stigmergic-swarm)
- **Documentation:** [Full docs](docs/)
- **Issues:** [Report bugs](https://github.com/yourusername/stigmergic-swarm/issues)
- **Discussions:** [Community](https://github.com/yourusername/stigmergic-swarm/discussions)

---

## 🌟 Star History

If you find StigmergicSwarm useful, please star the repository!

---

**Built with ❤️ and 🐜 by the StigmergicSwarm team**

**Version:** 0.1.0  
**Date:** May 14, 2026  
**Status:** Production Ready

---

## 🚀 Get Started Now

```bash
git clone https://github.com/yourusername/stigmergic-swarm.git
cd stigmergic-swarm
pip install -e .
stigmergic-swarm init
stigmergic-swarm run --task "Your first task"
```

**Let the swarm intelligence emerge!** 🐜✨
