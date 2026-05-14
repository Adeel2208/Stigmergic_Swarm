# Spectral Trace Propagation — Mathematical Specification

## Overview

Spectral Trace Propagation is StigmergicSwarm's first novel mechanism. It brings spectral methods from PDE solvers and graph signal processing into LLM agent coordination.

## The Problem

In classical stigmergy (Grassé 1959, Dorigo & Stützle 2004), pheromones occupy **physical space**. When a termite deposits pheromone at location (x, y), nearby locations receive diffused pheromone through spatial proximity. This creates **emergent coordination** — agents working on nearby tasks reinforce each other without direct communication.

LLM-coordination blackboards lack physical space. Traces are discrete, isolated items. Two agents working on semantically related problems (e.g., "auth complexity" and "session management bugs") post separate traces that never reinforce each other, even though they're addressing the same underlying issue.

## The Solution

We construct a **semantic space** over traces using embeddings, then let pheromones propagate spectrally through a graph Laplacian.

## Pipeline

### 1. Embedder

Every trace posted to the blackboard gets a semantic embedding:

```python
embedding = gemini.embed_content(
    model="models/text-embedding-004",
    content=trace.content_str,
    task_type="semantic_similarity",
)
```

Embeddings are cached in `SpectralStigmergicOperator._embeddings: dict[UUID, np.ndarray]`.

### 2. Graph Construction

Maintain a sparse k-NN graph over trace embeddings:

- **Nodes**: Traces (identified by UUID)
- **Edges**: Connect each trace to its k nearest neighbors (default k=8)
- **Weights**: Cosine similarity, thresholded at 0.6

The graph is rebuilt incrementally as traces post/evaporate (default rebuild interval: 60s).

**Adjacency matrix** W (sparse CSR format):
```
W[i,j] = cosine_similarity(embedding_i, embedding_j) if j in kNN(i) and sim >= 0.6
       = 0 otherwise
```

### 3. Normalized Graph Laplacian

Compute the normalized Laplacian:

```
L = I − D^(−1/2) W D^(−1/2)
```

where:
- I is the identity matrix
- D is the degree matrix: D[i,i] = Σ_j W[i,j]
- D^(−1/2) is the inverse square root of D

**Properties:**
- L is symmetric positive semi-definite
- Eigenvalues λ ∈ [0, 2]
- Eigenvectors form an orthonormal basis for the graph signal space

### 4. Spectral Pheromone Diffusion

When a trace receives reinforcement Δp (e.g., another agent acts on it), propagate to semantic neighbors via **heat-kernel diffusion**:

```
p ← p + Δp · exp(−τL) · e_i
```

where:
- p is the pheromone vector (one entry per trace)
- Δp is the reinforcement delta (default 0.1)
- τ is the diffusion time constant (default 0.5)
- L is the normalized Laplacian
- e_i is the indicator vector for the reinforced trace (1 at index i, 0 elsewhere)

**Intuition:** The matrix exponential exp(−τL) acts as a **low-pass filter** on the graph. It smooths the pheromone signal, allowing reinforcement to flow to semantically similar traces. The parameter τ controls the diffusion distance:
- Small τ → localized diffusion (only immediate neighbors)
- Large τ → global diffusion (entire graph)

**Implementation:** We use `scipy.sparse.linalg.expm_multiply` for efficient sparse matrix exponential:

```python
propagated = expm_multiply(-self.diffusion_time * self._laplacian, e_i)
```

Then apply the top-k propagated values to neighbor traces (non-blocking).

## Time Complexity

- **Per propagation**: O(n·k) where n = number of traces, k = neighbors per trace
- **Full decomposition**: O(n²) (done periodically, not per-trace)
- **Graph rebuild**: O(n² log n) for k-NN construction (done every 60s)

For n=1000 traces, k=8:
- Propagation: ~8,000 ops (< 1ms)
- Rebuild: ~1M ops (~100ms)

## Why It Matters

### 1. Cross-Cutting Theme Detection

The synthesizer agent queries `spectral_op.compute_neighborhood_heat(trace_id)` to find traces in hot semantic neighborhoods. Example:

```
Trace A: "High cyclomatic complexity in auth/login.py"
Trace B: "Missing error handling in auth/session.py"
Trace C: "Unclear docstrings in auth/permissions.py"
```

All three are in the "auth-related complexity" neighborhood. When Trace A is reinforced (an agent acts on it), Traces B and C receive propagated pheromone. The synthesizer sees the hot neighborhood and identifies "auth module refactor" as a cross-cutting theme.

### 2. Spectral Affinity Bidding

Agents can use `SpectralAffinityBid` strategy: agents that have contributed to a hot neighborhood are stronger candidates for related tasks. This creates **emergent specialization** — agents naturally gravitate toward their areas of past success.

### 3. Semantic Clustering

The spectral decomposition reveals **latent structure** in the trace space. The first k eigenvectors of L correspond to the k most significant "modes" of semantic variation. This can be visualized for debugging and dashboard display.

## Connection to SpectralMesh

The Spectral Stigmergic Operator is a direct application of the operator developed in ongoing research on novel deep learning architectures (SpectralMesh). In that work, the operator propagates information across irregular meshes using spectral decomposition; here, the same mathematical core propagates pheromone reinforcement across a semantic graph of agent traces.

The key insight: **spectral methods are domain-agnostic**. Whether you're solving PDEs on a mesh or coordinating LLM agents on a blackboard, the math is the same — you're propagating signals on a graph.

## References

1. Shuman, D. I., Narang, S. K., Frossard, P., Ortega, A., & Vandergheynst, P. (2013). "The Emerging Field of Signal Processing on Graphs." *IEEE Signal Processing Magazine*, 30(3), 83-98.

2. Chung, F. R. (1997). *Spectral Graph Theory*. American Mathematical Society.

3. Coifman, R. R., & Lafon, S. (2006). "Diffusion maps." *Applied and Computational Harmonic Analysis*, 21(1), 5-30.

4. Grassé, P. P. (1959). "La reconstruction du nid et les coordinations interindividuelles chez Bellicositermes natalensis et Cubitermes sp." *Insectes Sociaux*, 6(1), 41-80.

5. Dorigo, M., & Stützle, T. (2004). *Ant Colony Optimization*. MIT Press.

## Parameter Sensitivity

| Parameter | Default | Effect | Tuning Guidance |
|-----------|---------|--------|-----------------|
| k (neighbors) | 8 | Controls graph connectivity | Increase for denser graphs, decrease for sparser |
| similarity_threshold | 0.6 | Minimum edge weight | Increase to prune weak edges, decrease to include more |
| diffusion_time τ | 0.5 | Propagation distance | Increase for global diffusion, decrease for local |
| rebuild_interval | 60s | Graph freshness | Decrease for real-time updates, increase for efficiency |

## Failure Modes

1. **Embedding API failure**: Falls back to no spectral propagation (traces remain isolated)
2. **Graph too sparse**: If similarity_threshold is too high, graph disconnects → no propagation
3. **Graph too dense**: If k is too large, propagation becomes global → loses semantic structure
4. **Numerical instability**: For very large graphs (n > 10,000), matrix exponential can be unstable → use Krylov subspace methods

## Future Work

- **Adaptive τ**: Learn diffusion time from task outcomes
- **Multi-scale propagation**: Use multiple τ values for local + global effects
- **Directed graphs**: Model causal dependencies between traces
- **Temporal dynamics**: Incorporate trace age into edge weights
