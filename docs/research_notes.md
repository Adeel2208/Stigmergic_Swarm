# Research Notes — What's Novel vs. What's a Port

This document explicitly identifies what is novel in StigmergicSwarm versus what is a faithful port of existing research. This is the integrity discipline of the project.

## Classical Foundations (Ports)

### 1. Stigmergy (Grassé 1959, Dorigo & Stützle 2004)

**Original work:**
- Grassé, P. P. (1959). "La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp." *Insectes Sociaux*, 6(1), 41-80.
- Dorigo, M., & Stützle, T. (2004). *Ant Colony Optimization*. MIT Press.

**What we port:**
- Pheromone-based indirect coordination
- Exponential decay with configurable half-life
- Reinforcement when agents act on traces
- Evaporation threshold

**What we add:**
- Typed traces (task_offer, bid, finding, etc.) instead of uniform pheromone
- Semantic embedding space (see Novel Mechanisms below)

### 2. Blackboard Architecture (Hayes-Roth 1985)

**Original work:**
- Hayes-Roth, B. (1985). "A Blackboard Architecture for Control." *Artificial Intelligence*, 26(3), 251-321.

**What we port:**
- Shared memory substrate for agent coordination
- Opportunistic problem-solving (agents respond to blackboard state)
- Knowledge sources (agents) post partial solutions

**What we add:**
- Pheromone lifecycle management
- Spectral query primitives (find_spectral_neighbors)
- Async/await concurrency model

### 3. Contract-Net Protocol (Smith 1980)

**Original work:**
- Smith, R. G. (1980). "The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver." *IEEE Transactions on Computers*, C-29(12), 1104-1113.

**What we port:**
- Task announcement → bidding → award cycle
- Capability-based bid eligibility
- Distributed task allocation

**What we add:**
- Configurable auction strategies (MaxConfidencePerDollar, MinLatency, etc.)
- Partial contribution mechanism for losing bidders
- Integration with pheromone economy (bids post traces)

### 4. Ensemble Methods (Dietterich 2000)

**Original work:**
- Dietterich, T. G. (2000). "Ensemble Methods in Machine Learning." *Multiple Classifier Systems*, 1-15.

**What we port:**
- Majority voting
- Confidence averaging
- Parallel execution with aggregation

**What we add:**
- Async primitives (fan_out, ensemble, debate)
- Budget-aware short-circuiting
- Structured debate pattern (advocate-critic-judge)

### 5. Graph Signal Processing (Shuman et al. 2013)

**Original work:**
- Shuman, D. I., Narang, S. K., Frossard, P., Ortega, A., & Vandergheynst, P. (2013). "The Emerging Field of Signal Processing on Graphs." *IEEE Signal Processing Magazine*, 30(3), 83-98.

**What we port:**
- Normalized graph Laplacian
- Heat kernel diffusion
- Spectral decomposition for signal analysis

**What we add:**
- Application to LLM agent coordination (see Novel Mechanisms below)
- Semantic embedding graph construction
- Integration with pheromone economy

## Novel Mechanisms

### 1. Spectral Trace Propagation ⭐

**What's novel:**

This is the **first application of spectral operators to stigmergic LLM coordination**. While spectral methods on graphs are well-established (Shuman et al. 2013), and stigmergy is well-established (Grassé 1959, Dorigo 2004), **combining them in the context of LLM agent blackboards is new**.

**Key innovation:**
- Classical stigmergy: pheromones occupy physical space → spatial diffusion
- LLM blackboards: traces are discrete, isolated → no diffusion
- **Our contribution**: Construct a semantic space via embeddings, apply spectral diffusion

**Mathematical novelty:**
The heat-kernel diffusion operator `p ← p + Δp · exp(−τL) · e_i` is standard in graph signal processing. **What's novel is the application domain**: using it to propagate pheromone reinforcement across a semantic graph of LLM agent traces.

**Connection to SpectralMesh:**
The operator is a direct application of the Spectral Stigmergic Operator developed in ongoing research on novel deep learning architectures. In that work, the operator propagates information across irregular meshes; here, it propagates pheromone across a semantic graph. The mathematical core is the same; the application is new.

**Why it matters:**
- Enables cross-cutting theme detection (synthesizer queries spectral-hot neighborhoods)
- Supports spectral affinity bidding (agents specialize based on past contributions)
- Reveals latent structure in the trace space (first k eigenvectors = semantic modes)

**Prior art search:**
We are not aware of any prior work applying spectral graph methods to LLM agent coordination. If you know of relevant work, please open an issue!

### 2. Counterfactual Replay ⭐

**What's novel:**

This is the **first counterfactual debugger for multi-agent LLM systems**. While checkpointing and replay are standard in distributed systems (Chandy-Lamport snapshots, deterministic replay debugging), **applying them to LLM agent orchestration with perturbation support is new**.

**Key innovation:**
- Existing frameworks: re-run the whole thing with different prompts, no comparability
- **Our contribution**: Checkpoint every decision point, rewind to step N, perturb one variable, deterministically replay forward, compare outcomes

