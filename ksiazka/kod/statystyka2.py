"""Ch. 8: statistics a practitioner needs -- Wilson vs normal interval, a permutation
test, Holm correction, how many repetitions resolve a difference, and the naive vs
cluster bootstrap on clustered data."""
import math
import numpy as np
from scipy.stats import norm

rng = np.random.default_rng(11)

# 1. Wilson vs normal interval for a small proportion: 2 detections out of 60 attacks
k, n = 2, 60
p = k / n
half = 1.96 * math.sqrt(p * (1 - p) / n)
den = 1 + 1.96**2 / n
c = (p + 1.96**2 / (2 * n)) / den
h = 1.96 * math.sqrt(p * (1 - p) / n + 1.96**2 / (4 * n * n)) / den
print(f"1) {k}/{n}: normal [{p - half:.3f}, {p + half:.3f}]  Wilson [{c - h:.3f}, {c + h:.3f}]")

# 2. permutation test for a difference in means (two detectors, 12 seeds each, unpaired)
a = rng.normal(0.74, 0.03, 12)
b = rng.normal(0.71, 0.03, 12)
obs = a.mean() - b.mean()
pool = np.concatenate([a, b])
perm = [rng.permutation(pool) for _ in range(10000)]
pval = np.mean([abs(x[:12].mean() - x[12:].mean()) >= abs(obs) for x in perm])
print(f"2) permutation test: diff = {obs:.3f}, p = {pval:.4f}")

# 3. Holm correction for 6 comparisons
ps = np.array([0.001, 0.004, 0.012, 0.03, 0.04, 0.2])
order = np.argsort(ps)
adj = np.empty_like(ps)
running = 0.0
for rank, i in enumerate(order):
    running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
    adj[i] = running
print(f"3) Holm: raw {ps.tolist()} -> adjusted {np.round(adj, 3).tolist()}")

# 4. how many repetitions per candidate resolve a gap Delta under noise sigma
def reps_needed(delta, sigma, alpha=0.05, power=0.8):
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return math.ceil(2 * z**2 * sigma**2 / delta**2)


for ratio in (0.5, 1.0, 2.0):
    print(f"4) sigma/Delta = {ratio}: {reps_needed(1.0, ratio)} repetitions per candidate")

# 5. clustered data: 48 questions x 5 seeds, success is mostly a property of the question
q_rate = rng.choice([0.0, 1.0, 0.5], size=48, p=[0.3, 0.45, 0.25])
data = (rng.random((48, 5)) < q_rate[:, None]).astype(float)
flat = data.ravel()
naive = [rng.choice(flat, flat.size).mean() for _ in range(2000)]
clus = [data[rng.integers(0, 48, 48)].mean() for _ in range(2000)]
print(f"5) rate = {flat.mean():.3f}; naive 95% CI width = {np.ptp(np.percentile(naive, [2.5, 97.5])):.3f}, "
      f"cluster CI width = {np.ptp(np.percentile(clus, [2.5, 97.5])):.3f}")
