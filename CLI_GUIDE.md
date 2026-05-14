# 🐜 StigmergicSwarm CLI Guide

**Complete guide to using the StigmergicSwarm command-line interface.**

---

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Commands](#commands)
4. [LLM Providers](#llm-providers)
5. [Configuration](#configuration)
6. [Examples](#examples)
7. [Troubleshooting](#troubleshooting)

---

## Installation

### From Source

```bash
cd stigmergic-swarm
pip install -e .
```

### Verify Installation

```bash
stigmergic-swarm --version
```

---

## Quick Start

### 1. Initialize StigmergicSwarm

Run the interactive setup wizard:

```bash
stigmergic-swarm init
```

This will:
- Detect available LLM providers
- Guide you through API key setup (Gemini) or Ollama installation
- Create default configuration
- Initialize directory structure

### 2. Run Your First Task

```bash
stigmergic-swarm run --task "Explain how photosynthesis works"
```

### 3. Try a Demo

```bash
stigmergic-swarm demo
```

---

## Commands

### `init` — Interactive Setup

Initialize StigmergicSwarm with guided setup.

```bash
stigmergic-swarm init
```

**What it does:**
- Detects available LLM providers (Gemini API, Ollama)
- Guides API key setup for Gemini
- Guides Ollama installation and model selection
- Creates configuration file at `~/.stigmergic_swarm/config.yaml`
- Initializes directory structure

**Example:**

```bash
$ stigmergic-swarm init

🐜 Welcome to StigmergicSwarm!
============================================================

Step 1: Choose LLM Provider

🔍 Detecting available providers...
✅ Detected: gemini (gemini-2.0-flash-exp)
Use gemini? [Y/n]: y

💾 Configuration saved to: ~/.stigmergic_swarm/config.yaml
📁 Initialized directories in: ~/.stigmergic_swarm

✅ Setup Complete!
```

---

### `run` — Execute Tasks

Run a swarm with the specified configuration.

```bash
stigmergic-swarm run [OPTIONS]
```

**Options:**
- `--config, -c PATH` — Path to config file (default: `~/.stigmergic_swarm/config.yaml`)
- `--task, -t TEXT` — Task description to execute
- `--agents, -a INTEGER` — Number of agents (default: 3)
- `--interactive, -i` — Interactive mode

**Examples:**

```bash
# Execute a single task
stigmergic-swarm run --task "Analyze security vulnerabilities in a login form"

# Use custom config
stigmergic-swarm run --config my_config.yaml --task "Write a haiku"

# Interactive mode
stigmergic-swarm run --interactive

# More agents
stigmergic-swarm run --agents 5 --task "Research quantum computing"
```

**Interactive Mode:**

```bash
$ stigmergic-swarm run --interactive

Interactive Mode
Enter tasks to execute. Type 'quit' or 'exit' to stop.

Task> Explain machine learning
[Executing...]
✅ Result
Agent: Agent1
Machine learning is a subset of artificial intelligence...

Task> quit
✅ Swarm stopped
```

---

### `config` — Manage Configuration

View, edit, or reset configuration.

```bash
stigmergic-swarm config [OPTIONS]
```

**Options:**
- `--show, -s` — Show current configuration
- `--edit, -e` — Edit configuration in editor
- `--reset, -r` — Reset to defaults

**Examples:**

```bash
# Show current config
stigmergic-swarm config --show

# Edit config
stigmergic-swarm config --edit

# Reset to defaults
stigmergic-swarm config --reset
```

**Configuration Structure:**

```yaml
llm:
  provider: gemini  # or ollama
  model: gemini-2.0-flash-exp

swarm:
  name: MySwarm
  enable_memory: true
  enable_exploration: true
  enable_pheromones: true

blackboard:
  eviction_interval_sec: 30
  pheromone_half_life_sec: 120

router:
  budget_usd: 10.0

paths:
  memory: ~/.stigmergic_swarm/memory
  logs: ~/.stigmergic_swarm/logs
  data: ~/.stigmergic_swarm/data
```

---

### `stats` — View Statistics

View swarm statistics and performance metrics.

```bash
stigmergic-swarm stats [OPTIONS]
```

**Options:**
- `--swarm, -s TEXT` — Swarm name
- `--detailed, -d` — Show detailed statistics

**Examples:**

```bash
# View overview
stigmergic-swarm stats

# Detailed stats
stigmergic-swarm stats --detailed

# Specific swarm
stigmergic-swarm stats --swarm MySwarm --detailed
```

**Output:**

```
📊 StigmergicSwarm Statistics

Overview: MySwarm
┌─────────────────────────┬──────────┐
│ Metric                  │ Value    │
├─────────────────────────┼──────────┤
│ Total Tasks             │ 42       │
│ Successful              │ 38       │
│ Failed                  │ 4        │
│ Success Rate            │ 90.5%    │
│ Total Cost              │ $0.1250  │
│ Avg Latency             │ 8.50s    │
│                         │          │
│ Intelligence Metrics    │          │
│ Active Traces           │ 156      │
│ Duplicates Prevented    │ 12       │
│ Patterns Discovered     │ 8        │
│ Insights Extracted      │ 15       │
│ Capabilities Learned    │ 5        │
└─────────────────────────┴──────────┘
```

---

### `demo` — Run Interactive Demo

Run a demo scenario to see StigmergicSwarm in action.

```bash
stigmergic-swarm demo [OPTIONS]
```

**Options:**
- `--scenario, -s CHOICE` — Demo scenario: `basic`, `security`, `research` (default: `basic`)

**Examples:**

```bash
# Basic demo
stigmergic-swarm demo

# Security demo
stigmergic-swarm demo --scenario security

# Research demo
stigmergic-swarm demo --scenario research
```

**Scenarios:**

1. **Basic** — General-purpose tasks (math, writing, analysis)
2. **Security** — Security analysis and vulnerability assessment
3. **Research** — Research synthesis and critical analysis

---

### `doctor` — System Health Check

Check system health and dependencies.

```bash
stigmergic-swarm doctor
```

**What it checks:**
- Python version (3.12+ recommended)
- Core dependencies
- Configuration file
- LLM provider availability
- Directory structure
- File permissions

**Example Output:**

```
🏥 StigmergicSwarm Health Check

Health Check Results
┌────────────────────┬────────┬─────────────────────────────┐
│ Check              │ Status │ Details                     │
├────────────────────┼────────┼─────────────────────────────┤
│ Python Version     │ ✅     │ Python 3.12.0               │
│ Core Dependencies  │ ✅     │ All 9 core dependencies OK  │
│ Configuration      │ ✅     │ Configuration found         │
│ LLM Providers      │ ✅     │ Gemini ✅, Ollama ✅        │
│ Directory Structure│ ✅     │ All directories exist       │
│ Permissions        │ ✅     │ Write permissions OK        │
└────────────────────┴────────┴─────────────────────────────┘

✅ All checks passed!
Your StigmergicSwarm installation is healthy.
```

---

### `create-agent` — Create Custom Agent

Create a new agent template.

```bash
stigmergic-swarm create-agent AGENT_NAME [OPTIONS]
```

**Options:**
- `--capabilities, -c TEXT` — Agent capabilities (multiple allowed)
- `--model, -m TEXT` — LLM model (default: `gemini-2.0-flash-exp`)

**Examples:**

```bash
# Create security expert agent
stigmergic-swarm create-agent SecurityExpert \
  -c security_analysis \
  -c code_review \
  -c penetration_testing

# Create data analyst agent
stigmergic-swarm create-agent DataAnalyst \
  -c data_analysis \
  -c statistics \
  -c visualization

# Create with custom model
stigmergic-swarm create-agent Researcher \
  -c research \
  -c synthesis \
  -m gemini-1.5-pro
```

**Output:**

```
👤 Creating Agent: SecurityExpert

✅ Agent created: ~/.stigmergic_swarm/agents/securityexpert.py

Agent Code:
[Generated Python code displayed]

Usage:
from securityexpert import SecurityExpert
from stigmergic_swarm import Swarm

swarm = Swarm(
    name="MySwarm",
    agents=[SecurityExpert()],
    enable_memory=True,
)
```

---

### `examples` — Show Usage Examples

Display usage examples.

```bash
stigmergic-swarm examples
```

---

## LLM Providers

StigmergicSwarm supports two LLM providers:

### 1. Gemini API (Cloud-based)

**Pros:**
- Fast and reliable
- No local installation
- Latest models

**Cons:**
- Requires API key
- Costs money (but very cheap)
- Requires internet

**Setup:**

1. Get API key from [Google AI Studio](https://aistudio.google.com/apikey)
2. Run `stigmergic-swarm init` and choose Gemini
3. Enter your API key

**Models:**
- `gemini-2.0-flash-exp` — Fast, cheap (recommended)
- `gemini-1.5-pro` — Balanced
- `gemini-1.5-flash` — Fastest

**Pricing:**
- Flash: ~$0.10 per 1M tokens
- Pro: ~$1.25 per 1M tokens

---

### 2. Ollama (Local)

**Pros:**
- Free
- Private (runs locally)
- No API key needed

**Cons:**
- Requires installation
- Slower than cloud
- Requires disk space

**Setup:**

1. Install Ollama:
   - **macOS/Linux:** `curl -fsSL https://ollama.com/install.sh | sh`
   - **Windows:** Download from [ollama.com/download](https://ollama.com/download)

2. Start Ollama:
   ```bash
   ollama serve
   ```

3. Run `stigmergic-swarm init` and choose Ollama

4. Select a model (will be downloaded automatically):
   - `llama3.2` — 3B params (recommended)
   - `llama3.2:1b` — 1B params (fastest)
   - `mistral` — 7B params (best quality)

**Models:**
- See all models: `ollama list`
- Pull a model: `ollama pull llama3.2`

---

## Configuration

### Configuration File Location

Default: `~/.stigmergic_swarm/config.yaml`

### Configuration Options

```yaml
# LLM Provider
llm:
  provider: gemini  # or ollama
  model: gemini-2.0-flash-exp
  # For Ollama:
  # base_url: http://localhost:11434

# Swarm Settings
swarm:
  name: MySwarm
  enable_memory: true        # Knowledge compounding
  enable_exploration: true   # Exploration-exploitation balance
  enable_pheromones: true    # Pheromone navigation

# Blackboard Settings
blackboard:
  eviction_interval_sec: 30      # How often to evict old traces
  pheromone_half_life_sec: 120   # Pheromone decay rate

# Router Settings
router:
  budget_usd: 10.0  # Maximum spend per session

# Paths
paths:
  memory: ~/.stigmergic_swarm/memory
  logs: ~/.stigmergic_swarm/logs
  data: ~/.stigmergic_swarm/data
```

### Environment Variables

```bash
# Gemini API key
export GOOGLE_API_KEY="your-api-key"
# or
export GEMINI_API_KEY="your-api-key"

# Ollama base URL (if not default)
export OLLAMA_BASE_URL="http://localhost:11434"

# Log level
export STIGMERGIC_SWARM_LOG_LEVEL="INFO"
```

---

## Examples

### Example 1: Simple Task Execution

```bash
stigmergic-swarm run --task "Explain quantum entanglement"
```

### Example 2: Security Analysis

```bash
stigmergic-swarm run \
  --task "Analyze this code for SQL injection vulnerabilities: SELECT * FROM users WHERE id = $id" \
  --agents 3
```

### Example 3: Interactive Session

```bash
stigmergic-swarm run --interactive
```

### Example 4: Custom Configuration

```bash
# Create custom config
cat > my_config.yaml << EOF
llm:
  provider: ollama
  model: llama3.2
swarm:
  name: ResearchSwarm
  enable_memory: true
EOF

# Use it
stigmergic-swarm run --config my_config.yaml --task "Research AI safety"
```

### Example 5: Create and Use Custom Agent

```bash
# Create agent
stigmergic-swarm create-agent DataScientist \
  -c data_analysis \
  -c statistics \
  -c machine_learning

# Use in Python
python << EOF
import asyncio
from stigmergic_swarm import Swarm
from datascientist import DataScientist

async def main():
    swarm = Swarm(
        name="DataSwarm",
        agents=[DataScientist()],
        enable_memory=True,
    )
    
    await swarm.start()
    result = await swarm.execute_task("Analyze this dataset...")
    print(result)
    await swarm.stop()

asyncio.run(main())
EOF
```

---

## Troubleshooting

### Issue: "No configuration found"

**Solution:**
```bash
stigmergic-swarm init
```

### Issue: "Gemini API key not configured"

**Solution:**
```bash
export GOOGLE_API_KEY="your-api-key"
# or run init again
stigmergic-swarm init
```

### Issue: "Ollama not available"

**Solution:**
```bash
# Check if Ollama is running
ollama list

# If not, start it
ollama serve

# Pull a model
ollama pull llama3.2
```

### Issue: "google-generativeai not installed"

**Solution:**
```bash
pip install google-generativeai
```

### Issue: "Permission denied"

**Solution:**
```bash
chmod -R u+w ~/.stigmergic_swarm
```

### Issue: "Command not found: stigmergic-swarm"

**Solution:**
```bash
# Reinstall
cd stigmergic-swarm
pip install -e .

# Or use Python module
python -m stigmergic_swarm.cli.main --help
```

### Check System Health

```bash
stigmergic-swarm doctor
```

---

## Advanced Usage

### Python API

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

# Create swarm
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
    
    stats = await swarm.stats()
    print(stats)
    
    await swarm.stop()

asyncio.run(main())
```

---

## Getting Help

- **Documentation:** See `README.md`, `ARCHITECTURE.md`, `PRODUCTION_READY.md`
- **Examples:** `stigmergic-swarm examples`
- **Health Check:** `stigmergic-swarm doctor`
- **GitHub Issues:** [Report bugs](https://github.com/yourusername/stigmergic-swarm/issues)

---

**Built with ❤️ and 🐜 by the StigmergicSwarm team**

**Version:** 0.1.0  
**Date:** May 14, 2026
