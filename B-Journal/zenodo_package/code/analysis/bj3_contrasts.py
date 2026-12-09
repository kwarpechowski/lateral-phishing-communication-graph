# -*- coding: utf-8 -*-
"""BJ3/M5+M6: sparowane roznice AUC z CI (regula CI z Zasad: 95% CI,
sparowany bootstrap po seedach, 10 000 losawan; roznica jest twierdzeniem
tylko gdy CI nie obejmuje 0).

Kontrasty:
  * exp_osint_shuffle: full - osint_shuf, full - no_osint  (M5, Sec. 5.2.2)
  * exp_content_fusion: fusion - mux per rezim             (M6, Tab. 8)

Wyjscie: results/ci/bj3_contrasts.csv
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).resolve().parent.parent / "results"
OUT = RESULTS / "ci"
N_BOOT = 10_000


def _paired_diff(pa: dict, pb: dict, seed=0):
    common = sorted(set(pa) & set(pb))
    d = np.array([pa[s] - pb[s] for s in common], dtype=float)
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), size=(N_BOOT, len(d)))].mean(axis=1)
    return (
        float(d.mean()),
        float(np.quantile(bs, 0.025)),
        float(np.quantile(bs, 0.975)),
        len(common),
    )


def _auc_by_seed(path, keycol, valcol="auc"):
    out = {}
    with open(RESULTS / path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r[keycol], {})[int(r["seed"])] = float(r[valcol])
    return out


def main():
    rows = []

    osint = _auc_by_seed("exp_osint_shuffle_perseed.csv", "config")
    for a, b, tag in (
        ("full", "osint_shuf", "full_minus_osint_shuf"),
        ("full", "no_osint", "full_minus_no_osint"),
    ):
        m, lo, hi, n = _paired_diff(osint[a], osint[b])
        rows.append(["osint_shuffle", tag, round(m, 4), round(lo, 4), round(hi, 4), n])

    fus = {}
    with open(RESULTS / "exp_content_fusion_perseed.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fus.setdefault(r["regime"], {})[int(r["seed"])] = (
                float(r["fusion_auc"]),
                float(r["mux_auc"]),
            )
    for regime in sorted(fus):
        pa = {s: v[0] for s, v in fus[regime].items()}
        pb = {s: v[1] for s, v in fus[regime].items()}
        m, lo, hi, n = _paired_diff(pa, pb)
        rows.append(
            [
                "content_fusion",
                f"fusion_minus_mux_{regime}",
                round(m, 4),
                round(lo, 4),
                round(hi, 4),
                n,
            ]
        )

    # BJ3/M6: fuzja vs tresc (czy fuzja dorownuje tresci w rezimie tell?)
    fusc = {}
    with open(RESULTS / "exp_content_fusion_perseed.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fusc.setdefault(r["regime"], {})[int(r["seed"])] = (
                float(r["fusion_auc"]),
                float(r["content_auc"]),
            )
    for regime in sorted(fusc):
        pa = {s: v[0] for s, v in fusc[regime].items()}
        pb = {s: v[1] for s, v in fusc[regime].items()}
        m, lo, hi, n = _paired_diff(pa, pb)
        rows.append(
            [
                "content_fusion",
                f"fusion_minus_content_{regime}",
                round(m, 4),
                round(lo, 4),
                round(hi, 4),
                n,
            ]
        )

    OUT.mkdir(exist_ok=True)
    with (OUT / "bj3_contrasts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["experiment", "contrast", "diff_mean", "ci_lo", "ci_hi", "n_seeds"])
        w.writerows(rows)
    for r in rows:
        claim = "TWIERDZENIE" if (r[3] > 0 or r[4] < 0) else "no detectable difference"
        print(f"{r[0]:16} {r[1]:26} {r[2]:+.4f} [{r[3]:+.4f}, {r[4]:+.4f}]  {claim}")
    print(f"[bj3-contrasts] -> {OUT / 'bj3_contrasts.csv'}")


if __name__ == "__main__":
    main()
