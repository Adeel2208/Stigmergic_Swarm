# 🚀 StigmergicSwarm Quick Start

**Get started with StigmergicSwarm in 5 minutes!**

---

## Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/yourusername/stigmergic-swarm.git
cd stigmergic-swarm
```

### Step 2: Install Dependencies

```bash
pip install -e .
```

This will install:
- Core framework
- CLI tools
- All dependencies

### Step 3: Verify Installation

```bash
stigmergic-swarm --version
```

You should see: `stigmergic-swarm, version 0.1.0`

---

## First-Time Setup

### Interactive Setup Wizard

```bash
stigmergic-swarm init
```

This will guide you through:
1. **LLM Provider Selection** — Choose between Gemini API or Ollama
2. **Configuration** — Set up your preferences
3. **Directory Initialization** — Create necessary folders

### Option 1: Gemini API (Cloud)

**Recommended for beginners** — Fast, reliable, easy setup.

1. Get API key from [Google AI Studio](https://aistudio.google.com/apikey)
2. Run `stigmergic-swarm init`
3. Choose "Gemini"
4. Enter your API key

**Cost:** ~$0.10 per 1M tokens (very cheap!)

### Option 2: Ollama (Local)

**For privacy and offline use** — Free, runs locally.

1. Install Ollama:
   ```bash
   # macOS/Linux
   curl -fsSL https://ollama.com/install.sh | sh
   
   # Windows: Download from ollama.com/download
   ```

2. Start Ollama:
   ```bash
   ollama serve
   ```

3. Run setup:
   ```bash
   stigmergic-swarm init
   ```

4. Choose "Ollama"
5. Select a model (llama3.2 recommended)

---

## Your First Task

### Execute a Simple Task

```bash
stigmergic-swarm run --task "Explain how photosynthesis works"
```

You'll see:
- Progress indicator
- Agent selection (via auction)
- Result display
- Statistics

### Try Interactive Mode

```bash
stigmergic-swarm run --interactive
```

Then enter tasks one by one:
```
Task> Explain quantum computing
[Result displayed]

Task> Write a haiku about AI
[Result displayed]

Task> quit
```

---

## Explore Features

### Run a Demo

```bash
# Basic demo
stigmergic-swarm demo

# Security analysis demo
stigmergic-swarm demo --scenario security

# Research demo
stigmergic-swarm demo --scenario research
```

### Check System Health

```bash
stigmergic-swarm doctor
```

This checks:
- Python version
- Dependencies
- Configuration
- LLM providers
- Permissions

### View Statistics

```bash
stigmergic-swarm stats --detailed
```

See:
- Tasks executed
- Success rate
- Cost analysis
- Agent evolution
- Patterns discovered

### Create Custom Agent

```bash
stigmergic-swarm create-agent SecurityExpert \
  -c security_analysis \
  -c code_review \
  -c penetration_testing
```

This generates a Python file with a complete agent template.

---

## Configuration

### View Current Config

```bash
stigmergic-swarm config --show
```

### Edit Config

```bash
stigmergic-swarm config --edit
```

### Configuration File

Located at: `~/.stigmergic_swarm/config.yaml`

```yaml
llm:
  provider: gemini  # or ollama
  model: gemini-2.0-flash-exp

swarm:
  name: MySwarm
  enable_memory: true        # Learn from tasks
  enable_exploration: true   # Exploration-exploitation
  enable_pheromones: true    # Pheromone navigation

router:
  budget_usd: 10.0  # Max spend per session
```

---

## Common Tasks

### Security Analysis

```bash
stigmergic-swarm run --task "Analyze this code for SQL injection: SELECT * FROM users WHERE id = $id"
```

### Code Review

```bash
stigmergic-swarm run --task "Review this function for bugs and suggest improvements: [paste code]"
```

### Research

```bash
stigmergic-swarm run --task "Summarize recent advances in quantum computing"
```

### Creative Writing

```bash
stigmergic-swarm run --task "Write a short story about AI and humanity"
```

### Data Analysis

```bash
stigmergic-swarm run --task "Analyze this dataset and find patterns: [paste data]"
```

---

## Python API

You can also use StigmergicSwarm programmatically:

```python
import asyncio
from stigmergic_swarm import Swarm
from stigmergic_swarm.agent.base import StigmergicAgent
from stigmergic_swarm.blackboard.pheromone_field import MultiChannelPheromones

