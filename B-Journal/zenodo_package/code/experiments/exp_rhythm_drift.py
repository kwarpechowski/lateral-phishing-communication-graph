# -*- coding: utf-8 -*-
"""BJ2/M7: dryf rytmu (ograniczenie stacjonarnosci).

W tygodniu 3 (eval) kazdy nadawca z prawdopodobienstwem p przesuwa swoje
aktywne kubelki o d kubelkow (mod 20). Zdarzenia eval generuja sie wg
PRZESUNIETEGO rytmu (benign 85% w przesunietych kubelkach; atak 25%
mimikry w przesunietych, 75% poza), a estymator zna tylko tygodnie 0-1
(przed dryfem) — tak jak wdrozenie, ktore uczylo sie rytmu wczesniej.

Przeliczane wiersze Tab. 3: "In rhythm (tc)" i "Multiplex + rhythm (full)",
p in {0, 0.25, 0.5}, d in {1, 2}, 20 seedow, bootstrap CI.
Wyjscie: results/exp_rhythm_drift.csv (+ perseed).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, roc_curve

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

from exp_extended import REAL_OSINT, _prepare, _self_rows  # noqa: E402
from exp_tc_ablation import _in_rhythm_stream  # noqa: E402
from experiments.week_axis import hist_rows, eval_abs_bucket  # noqa: E402
from graph.build_temporal_overlay import active_buckets, N_BUCKETS  # noqa: E402

SEEDS = list(range(20))
FPR = 0.01
P_GRID = (0.0, 0.25, 0.5)
D_GRID = (1, 2)


def _h(*p):
    import hashlib

    return int(hashlib.sha256("::".join(p).encode()).hexdigest(), 16)


def _drifted_active(twin, seed, d):
    return {(b + d) % N_BUCKETS for b in active_buckets(twin, seed)}


def _is_drifter(twin, seed, p):
    return _h("drift", str(seed), twin) % 100 < int(p * 100)


def _pick(slots, salt, seed):
    ls = sorted(slots)
    return ls[_h("pick", str(seed), salt) % len(ls)]


def _pick_off(active, salt, seed):
    for i in range(N_BUCKETS * 3):
        b = _h("offd", str(seed), salt, str(i)) % N_BUCKETS
        if b not in active:
            return b
    return (max(active) + 1) % N_BUCKETS


def drifted_rows(rows, seed, p, d):
    """Przemapuj sloty zdarzen eval wg przesunietego rytmu drifterow."""
    out = []
    for s, v, lab, typ, b, fab, _ab in rows:
        if _is_drifter(s, seed, p):
            act = _drifted_active(s, seed, d)
            in_new = b in active_buckets(s, seed)  # czy bylo "w rytmie" oracle
            salt = f"{s}:{v}:{b}"
            if in_new:
                b2 = _pick(act, salt, seed)
            else:
                b2 = _pick_off(act, salt, seed)
            out.append((s, v, lab, typ, b2, fab, eval_abs_bucket(b2)))
        else:
            out.append((s, v, lab, typ, b, fab, eval_abs_bucket(b)))
    return out


def _recall_at_fpr(y, s, t=FPR):
    if y.sum() == 0 or (y == 0).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    m = fpr <= t
    return float(tpr[m].max()) if m.any() else 0.0


def run_condition(p, d, seed):
    adj, names, rows, twins = _prepare(seed, 0.5, 0.0, real=True)
    rows = drifted_rows(rows, seed, p, d)
    rhythm = _in_rhythm_stream(rows, hist_rows(twins, seed))

    y = np.array([r[2] for r in rows])
    vic = [r[1] for r in rows]
    order = sorted(set(vic))
    te_v = set(
        np.array(order)[
            np.random.default_rng(seed).permutation(len(order))[
                : max(1, len(order) // 3)
            ]
        ]
    )
    te = np.array([x in te_v for x in vic])
    tr = ~te

    def fit_score(X):
        clf = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=200, verbose=-1
        ).fit(X[tr], y[tr])
        return clf.predict_proba(X[te])[:, 1]

    # in_rhythm alone
    Xr = np.array([[float(rhythm[i])] for i in range(len(rows))], np.float32)
    # multiplex + rhythm (full)
    Xm = []
    for i, (s, v, _l, _t, b, _f, _ab) in enumerate(rows):
        per = [
            1.0 if s in adj[L].get(v, set()) else 0.0 for L in ["contact"] + REAL_OSINT
        ]
        Xm.append(per + [sum(per), float(rhythm[i])])
    Xm = np.array(Xm, np.float32)

    sr = fit_score(Xr)
    sm = fit_score(Xm)
    return (
        roc_auc_score(y[te], sr),
        roc_auc_score(y[te], sm),
        _recall_at_fpr(y[te], sr),
        _recall_at_fpr(y[te], sm),
    )


def main():
    perseed = []
    for p in P_GRID:
        for d in D_GRID:
            for seed in SEEDS:
                ar, am, rr, rm = run_condition(p, d, seed)
                perseed.append(
                    [p, d, seed, round(ar, 4), round(am, 4), round(rr, 4), round(rm, 6)]
                )
            print(f"  p={p} d={d} done", flush=True)

    out = RESULTS / "exp_rhythm_drift.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["p", "d", "seed", "in_rhythm_auc", "full_auc", "in_rhythm_r1", "full_r1"]
        )
        w.writerows(perseed)
    print(f"[drift] -> {out}")

    # agregat z CI
    agg = []
    import collections

    by = collections.defaultdict(list)
    for r in perseed:
        by[(r[0], r[1])].append(r)
    with (RESULTS / "exp_rhythm_drift_agg.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f)
        w.writerow(
            [
                "p",
                "d",
                "in_rhythm_auc",
                "ir_ci_lo",
                "ir_ci_hi",
                "full_auc",
                "full_ci_lo",
                "full_ci_hi",
                "n_seeds",
            ]
        )
        for (p, d), rs in sorted(by.items()):
            ir = [r[3] for r in rs]
            fu = [r[4] for r in rs]

            def ci(v):
                rng = np.random.default_rng(0)
                v = np.asarray(v)
                b = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(5000)]
                return (
                    float(np.mean(v)),
                    float(np.percentile(b, 2.5)),
                    float(np.percentile(b, 97.5)),
                )

            m1, l1, h1 = ci(ir)
            m2, l2, h2 = ci(fu)
            w.writerow(
                [
                    p,
                    d,
                    round(m1, 4),
                    round(l1, 4),
                    round(h1, 4),
                    round(m2, 4),
                    round(l2, 4),
                    round(h2, 4),
                    len(rs),
                ]
            )
            agg.append((p, d, m1, m2))
            print(
                f"  p={p} d={d}: in_rhythm={m1:.3f} [{l1:.3f},{h1:.3f}]  full={m2:.3f} [{l2:.3f},{h2:.3f}]"
            )


if __name__ == "__main__":
    main()
