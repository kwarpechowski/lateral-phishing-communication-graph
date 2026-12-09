# -*- coding: utf-8 -*-
"""Unit test for the R9-2.1 detection-threshold fix.

Old (buggy) code: thr = sort(neg)[-ceil(0.99*n0)] -> operating point at ~99%
FPR, so sens@1% was ~= 1.0 by construction whenever AUC > 0.5.
New code: thr = quantile(neg, 0.99); sens = mean(pos > thr).

Acceptance (pre-registered in R9_CHANGES.md 2.1): for two samples drawn from
the SAME distribution, realized FPR must be <= 0.01 + slack and sens ~ 0.01;
for a clearly separated positive sample sens must be high while realized FPR
stays <= 0.01.
"""

import numpy as np

from exp_gate_r8 import detection_metrics


def test_same_distribution():
    rng = np.random.default_rng(0)
    neg = rng.normal(size=20000)
    pos = rng.normal(size=20000)
    m = detection_metrics(list(pos), list(neg))
    assert abs(m["auc"] - 0.5) < 0.02, f"AUC should be ~0.5, got {m['auc']}"
    assert m["fpr_realized"] <= 0.011, f"realized FPR too high: {m['fpr_realized']}"
    assert m["sens_fpr1"] <= 0.015, (
        f"sens@1%FPR for same-distribution samples should be ~0.01, got {m['sens_fpr1']}"
    )


def test_separated_samples():
    rng = np.random.default_rng(1)
    neg = rng.normal(size=20000)
    pos = rng.normal(size=20000) + 6.0
    m = detection_metrics(list(pos), list(neg))
    assert m["auc"] > 0.99, f"AUC should be ~1, got {m['auc']}"
    assert m["fpr_realized"] <= 0.011, f"realized FPR too high: {m['fpr_realized']}"
    assert m["sens_fpr1"] > 0.99, f"sens@1%FPR should be ~1, got {m['sens_fpr1']}"


if __name__ == "__main__":
    test_same_distribution()
    test_separated_samples()
    print("OK: detection threshold tests pass")
