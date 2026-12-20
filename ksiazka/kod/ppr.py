"""Ch. 8: Personalized PageRank on a small multiplex with layer weights
(the retrieval step of an LLM-free graph such as FrugalGraph)."""
import numpy as np

# 6 chunks; edges (u, v, weight, layer): 0 = embedding kNN, 1 = shared terms, 2 = same document
edges = [(0, 1, 0.9, 0), (1, 2, 0.8, 0), (3, 4, 0.9, 0), (2, 3, 0.4, 1), (4, 5, 0.7, 2), (0, 5, 0.3, 1)]


def ppr(n, edges, seeds, layer_w, damping=0.85, iters=100):
    W = np.zeros((n, n))
    for u, v, w, l in edges:
        W[u, v] += w * layer_w[l]
        W[v, u] += w * layer_w[l]
    P = W / np.maximum(W.sum(1, keepdims=True), 1e-12)   # row-stochastic transitions
    t = np.zeros(n)
    t[seeds] = 1 / len(seeds)
    s = t.copy()
    for _ in range(iters):
        s = (1 - damping) * t + damping * s @ P
    return s


for lw in ([1, 1, 1], [1, 0, 0], [1, 1, 3]):
    s = ppr(6, edges, [0], lw)
    print(f"layer weights {lw}: ranking {[int(i) for i in np.argsort(-s)]}")
    print(f"    scores {np.round(s, 3)}")
