# -*- coding: utf-8 -*-
"""BJ2: kontrolne warianty ORACLE (rytm z generatora) do suplementu:
1) per-threat (tylko_czas / full, oba zadania);
2) forward-step-1 + full + LOO-TEMPORAL (selekcja warstw).
Te same zdarzenia i split co wersje estymowane, tylko bit tc = is_consistent."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

from exp_extended import REAL_OSINT, _prepare, _self_rows  # noqa: E402
from exp_tc_ablation import _score  # noqa: E402
from graph.build_temporal_overlay import is_consistent  # noqa: E402
from graph.build_layers import build_layers  # noqa: E402

SEEDS = list(range(20))


def oracle_rhythm(rows, seed):
    return [1.0 if is_consistent(r[0], r[4], seed) else 0.0 for r in rows]


def by_threat():
    out = []
    for seed in SEEDS:
        base = build_layers()
        layers = {"contact": base["contact"], **{L: base[L] for L in REAL_OSINT}}
        adj = {L: {} for L in layers}
        for L, edges in layers.items():
            for a, b in edges:
                adj[L].setdefault(a, set()).add(b)
                adj[L].setdefault(b, set()).add(a)
        cn = adj["contact"]
        ou = {}
        for L in list(layers)[1:]:
            for t, nb in adj[L].items():
                ou.setdefault(t, set()).update(nb)
        twins = sorted(set(cn) | set(ou) | {r["twin_id"] for r in _self_rows()})
        import exp_layer_by_threat as T

        for task in ("A", "B"):
            rows = T._events(task, seed, twins, cn, ou)
            orc = [1.0 if is_consistent(r[0], r[3], seed) else 0.0 for r in rows]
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

            def auc_of(X):
                clf = LGBMClassifier(
                    n_jobs=1, random_state=42, n_estimators=150, verbose=-1
                ).fit(X[tr], y[tr])
                return roc_auc_score(y[te], clf.predict_proba(X[te])[:, 1])

            X_time = np.array([[o] for o in orc], np.float32)
            X_full = np.array(
                [
                    [
                        1.0 if s in adj[L].get(v, set()) else 0.0
                        for L in ["contact"] + REAL_OSINT
                    ]
                    + [
                        sum(
                            [
                                1.0 if s in adj[L].get(v, set()) else 0.0
                                for L in REAL_OSINT
                            ]
                        ),
                        o,
                    ]
                    for (s, v, _l, b, _ab), o in zip(rows, orc)
                ],
                np.float32,
            )
            tag = "nowi_nadawcy" if task == "A" else "przejecia"
            out.append([tag, "tylko_czas_oracle", seed, round(auc_of(X_time), 4)])
            out.append([tag, "full_oracle", seed, round(auc_of(X_full), 4)])
        print(f"  by-threat oracle seed {seed}", flush=True)
    return out


def selection_oracle():
    out = []
    for seed in SEEDS:
        adj, names, rows, twins = _prepare(seed, 0.5, 0.0, real=True)
        orc = [1.0 if is_consistent(r[0], r[4], seed) else 0.0 for r in rows]
        ls = ["contact"] + REAL_OSINT

        def auc_of(subset, temporal):
            X = []
            for (s, v, _l, _t, b, _f, _ab), o in zip(rows, orc):
                per = [1.0 if s in adj[L].get(v, set()) else 0.0 for L in subset]
                f = per + [sum(per)]
                if temporal:
                    f = f + [o]
                X.append(f)
            X = np.array(X, np.float32)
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
            clf = LGBMClassifier(
                n_jobs=1, random_state=42, n_estimators=200, verbose=-1
            ).fit(X[~te], y[~te])
            return roc_auc_score(y[te], clf.predict_proba(X[te])[:, 1])

        out.append(["temporal_alone", seed, round(auc_of([], True), 4)])
        full = auc_of(ls, True)
        out.append(["full", seed, round(full, 4)])
        # LOO temporal
        no_t = auc_of(ls, False)
        out.append(["full_minus_temporal", seed, round(no_t, 4)])
        print(f"  selection oracle seed {seed}", flush=True)
    return out


def main():
    bt = by_threat()
    with (RESULTS / "exp_oracle_by_threat.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f)
        w.writerow(["task", "config", "seed", "auc"])
        w.writerows(bt)
    sel = selection_oracle()
    with (RESULTS / "exp_oracle_selection.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f)
        w.writerow(["config", "seed", "auc"])
        w.writerows(sel)
    import collections

    agg = collections.defaultdict(list)
    for r in bt:
        agg[(r[0], r[1])].append(r[3])
    for k in sorted(agg):
        print(f"  by-threat oracle {k}: {np.mean(agg[k]):.3f}")
    agg2 = collections.defaultdict(list)
    for r in sel:
        agg2[r[0]].append(r[2])
    for k in sorted(agg2):
        print(f"  selection oracle {k}: {np.mean(agg2[k]):.3f}")


if __name__ == "__main__":
    main()
