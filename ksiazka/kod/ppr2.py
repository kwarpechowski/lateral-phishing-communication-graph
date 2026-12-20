"""Ch. 17: Personalized PageRank -- power-iteration convergence, the effect of the
damping factor on locality, and a dangling node. Graph: a path of 12 chunks plus a
shortcut, seed = chunk 0."""
import numpy as np

n = 12
edges = [(i, i + 1) for i in range(n - 1)] + [(2, 9)]
W = np.zeros((n, n))
for u, v in edges:
    W[u, v] = W[v, u] = 1.0
W[11, :] = 0
W[:, 11] = 0                                  # make chunk 11 dangling (no edges)
W[10, 11] = 1.0                               # ...reachable from 10, but with no way out


def ppr(W, seed, d, iters):
    out = W.sum(1)
    t = np.zeros(len(W))
    t[seed] = 1.0
    s = t.copy()
    for _ in range(iters):
        spread = np.zeros(len(W))
        for u in range(len(W)):
            if out[u] > 0:
                spread += s[u] * W[u] / out[u]
            else:
                spread += s[u] * t            # dangling mass returns to the seed
        s = (1 - d) * t + d * spread
    return s


exact = ppr(W, 0, 0.85, 500)
for k in (5, 10, 20, 50):
    err = np.abs(ppr(W, 0, 0.85, k) - exact).sum()
    print(f"d=0.85, {k:2d} iterations: L1 error = {err:.4f}  (0.85^{k} = {0.85**k:.4f})")
for d in (0.5, 0.85, 0.95):
    s = ppr(W, 0, d, 500)
    print(f"d={d}: mass within 2 hops of the seed = {s[:3].sum():.2f}, "
          f"rank of chunk 9 (shortcut) = {int(np.argsort(-s).tolist().index(9)) + 1}")
