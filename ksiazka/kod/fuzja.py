"""Ch. 14: fusing three detectors -- mean of percentile ranks (no labels), stacking
with logistic regression on out-of-fold ranks, and the leaky variant that fits the
fuser on the same events it is evaluated on. Two regimes: complementary detectors,
and one dominant detector."""
import numpy as np
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

rng = np.random.default_rng(13)


def make(regime, n=6000):
    y = (rng.random(n) < 0.1).astype(int)
    victim = rng.integers(0, 300, n)                     # groups for the split
    kind = rng.integers(0, 2, n)                         # two attack sub-types
    if regime == "complementary":                        # det A sees type 0, det B sees type 1
        a = rng.normal(0, 1, n) + 1.5 * y * (kind == 0)
        b = rng.normal(0, 1, n) + 1.5 * y * (kind == 1)
        c = rng.normal(0, 1, n) + 0.6 * y
    else:                                                # det A dominates, B and C are weak
        a = rng.normal(0, 1, n) + 2.5 * y
        b = rng.normal(0, 1, n) + 0.3 * y
        c = rng.normal(0, 1, n) + 0.3 * y
    return np.column_stack([a, b, c]), y, victim


def pct(x):
    return rankdata(x) / len(x)


for regime in ("complementary", "dominant"):
    X, y, g = make(regime)
    R = np.column_stack([pct(X[:, j]) for j in range(3)])
    singles = [roc_auc_score(y, X[:, j]) for j in range(3)]
    mean_rank = roc_auc_score(y, R.mean(1))
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(R, y, g):
        oof[te] = LogisticRegression().fit(R[tr], y[tr]).predict_proba(R[te])[:, 1]
    leaky = LogisticRegression().fit(R, y).predict_proba(R)[:, 1]
    print(f"{regime:<13} best single = {max(singles):.3f}  mean-rank = {mean_rank:.3f}  "
          f"stacked OOF = {roc_auc_score(y, oof):.3f}  stacked in-sample = {roc_auc_score(y, leaky):.3f}")
