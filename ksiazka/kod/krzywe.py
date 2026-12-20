"""Ch. 4a: one detector, two prevalences. ROC does not change with prevalence;
precision-recall does. Plus calibration: a score is not a probability until checked."""
import numpy as np

rng = np.random.default_rng(23)


def curves(pos, neg):
    thr = np.sort(np.concatenate([pos, neg]))[::-1]
    tpr = np.array([(pos >= t).mean() for t in thr])
    fpr = np.array([(neg >= t).mean() for t in thr])
    return thr, tpr, fpr


for prevalence in (0.1, 0.001):
    n_neg = 100_000
    n_pos = int(n_neg * prevalence / (1 - prevalence))
    pos = rng.normal(2.0, 1, n_pos)
    neg = rng.normal(0.0, 1, n_neg)
    thr, tpr, fpr = curves(pos, neg)
    prec = tpr * n_pos / np.maximum(tpr * n_pos + fpr * n_neg, 1e-12)
    i = np.searchsorted(fpr, 0.01)                       # operating point FPR = 1%
    ap = np.sum(np.diff(np.concatenate([[0], tpr])) * prec)
    print(f"prevalence {prevalence:<6}: AUC = {np.trapezoid(tpr, fpr):.3f}, sens@1% = {tpr[i]:.2f}, "
          f"precision@1% = {prec[i]:.3f}, average precision = {ap:.3f}")

# calibration of a logistic-looking score trained at 10% prevalence, deployed at 0.1%
score = 1 / (1 + np.exp(-(np.concatenate([rng.normal(2, 1, 100), rng.normal(0, 1, 99_900)]) * 2 - 3)))
y = np.concatenate([np.ones(100), np.zeros(99_900)])
bins = np.quantile(score, [0.9, 0.99, 0.999, 1.0])
lo = 0.0
for hi in bins:
    m = (score > lo) & (score <= hi)
    print(f"score in ({lo:.3f}, {hi:.3f}]: mean score = {score[m].mean():.3f}, observed attack rate = {y[m].mean():.4f}")
    lo = hi
