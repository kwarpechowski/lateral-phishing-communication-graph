# -*- coding: utf-8 -*-
"""B2 (recenzja wewnetrzna r2): rozdzielenie bitu tc na DWIE cechy i ablacja.

Dotychczasowa pojedyncza cecha czasowa tc ('nadawca w swoim rytmie') bywa mylona z
'sender known' (nadawca jest kontaktem ofiary). Rozdzielamy jawnie:
  * known_sender — nadawca jest w warstwie kontaktow ofiary (feature warstwy contact),
  * in_rhythm    — nadawce pisze w swoich typowych godzinach (bit tc),
i liczymy ablacje: kazda osobno, obie razem, oraz punkty odniesienia (pelny multipleks
bez tc / pelny z tc). 20 ziaren, realne warstwy OSINT, bootstrap-CI, per-seed dump.

Wyjscie: results/exp_tc_ablation.csv + _perseed.csv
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

sys.argv = [sys.argv[0]]

from exp_extended import REAL_OSINT, _prepare  # noqa: E402

SEEDS = list(range(20))
N_BOOT = 5000
FPR = 0.01


def _boot_ci(vals, seed=0):
    rng = np.random.default_rng(seed)
    v = np.asarray(vals, dtype=float)
    if len(v) < 2:
        return 0.0, 0.0
    bs = v[rng.integers(0, len(v), size=(N_BOOT, len(v)))].mean(axis=1)
    return float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))


def _recall_at_fpr(y, s, t=FPR):
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0 or (1 - y).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    m = fpr <= t
    return float(tpr[m].max()) if m.any() else 0.0


def _in_rhythm_stream(rows, bucket_idx=4):
    """R8-B1: in_rhythm BEZ ETYKIET - historia nadawcy to jego wiadomosci ze
    strumienia STARCIE przed zdarzeniem (porzadek (kubelek, pozycja)), bez
    wzgleddu na etykieta. Estymator empiryczny: in_rhythm = 1.0, jesli
    zdarzenie wypada w kubelku, w ktorym nadawca juz wczesniej pisal;
    0.0, jesli ma historie, ale w tym kubelku jeszcze nie pisal;
    NaN, jesli nadawca nie ma ZADNEJ wczesniejszej wiadomosci.
    bucket_idx: pozycja kubelka w krotce (4 w _prepare, 3 w
    exp_layer_by_threat)."""
    order = sorted(range(len(rows)), key=lambda i: (rows[i][bucket_idx], i))
    seen: dict = {}
    out = [None] * len(rows)
    for i in order:
        s, b = rows[i][0], rows[i][bucket_idx]
        hist = seen.get(s)
        if hist is None:
            out[i] = float("nan")
        else:
            out[i] = 1.0 if b in hist else 0.0
        seen.setdefault(s, set()).add(b)
    return out


def _permute_labels_test(rows):
    """R8-B1 test: macierz cech identyczna po permutacji etykiet."""
    import copy as _copy

    base = _in_rhythm_stream(rows)
    idx = np.random.default_rng(7).permutation(len(rows))
    rows2 = [
        (r[0], r[1], rows[idx[k]][2], r[3], r[4], r[5]) for k, r in enumerate(rows)
    ]
    permuted = _in_rhythm_stream(rows2)
    ok = np.array_equal(
        np.array(base, dtype=np.float64),
        np.array(permuted, dtype=np.float64),
        equal_nan=True,
    )
    return ok, base


def _score(adj, rows, twins, seed, layer_subset, use_temporal, rhythm=None):
    """Jak exp_extended._eval (split po ofiarach, LGBM).

    R8-B1: in_rhythm liczone z historii nadawcy w strumieniu (etykietowo
    slepe, patrz _in_rhythm_stream) — w tym maska NaN: nadawca bez zadnej
    wczesniejszej wiadomosci, a nie 'nadawca bez zdarzen benign' (R4-B3
    uzywalo etykiet do tej maski)."""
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
    # R8-B1: etykietowo slepa historia (NaN dla nadawcow bez zadnej wczesniejszej
    # wiadomosci w strumieniu); rhythm podawane z zewnatrz, bo nie zalezy od splitu
    if use_temporal and rhythm is None:
        rhythm = _in_rhythm_stream(rows)
    X = []
    for i, (s, v, _l, _a, b, fab) in enumerate(rows):
        per = [
            1.0 if (s in adj[L].get(v, set()) or L == fab) else 0.0
            for L in layer_subset
        ]
        feat = per + [sum(per)]
        if use_temporal:
            feat.append(float(rhythm[i]))
        X.append(feat)
    X = np.array(X, np.float32)
    clf = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        X[tr], y[tr]
    )
    return clf.predict_proba(X[te])[:, 1], y[te]


def main():
    configs = [
        ("known_sender (kontakty)", ["contact"], False),
        ("in_rhythm (tc)", [], True),
        ("known_sender + in_rhythm", ["contact"], True),
        ("multiplex bez tc", ["contact"] + REAL_OSINT, False),
        ("multiplex + tc (pelny)", ["contact"] + REAL_OSINT, True),
    ]
    acc = {name: {"auc": [], "r1": []} for name, _ls, _ut in configs}
    perseed = []
    perm_ok_all = True
    for seed in SEEDS:
        adj, names, rows, twins = _prepare(seed, 0.5, 0.0, real=True)
        # R8-B1: test permutacji etykiet (macierz cech musi byc identyczna)
        ok, rhythm = _permute_labels_test(rows)
        perm_ok_all = perm_ok_all and ok
        for name, ls, ut in configs:
            s, yte = _score(adj, rows, twins, seed, ls, ut, rhythm=rhythm)
            a = roc_auc_score(yte, s)
            r = _recall_at_fpr(yte, s)
            acc[name]["auc"].append(a)
            acc[name]["r1"].append(r)
            perseed.append([name, seed, round(a, 4), round(r, 4)])
        print(f"  seed {seed} done (perm-test {'PASS' if ok else 'FAIL'})", flush=True)
    print(
        f"[tc-ablation] test permutacji etykiet: "
        f"{'PASS na wszystkich seedach' if perm_ok_all else 'FAIL'}",
        flush=True,
    )

    out = RESULTS / "exp_tc_ablation.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "config",
                "auc",
                "auc_ci_lo",
                "auc_ci_hi",
                "recall_fpr1",
                "r1_ci_lo",
                "r1_ci_hi",
                "n_seeds",
            ]
        )
        for name, _ls, _ut in configs:
            a, r = acc[name]["auc"], acc[name]["r1"]
            alo, ahi = _boot_ci(a, seed=1)
            rlo, rhi = _boot_ci(r, seed=2)
            w.writerow(
                [
                    name,
                    round(float(np.mean(a)), 4),
                    round(alo, 4),
                    round(ahi, 4),
                    round(float(np.mean(r)), 4),
                    round(rlo, 4),
                    round(rhi, 4),
                    len(a),
                ]
            )
    out_ps = RESULTS / "exp_tc_ablation_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["config", "seed", "auc", "recall_fpr1"])
        w.writerows(perseed)
    print(f"\n[tc-ablation] -> {out}")
    for name, _ls, _ut in configs:
        print(
            f"  {name:28s} auc={np.mean(acc[name]['auc']):.3f} "
            f"r1={np.mean(acc[name]['r1']):.3f}"
        )


if __name__ == "__main__":
    main()