**What's borrowed:**
- Checkpointing: Standard in distributed systems (Chandy & Lamport 1985)
- Deterministic replay: Standard in debugging (Dunlap et al. 2002)
- Perturbation analysis: Standard in sensitivity analysis

**What's novel:**
- **Application to LLM agents**: Capturing blackboard state, RNG state, model temperatures, routing decisions, policy evaluations
- **Perturbation API**: Five perturbation types (OverrideModelTier, OverrideBidWinner, OverridePolicyRule, InjectFault, ChangeAgentInstruction)
- **Differ**: Structured comparison of timelines with cost delta, quality delta (auto-rated), latency delta

**Why it matters:**
- Production teams can debug multi-agent runs without full re-execution
- Answers "what if" questions: "What if we'd used Flash instead of Pro at step 7?"
- Enables A/B testing of routing policies, auction strategies, guardrail rules

**Prior art search:**
We are not aware of any prior work on counterfactual replay for LLM agent systems. If you know of relevant work, please open an issue!

## Incremental Contributions

### 1. Cost-Aware Tiered Routing

**What's borrowed:**
- Hierarchical scheduling: Standard in operating systems
- Complexity classification: Standard in triage systems

**What we add:**
- Integration with Gemini model tiers (Flash/Pro/Ultra)
- Budget tracking with graceful fallback
- Logged rationale for every routing decision (essential for demo storytelling)

**Novelty level:** Incremental. The idea of routing tasks to different model tiers based on complexity is not new (e.g., Anthropic's prompt caching, OpenAI's model selection). Our contribution is the **integration with the stigmergic blackboard and auction system**.

### 2. Inter-Agent Guardrails

**What's borrowed:**
- Policy enforcement: Standard in security systems
- PII redaction: Standard in data privacy
- Injection detection: Standard in LLM safety

**What we add:**
- YAML policy DSL for multi-agent systems
- Three enforcement points (trace_write, tool_call, audit)
- Integration with pheromone economy (guardrail events post audit traces)

**Novelty level:** Incremental. Guardrails for LLM systems are well-established (e.g., NeMo Guardrails, Guardrails AI). Our contribution is the **multi-agent coordination context** and **integration with the blackboard**.

## Summary Table

| Mechanism | Novelty | Prior Art | Our Contribution |
|-----------|---------|-----------|------------------|
| Stigmergic Blackboard | Port | Grassé 1959, Hayes-Roth 1985 | Typed traces, async primitives |
| Contract-Net Protocol | Port | Smith 1980 | Configurable strategies, partial contributions |
| Parallel Execution | Port | Dietterich 2000 | Async primitives, budget-aware |
| Tiered Routing | Incremental | Standard in OS/triage | Integration with blackboard + auction |
| Guardrails | Incremental | Standard in LLM safety | Multi-agent context, blackboard integration |
| **Spectral Propagation** | **Novel** | Shuman 2013 (graphs), Grassé 1959 (stigmergy) | **First application to LLM agent coordination** |
| **Counterfactual Replay** | **Novel** | Chandy-Lamport 1985 (checkpointing) | **First debugger for multi-agent LLM systems** |

## References

### Classical Foundations
1. Grassé, P. P. (1959). "La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp." *Insectes Sociaux*, 6(1), 41-80.
2. Dorigo, M., & Stützle, T. (2004). *Ant Colony Optimization*. MIT Press.
3. Hayes-Roth, B. (1985). "A Blackboard Architecture for Control." *Artificial Intelligence*, 26(3), 251-321.
4. Smith, R. G. (1980). "The Contract Net Protocol." *IEEE Transactions on Computers*, C-29(12), 1104-1113.
5. Dietterich, T. G. (2000). "Ensemble Methods in Machine Learning." *Multiple Classifier Systems*, 1-15.
6. Shuman, D. I., et al. (2013). "The Emerging Field of Signal Processing on Graphs." *IEEE Signal Processing Magazine*, 30(3), 83-98.

### Distributed Systems
7. Chandy, K. M., & Lamport, L. (1985). "Distributed Snapshots: Determining Global States of Distributed Systems." *ACM Transactions on Computer Systems*, 3(1), 63-75.
8. Dunlap, G. W., et al. (2002). "ReVirt: Enabling Intrusion Analysis through Virtual-Machine Logging and Replay." *OSDI*, 2, 211-224.

### LLM Safety
9. Rebedea, T., et al. (2023). "NeMo Guardrails: A Toolkit for Controllable and Safe LLM Applications with Programmable Rails." *arXiv preprint arXiv:2310.10501*.

## Acknowledgments

We stand on the shoulders of giants. This framework would not exist without decades of research in multi-agent systems, graph theory, and distributed systems. We are grateful to the researchers whose work we build upon.

If you believe we have misattributed or overlooked relevant prior work, please open an issue. We are committed to accurate attribution.
