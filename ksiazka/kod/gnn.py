"""Ch. 11: message passing in numpy. (1) GCN propagation with the normalised
adjacency and over-smoothing; (2) a node memory updated bucket by bucket and
read *before* the update, which keeps scoring causal."""
import numpy as np

rng = np.random.default_rng(2)
# two communities of 5 nodes joined by one edge
n = 10
A = np.zeros((n, n))
for block in (range(0, 5), range(5, 10)):
    for i in block:
        for j in block:
            if i != j:
                A[i, j] = 1
A[4, 5] = A[5, 4] = 1
A_hat = A + np.eye(n)
d = A_hat.sum(1)
P = A_hat / np.sqrt(d[:, None] * d[None, :])           # D^-1/2 (A + I) D^-1/2

X = np.vstack([rng.normal(+1, 1, (5, 4)), rng.normal(-1, 1, (5, 4))])   # community signal
for layers in (0, 1, 2, 8, 32):
    H = np.linalg.matrix_power(P, layers) @ X
    gap = np.linalg.norm(H[:5].mean(0) - H[5:].mean(0))
    spread = H.std(0).mean()
    print(f"GCN layers={layers:2d}: community gap = {gap:.2f}, node spread = {spread:.2f}")

# node memory: m_v <- (1 - a) m_v + a * mean(messages to v in bucket b); score uses m before update
events = [(0, 1, 0), (2, 3, 0), (1, 2, 1), (1, 3, 1), (1, 4, 1), (5, 6, 2), (2, 4, 2)]
mem = np.zeros(n)
alpha = 0.5
for b in range(3):
    in_bucket = [(s, v) for s, v, bb in events if bb == b]
    for s, v in in_bucket:                                # scoring reads memory before the update
        print(f"bucket {b}: score({s}->{v}) uses memory sender={mem[s]:.2f} recipient={mem[v]:.2f}")
    inbox = {}
    for s, v in in_bucket:
        inbox.setdefault(v, []).append(1.0 + mem[s])      # message carries the sender's state
    for v, msgs in inbox.items():
        mem[v] = (1 - alpha) * mem[v] + alpha * np.mean(msgs)
