"""R19: werdykty hipotez z R19_PREREG.md (bloki B, C, D; E opisowo; A po przebiegach z LLM).

Uruchom z katalogu code/: python experiments/r19_analyze.py -> results/r19_verdicts.csv
Statystyka jak w R18: bootstrap po ziarnach (5000, 95% CI), sparowany przy wspolnych ziarnach;
Wilcoxon + Holm w obrebie bloku.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd

import r18_analyze as R18  # ta sama statystyka (boot_paired, boot_unpaired, wil, holm)

RES = Path(__file__).resolve().parent.parent / "results"
ROWS = []


def add(block, hyp, cond, est, lo, hi, p, rule, verdict):
    ROWS.append(dict(block=block, hypothesis=hyp, condition=cond, estimate=round(est, 4),
                     ci_lo=round(lo, 4), ci_hi=round(hi, 4), p=p, rule=rule, verdict=verdict))


def _pv(df):
    return df.pivot_table(index="seed", columns="model", values="auc")


def block_b(p):
    b = p[p.block == "B"]
    tmp, ps = [], []
    for K in (2, 3):
        d = _pv(b[(b.timing == "det") & (b.K == K)])
        for hyp, a, c in (("H19-B1", "compa_w", "compa"), ("H19-B2", "tab_ctx", "compa_w")):
            diff = d[a] - d[c]
            m, lo, hi = R18.boot_paired(diff)
            tmp.append((hyp, f"det K={K} {a}-{c}", m, lo, hi))
            ps.append(R18.wil(diff))
    for (h, c, m, lo, hi), pp in zip(tmp, R18.holm(ps)):
        add("B", h, c, m, lo, hi, round(pp, 4), "dolna granica CI > 0", "spelniona" if lo > 0 else "niespelniona")
    # opis: wszystkie harmonogramy i K
    desc = b[b.model.isin(["compa", "compa_w", "tab_ctx", "gnn_temporal", "time_only"])]
    desc.groupby(["timing", "K", "model"]).auc.mean().unstack("model").round(3).to_csv(RES / "r19_B_auc_summary.csv")


def block_c(p):
    c = p[p.block == "C"]
    # H19-C1: hierarchia detektorow, time_only cascade vs victim (niesparowany: te same ziarna,
    # ale rozne zbiory testowe -> sparowany po ziarnach)
    hv = pd.read_csv(RES / "exp_cascade_weeks3_perseed.csv")
    hc = pd.read_csv(RES / "exp_cascade_r19cascade_weeks3_perseed.csv")
    a = hc[hc.model == "time_only"].set_index("seed").auc
    v = hv[hv.model == "time_only"].set_index("seed").auc
    j = a.index.intersection(v.index)
    diff = a[j] - v[j]
    m, lo, hi = R18.boot_paired(diff)
    add("C", "H19-C1", "hierarchia time_only cascade-victim", m, lo, hi, round(R18.wil(diff), 4),
        "gorna granica CI < 0", "spelniona" if hi < 0 else "niespelniona")
    # H19-C2: uprzaz skryta, podzial cascade: tab_ctx - time_only > 0 przy K=1,2 (det i emp)
    tmp, ps = [], []
    for t in ("det", "emp"):
        for K in (1, 2):
            d = _pv(c[(c.split == "cascade") & (c.timing == t) & (c.K == K)])
            diff = d["tab_ctx"] - d["time_only"]
            m, lo, hi = R18.boot_paired(diff)
            tmp.append((f"cascade {t} K={K} tab_ctx-time_only", m, lo, hi))
            ps.append(R18.wil(diff))
    for (cnd, m, lo, hi), pp in zip(tmp, R18.holm(ps)):
        add("C", "H19-C2", cnd, m, lo, hi, round(pp, 4), "dolna granica CI > 0", "spelniona" if lo > 0 else "niespelniona")
    desc = c[c.model.isin(["compa", "tab_ctx", "gnn_temporal", "time_only"])]
    desc.groupby(["split", "timing", "K", "model"]).auc.mean().unstack("model").round(3).to_csv(RES / "r19_C_auc_summary.csv")
    hs = pd.concat([hv.assign(split="victim"), hc.assign(split="cascade")])
    hs[hs.model.isin(["time_only", "tab_ctx", "gnn_temporal", "compa"])].groupby(["split", "model"]).auc.mean().unstack("model").round(3).to_csv(RES / "r19_C_hier_summary.csv")


def block_d():
    d = pd.read_csv(RES / "r19_kg_insert.csv")
    x = d[(d.fabricator == "path_preserving") & (d.feature == "degree_sum")].auc
    m, lo, hi = R18.boot_paired(x)
    add("D", "H19-D1", "path_preserving degree_sum AUC (insert)", m, lo, hi, "", "srednia <= 0,60",
        "spelniona" if m <= 0.60 else "niespelniona")
    for fab in ("marginal", "hr_preserving", "path_preserving"):
        y = d[(d.fabricator == fab) & (d.feature == "common_neighbors")].sens_fpr1_exp
        m, lo, hi = R18.boot_paired(y)
        add("D", "H19-D2", f"{fab} CN cz.@1% (oczekiwany budzet)", m, lo, hi, "", "opisowo", "opis")
    d.groupby(["fabricator", "feature"])[["auc", "sens_fpr1", "sens_fpr1_exp"]].mean().round(3).to_csv(RES / "r19_D_summary.csv")


def main():
    p = pd.read_csv(RES / "r19_stealth_perseed.csv")
    p = p[~p.model.str.contains("@")].copy()
    block_b(p)
    block_c(p)
    block_d()
    out = RES / "r19_verdicts.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0]))
        w.writeheader()
        w.writerows(ROWS)
    print(pd.DataFrame(ROWS).to_string(index=False))
    print(f"[r19] -> {out}")


if __name__ == "__main__":
    main()
