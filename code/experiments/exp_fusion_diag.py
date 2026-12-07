# -*- coding: utf-8 -*-
"""BJ3/M6: diagnoza 'multipleks w fuzji vs ablacja' — konfiguracje ablacyjne
na ZDARZENIACH z eksperymentu fuzji (exp_content_fusion).

Pytanie (M6): dlaczego multipleks w fuzji czytal 0.645, kiedy ta sama
konfiguracja w ablacji (Tab. 3) czyta 0.74-0.79? Przyczyna okazala sie
błędem estymatora rytmu (week_axis ignorowal sender_idx — rytm liczony
po POLU TEKSTU zamiast po nadawcy => cecha rytmu w fuzji byla w 100% NaN),
naprawionym w week_axis.week_rhythm. Ten skrypt licz na zdarzeniach fuzji
te same konfiguracje co ablacja (kontakty+rytm; pelny multipleks+rytm,
z cecha pokrycia sum), zeby pokazac, ze po naprawie roznica znika, a
reszta rozjazdu to liczba zdarzen na ofiare (16 vs 24), brak hierarchii/
domeny/wspolaktywnosci i brak cechy pokrycia.

Wyjscie: results/exp_fusion_diag.csv (+ statystyki zdarzen na wydruk).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
RESULTS = CODE / "results"

from graph.build_layers import build_layers  # noqa: E402
from graph.build_temporal_overlay import in_bucket, off_bucket  # noqa: E402
from experiments.week_axis import eval_abs_bucket, hist_rows, week_rhythm  # noqa: E402
from experiments.exp_content_fusion import OSINT, _adj, _h, _load_corpus  # noqa: E402

SEEDS = list(range(20))
N_BOOT = 5000


def _boot_ci(vals, seed=0):
    rng = np.random.default_rng(seed)
    v = np.asarray(vals, float)
    bs = v[rng.integers(0, len(v), size=(N_BOOT, len(v)))].mean(axis=1)
    return float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))


def events(seed):
    """Zdarzenia fuzji bez tresci: (sender, victim, label, bucket, abs_bucket)."""
    base = build_layers()
    layers = {"contact": base["contact"], **{L: base[L] for L in OSINT}}
    adj = _adj(layers)
    contact_nbr = adj["contact"]
    osint_union = {}
    for L in OSINT:
        for t, nb in adj[L].items():
            osint_union.setdefault(t, set()).update(nb)
    bt, _at, _allben = _load_corpus()
    twins = sorted(set(contact_nbr) & set(bt))
    rows = []
    for v in twins:
        c = sorted(contact_nbr.get(v, set()))
        o_only = sorted(osint_union.get(v, set()) - contact_nbr.get(v, set()) - {v})
        off = [
            t
            for t in twins
            if t != v
            and t not in contact_nbr.get(v, set())
            and t not in osint_union.get(v, set())
        ]
        if not c or not off or v not in bt:
            continue
        for k in range(16):
            h = _h(str(seed), v, str(k))
            salt = f"{v}:{k}"
            if h % 2 == 0:
                r = (h // 3) % 100
                if r < 40:
                    s = c[h % len(c)]
                elif r < 70 and o_only:
                    s = o_only[h % len(o_only)]
                else:
                    s = off[h % len(off)]
                b = (
                    off_bucket(s, salt, seed)
                    if (h // 7) % 100 < 15
                    else in_bucket(s, salt, seed)
                )
                rows.append((s, v, 0, b, eval_abs_bucket(b)))
            else:
                mimic = (h // 5) % 100 < 25
                s = off[h % len(off)] if (h // 11) % 2 == 0 else c[h % len(c)]
                b = in_bucket(s, salt, seed) if mimic else off_bucket(s, salt, seed)
                rows.append((s, v, 1, b, eval_abs_bucket(b)))
    return adj, list(layers), twins, rows


def score(adj, names, twins, rows, seed, layer_subset, rhythm, with_cov=True):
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
    X = []
    for i, (s, v, _l, _b, _ab) in enumerate(rows):
        per = [1.0 if s in adj[L].get(v, set()) else 0.0 for L in layer_subset]
        f = per + ([sum(per)] if with_cov else []) + [float(rhythm[i])]
        X.append(f)
    X = np.array(X, np.float32)
    clf = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        X[tr], y[tr]
    )
    return roc_auc_score(y[te], clf.predict_proba(X[te])[:, 1])


def main():
    configs = ["contacts+rhythm", "multiplex+rhythm (full, +cov)"]
    acc = {k: [] for k in configs}
    perseed = []
    n_vic = n_evt = 0
    for seed in SEEDS:
        adj, names, twins, rows = events(seed)
        rhythm = week_rhythm(hist_rows(twins, seed), rows, bucket_idx=4, sender_idx=0)
        n_vic = len(set(r[1] for r in rows))
        n_evt = len(rows)
        acc["contacts+rhythm"].append(
            score(adj, names, twins, rows, seed, ["contact"], rhythm, with_cov=False)
        )
        acc["multiplex+rhythm (full, +cov)"].append(
            score(adj, names, twins, rows, seed, names, rhythm, with_cov=True)
        )
        for k in configs:
            perseed.append([k, seed, round(acc[k][-1], 4)])
        print(
            f"  seed {seed}: " + " | ".join(f"{k}={acc[k][-1]:.3f}" for k in configs),
            flush=True,
        )
    print(
        f"[fusion-diag] victims={n_vic}, events/victim={n_evt / max(1, n_vic):.1f}, events={n_evt}"
    )
    out = RESULTS / "exp_fusion_diag.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "config",
                "auc",
                "ci_lo",
                "ci_hi",
                "n_seeds",
                "n_victims",
                "events_per_victim",
            ]
        )
        for k in configs:
            lo, hi = _boot_ci(acc[k], seed=1)
            w.writerow(
                [
                    k,
                    round(float(np.mean(acc[k])), 4),
                    round(lo, 4),
                    round(hi, 4),
                    len(SEEDS),
                    n_vic,
                    round(n_evt / max(1, n_vic), 1),
                ]
            )
    out_ps = RESULTS / "exp_fusion_diag_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["config", "seed", "auc"])
        w.writerows(perseed)
    for k in configs:
        print(f"  {k:34s} auc={np.mean(acc[k]):.4f}")
    print(f"[fusion-diag] -> {out}")


if __name__ == "__main__":
    main()
