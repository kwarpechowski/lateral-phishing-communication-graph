"""Ch. 5: paired comparison of two detectors over seeds -- bootstrap CI of the
mean difference, Wilcoxon signed-rank test and Cliff's delta."""
import numpy as np
from scipy.stats import wilcoxon

rng = np.random.default_rng(7)
seeds = 20
a = 0.70 + rng.normal(0, 0.03, seeds)          # AUC of detector A per seed
b = a - 0.05 + rng.normal(0, 0.02, seeds)      # detector B: worse by ~0.05, correlated with A
d = a - b

boot = np.array([rng.choice(d, seeds).mean() for _ in range(2000)])
lo, hi = np.percentile(boot, [2.5, 97.5])
stat, p = wilcoxon(a, b)
cliff = (np.sign(a[:, None] - b[None, :])).mean()
print(f"mean diff = {d.mean():.3f}, 95% CI [{lo:.3f}, {hi:.3f}]")
print(f"Wilcoxon p = {p:.2e}, Cliff's delta = {cliff:.2f}")
# what an unpaired view would say
print(f"unpaired: A = {a.mean():.3f} +- {a.std(ddof=1):.3f}, B = {b.mean():.3f} +- {b.std(ddof=1):.3f}")
