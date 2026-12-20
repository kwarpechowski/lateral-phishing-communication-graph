"""Ch. 6: random vs chronological split under drift. 24 months of events; the
feature that separates attacks from legitimate traffic slowly changes (drift).
A random split mixes future months into training and overstates the score."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

rng = np.random.default_rng(5)
rows = []
for month in range(24):
    w = np.array([np.cos(month / 8), np.sin(month / 8)])     # direction of the signal drifts
    n = 2000
    y = (rng.random(n) < 0.05).astype(int)
    x = rng.normal(0, 1, (n, 2)) + 1.2 * y[:, None] * w        # attacks shifted along w
    rows.append((np.full(n, month), x, y))
month = np.concatenate([r[0] for r in rows])
X = np.vstack([r[1] for r in rows])
Y = np.concatenate([r[2] for r in rows])


def fit_score(train, test):
    m = LogisticRegression().fit(X[train], Y[train])
    return roc_auc_score(Y[test], m.predict_proba(X[test])[:, 1])


test = month >= 18                                            # last 6 months are "the future"
idx = np.arange(len(Y))
rand_train = rng.random(len(Y)) < 0.75                        # random 75% split over all months
print(f"random split (future leaks into training): AUC = {fit_score(rand_train, ~rand_train):.3f}")
print(f"chronological split (train < month 18)    : AUC = {fit_score(month < 18, test):.3f}")
# walk-forward: retrain every month on the previous 6 months, test on the next month
aucs = [fit_score((month >= t - 6) & (month < t), month == t) for t in range(18, 24)]
print(f"walk-forward, 6-month window, monthly     : AUC = {np.mean(aucs):.3f} "
      f"(per month {np.round(aucs, 3)})")