# Create custom agent
class MyAgent(StigmergicAgent):
    @property
    def system_prompt(self):
        return "You are a helpful assistant."
    
    async def execute(self, task_content, context_traces):
        response = await self._call_llm(task_content["description"])
        return {"response": response}

# Create and run swarm
async def main():
    swarm = Swarm(
        name="MySwarm",
        agents=[
            MyAgent(name="Agent1", capabilities=["general"]),
            MyAgent(name="Agent2", capabilities=["general"]),
        ],
        pheromone_field=MultiChannelPheromones(shape=(100, 100)),
        enable_memory=True,
        enable_exploration=True,
    )
    
    await swarm.start()
    result = await swarm.execute_task("Your task here")
    print(result)
    await swarm.stop()

asyncio.run(main())
```

---

## Troubleshooting

### "No module named 'structlog'"

```bash
pip install -e .
```

### "Gemini API key not configured"

```bash
export GOOGLE_API_KEY="your-api-key"
# or
stigmergic-swarm init
```

### "Ollama not available"

```bash
# Check if running
ollama list

# Start Ollama
ollama serve

# Pull a model
ollama pull llama3.2
```

### "Command not found: stigmergic-swarm"

```bash
# Reinstall
pip install -e .

# Or use Python module
python -m stigmergic_swarm.cli.main --help
```

### Check System Health

```bash
stigmergic-swarm doctor
```

---

## Next Steps

### Learn More

- **CLI Guide:** See `CLI_GUIDE.md` for comprehensive documentation
- **Architecture:** See `ARCHITECTURE.md` for technical details
- **Production Guide:** See `PRODUCTION_READY.md` for deployment

### Explore Examples

```bash
stigmergic-swarm examples
```

### Join Community

- **GitHub:** [Report issues](https://github.com/yourusername/stigmergic-swarm/issues)
- **Discussions:** Share your use cases
- **Contribute:** Submit pull requests

---

## Key Features

### 🐜 True Decentralization
- No central controller
- Stigmergic coordination
- Emergent behavior

### 🧠 Smart Colony
- Learns from every task
- Patterns emerge automatically
- Collective intelligence

### 🚫 No Repetition
- Automatic task deduplication
- Semantic similarity detection
- Efficient resource usage

### 🗺️ Pheromone Navigation
- Agents sense pheromones
- Follow successful trails
- Avoid failure zones

### 📈 Agent Evolution
- Learn capabilities from tasks
- Specialize naturally
- Cross-agent knowledge transfer

### ⭐ Novel Features
- Spectral trace propagation
- Counterfactual replay
- Temporal knowledge graph
- 4-layer memory stack

---

## What Makes It Special

| Feature | Agency Swarm | CrewAI | AutoGen | **StigmergicSwarm** |
|---------|--------------|--------|---------|---------------------|
| Decentralization | ❌ | ❌ | ❌ | ✅ |
| Learning | ❌ | ❌ | ❌ | ✅ |
| Deduplication | ❌ | ❌ | ❌ | ✅ |
| Pheromone Navigation | ❌ | ❌ | ❌ | ✅ |
| Agent Evolution | ❌ | ❌ | ❌ | ✅ |
| CLI | ❌ | ❌ | ❌ | ✅ |

---

## Support

### Documentation
- `README.md` — Overview
- `CLI_GUIDE.md` — Complete CLI reference
- `ARCHITECTURE.md` — Technical architecture
- `PRODUCTION_READY.md` — Deployment guide

### Commands
- `stigmergic-swarm --help` — Command help
- `stigmergic-swarm examples` — Usage examples
- `stigmergic-swarm doctor` — Health check

### Community
- GitHub Issues
- Discussions
- Pull Requests

---

**Built with ❤️ and 🐜 by the StigmergicSwarm team**

**Version:** 0.1.0  
**Date:** May 14, 2026  
**Status:** ✅ Production Ready

---

**Get started now:**
```bash
git clone https://github.com/yourusername/stigmergic-swarm.git
cd stigmergic-swarm
pip install -e .
stigmergic-swarm init
```

🚀 **Happy swarming!** 🐜
