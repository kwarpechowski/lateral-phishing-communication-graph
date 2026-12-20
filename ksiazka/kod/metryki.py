"""Ch. 3: AUC from scratch, sensitivity at a fixed FPR with the expected-budget
tie convention, and base-rate arithmetic."""
import numpy as np


def auc(scores_pos, scores_neg):
    """P(score_pos > score_neg) + 0.5 * P(tie) -- the Mann-Whitney definition."""
    p = np.asarray(scores_pos)[:, None]
    n = np.asarray(scores_neg)[None, :]
    return float((p > n).mean() + 0.5 * (p == n).mean())


def sensitivity_at_fpr(scores_pos, scores_neg, fpr):
    """Threshold calibrated on legitimate scores only. Events tied with the
    threshold fire fractionally, so the expected number of alarms on legitimate
    traffic equals the budget exactly (a no-signal detector reads sens = fpr)."""
    neg = np.sort(np.asarray(scores_neg))[::-1]
    k = fpr * len(neg)                      # alarm budget on legitimate events
    t = neg[min(int(np.floor(k)), len(neg) - 1)]
    above = (neg > t).sum()
    tied = (neg == t).sum()
    frac = (k - above) / tied if tied else 0.0   # share of the tie block that fires
    pos = np.asarray(scores_pos)
    return float((pos > t).mean() + frac * (pos == t).mean())


def false_alarms_per_detection(r, alpha, prevalence):
    return alpha * (1 - prevalence) / (r * prevalence)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    neg = rng.normal(0, 1, 100_000)
    pos = rng.normal(1.5, 1, 1_000)
    print(f"AUC (gaussian, shift 1.5)      = {auc(pos[:300], neg[:3000]):.3f}")
    print(f"sens@1% FPR                    = {sensitivity_at_fpr(pos, neg, 0.01):.3f}")
    # a detector with no signal and a huge tie block (like 'is the sender a known contact?')
    neg_b = (rng.random(100_000) < 0.61).astype(float)
    pos_b = (rng.random(1_000) < 0.61).astype(float)
    print(f"no-signal binary detector: AUC = {auc(pos_b[:300], neg_b[:3000]):.3f}, "
          f"sens@1% = {sensitivity_at_fpr(pos_b, neg_b, 0.01):.3f}")
    for r in (0.10, 0.24):
        print(f"FP per detection (r={r}, alpha=1%, pi=1e-4) = "
              f"{false_alarms_per_detection(r, 0.01, 1e-4):.0f}")
