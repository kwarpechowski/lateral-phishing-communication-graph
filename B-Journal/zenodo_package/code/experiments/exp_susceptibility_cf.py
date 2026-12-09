# -*- coding: utf-8 -*-
"""BJ2/M1: podatnosc detektora multiplex+rhythm z CROSS-FITTINGIEM.

Zamiast pojedynczego splitu 2/1 (test ~1/3 ofiar): w kazdym seedzie
GroupKFold(3) po ofiarach — kazda ofiara dokladnie raz w testowym foldzie.
Wyniki out-of-fold (OOF) dla wszystkich zdarzen; progi liczone na OOF.

Remisy w wartosci oczekiwanej (funkcja jak analysis/a_incident.calibrate):
budzet FP = 0.01 x liczba legalnych; wartosc v odpala w całości dopoki
miesci sie w budzecie, pierwsza nie mieszczaca — z prawdopodobienstwem
p = (k - juz rozdysponowane)/n_v. E[FPR] = 1.000% dokladnie, globalnie
i w kazdej grupie.

Regula (ustalona przed uruchomieniem): grupa z < 100 legalnych zdarzen
w seedzie dostaje w tabeli "n/a (too few benign events)", nie liczbe.

Wyjscia:
  results/exp_susceptibility_cf.csv         (per seed x grupa)
  results/exp_susceptibility_cf_perseed.csv (dlugie: grupa, seed, metryki)
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.model_selection import GroupKFold

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

from exp_susceptibility import (  # noqa: E402
    REAL_OSINT,
    _adj,
    _seniority_map,
    build_rows,
)
from experiments.week_axis import hist_rows  # noqa: E402
from exp_tc_ablation import _in_rhythm_stream  # noqa: E402

SEEDS = list(range(20))
BUDGET_PER1000 = 10.0  # FPR 1% = 10/1000
MIN_BENIGN = 100  # regula n/a (przed uruchomieniem)
SENIORITIES = ("executive", "senior", "mid", "junior")
CHANNELS = ("bec_off", "compromised")


def calibrate(scores, budget_per1000):
    """Prog o ulamkowym budzecie, wariant oczekiwany (jak analysis/a_incident).
    Zwraca (v, p): score > v odpala pewnie, score == v z prawd. p.
    E[#alarmow] = budget_per1000/1000 * N dokladnie."""
    s = np.sort(np.asarray(scores, dtype=float))[::-1]
    k = budget_per1000 / 1000.0 * len(s)
    expected = 0.0
    for v in np.unique(s)[::-1]:
        n_v = int((s == v).sum())
        if expected + n_v <= k + 1e-12:
            expected += n_v
            continue
        p = (k - expected) / n_v
        return float(v), min(1.0, max(0.0, p))
    return float(s[-1]), 1.0


def expected_recall(scores, thr, p):
    s = np.asarray(scores, dtype=float)
    return float(((s > thr) + p * (s == thr)).mean())


def run_seed(seed, sen_map):
    adj, names, rows, twins = build_rows(seed)
    rhythm = _in_rhythm_stream(rows, hist_rows(twins, seed), abs_idx=5)

    y = np.array([r[2] for r in rows])
    atk = np.array([r[3] for r in rows])
    vic = np.array([r[1] for r in rows])
    sen = np.array([sen_map.get(v, "mid") for v in vic])

    X = []
    for i, (s, v, _l, _a, b, _ab) in enumerate(rows):
        per = [1.0 if s in adj[L].get(v, set()) else 0.0 for L in names]
        cov = sum(per[1:])
        X.append(per + [cov, float(rhythm[i])])
    X = np.array(X, np.float32)

    # cross-fitting: GroupKFold(3) po ofiarach — OOF score dla kazdego zdarzenia
    oof = np.zeros(len(rows), dtype=float)
    gkf = GroupKFold(n_splits=3)
    for tr_idx, te_idx in gkf.split(X, y, groups=vic):
        clf = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=250, verbose=-1
        ).fit(X[tr_idx], y[tr_idx])
        oof[te_idx] = clf.predict_proba(X[te_idx])[:, 1]

    benign = y == 0
    # prog globalny na OOF benign
    thr_g, p_g = calibrate(oof[benign], BUDGET_PER1000)
    # prog per grupa seniority (kalibracja na benign danej grupy)
    thr_pg, p_pg = {}, {}
    for sv in SENIORITIES:
        m = benign & (sen == sv)
        if (
            m.sum() >= 10
        ):  # kalibracja moze byc na malym zbiorze; n/a decyduje MIN_BENIGN
            thr_pg[sv], p_pg[sv] = calibrate(oof[m], BUDGET_PER1000)

    out = []

    def record(group, channel, mask_attacks, thr, p, benign_mask):
        n_ben = int(benign_mask.sum())
        m = mask_attacks
        n_atk = int(m.sum())
        rec = expected_recall(oof[m], thr, p) if n_atk else float("nan")
        # zrealizowany (oczekiwany) FPR kalibracji:
        fpr = ((oof[benign_mask] > thr) + p * (oof[benign_mask] == thr)).mean()
        out.append(
            {
                "group": group,
                "channel": channel,
                "n_benign": n_ben,
                "n_attacks": n_atk,
                "fpr": round(float(fpr), 6),
                "recall": round(rec, 6),
                "ok": n_ben >= MIN_BENIGN,
            }
        )

    # blok 1: prog globalny — kanaly (ogolem) + both
    record("overall", "bec_off", ~benign & (atk == "bec_off"), thr_g, p_g, benign)
    record(
        "overall", "compromised", ~benign & (atk == "compromised"), thr_g, p_g, benign
    )
    record("overall", "both", ~benign, thr_g, p_g, benign)
    # blok 2: prog globalny wg seniority, kanal lateral
    for sv in SENIORITIES:
        g = sen == sv
        record(
            f"seniority:{sv}",
            "compromised",
            ~benign & g & (atk == "compromised"),
            thr_g,
            p_g,
            benign & g,
        )
    # blok 3: prog per grupa (kalibracja w seniority), kanal lateral
    for sv in SENIORITIES:
        g = sen == sv
        if sv in thr_pg:
            record(
                f"seniority:{sv}|per_group_thr",
                "compromised",
                ~benign & g & (atk == "compromised"),
                thr_pg[sv],
                p_pg[sv],
                benign & g,
            )
        else:
            out.append(
                {
                    "group": f"seniority:{sv}|per_group_thr",
                    "channel": "compromised",
                    "n_benign": int((benign & g).sum()),
                    "n_attacks": int((~benign & g & (atk == "compromised")).sum()),
                    "fpr": float("nan"),
                    "recall": float("nan"),
                    "ok": False,
                }
            )
    # both channels pod progiem per grupa (odniesienie 0.03->0.21 z BJ1)
    for sv in SENIORITIES:
        g = sen == sv
        if sv in thr_pg:
            record(
                f"seniority:{sv}|per_group_thr",
                "both",
                ~benign & g,
                thr_pg[sv],
                p_pg[sv],
                benign & g,
            )
    return out


def main():
    sen_map = _seniority_map()
    perseed_rows = []
    for seed in SEEDS:
        for r in run_seed(seed, sen_map):
            r["seed"] = seed
            perseed_rows.append(r)
        print(f"  seed {seed} done", flush=True)

    out = RESULTS / "exp_susceptibility_cf.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(perseed_rows[0].keys()))
        w.writeheader()
        w.writerows(perseed_rows)
    print(f"[susc-cf] per-seed -> {out}")
    print(f"[susc-cf] grupa <{MIN_BENIGN} benign w seedzie -> ok=False (n/a w tabeli)")


if __name__ == "__main__":
    main()
