"""Ch. 15: egonet features (in the spirit of OddBall). For every node: N = number of
neighbours, E = number of edges inside its egonet. Normal nodes roughly follow a
power law E ~ N^a; a planted near-clique and a planted star deviate in opposite
directions. Score = distance from the fitted line in log-log space."""
import numpy as np

rng = np.random.default_rng(21)
n = 300
A = np.zeros((n, n), dtype=bool)
for i in range(n):                                  # sparse random background
    for j in rng.choice(n, 3, replace=False):
        if i != j:
            A[i, j] = A[j, i] = True
clique = list(range(10, 22))                        # planted near-clique (e.g. fabricated ring)
for i in clique:
    for j in clique:
        if i != j and rng.random() < 0.9:
            A[i, j] = A[j, i] = True
star_center = 150                                   # planted star (e.g. one sender, many new recipients)
for j in rng.choice([k for k in range(n) if k != 150], 40, replace=False):
    A[star_center, j] = A[j, star_center] = True

N = A.sum(1)
E = np.array([N[i] + A[np.ix_(np.flatnonzero(A[i]), np.flatnonzero(A[i]))].sum() // 2 for i in range(n)])
x, y = np.log(N), np.log(E)
a, b = np.polyfit(x, y, 1)
resid = y - (a * x + b)
score = np.abs(resid) * np.log(N + 1)              # weight by size, as OddBall-style scores do
top = np.argsort(-score)[:15]
print(f"fit: E ~ N^{a:.2f}")
print("top-15 anomalies:", sorted(int(t) for t in top))
print(f"clique members found: {len(set(top) & set(clique))}/{len(clique)}, star centre found: {star_center in top}")
print(f"star centre residual = {resid[star_center]:+.2f} (below the line), "
      f"mean clique residual = {resid[clique].mean():+.2f} (above)")
