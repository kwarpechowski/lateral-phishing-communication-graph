"""R20: werdykty hipotez H20-1..H20-5 z R20_PREREG.md.

Uruchom z katalogu code/: python experiments/r20_analyze.py -> results/r20_verdicts.csv
(+ r20_auc_summary.csv, r20_hier_summary.csv, r20_split_summary.csv)
"""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

import r18_analyze as R18

RES = Path(__file__).resolve().parent.parent / "results"
ROWS = []


def add(hyp, cond, est, lo, hi, p, rule, verdict):
    ROWS.append(dict(block="R20", hypothesis=hyp, condition=cond, estimate=round(est, 4), ci_lo=round(lo, 4),
                     ci_hi=round(hi, 4), p=p, rule=rule, verdict=verdict))


def pv(p, t, K):
    d = p[(p.timing == t) & (p.K == K) & ~p.model.str.contains("@")]
    return d.pivot_table(index="seed", columns="model", values="auc")


def family(p, hyp, specs, a, b):
    tmp, ps = [], []
    for t, K in specs:
        d = pv(p, t, K)
        diff = d[a] - d[b]
        m, lo, hi = R18.boot_paired(diff)
        tmp.append((f"{t} K={K} {a}-{b}", m, lo, hi))
        ps.append(R18.wil(diff))
    for (c, m, lo, hi), pp in zip(tmp, R18.holm(ps)):
        add(hyp, c, m, lo, hi, round(pp, 4), "dolna granica CI > 0", "spelniona" if lo > 0 else "niespelniona")


def main():
    p = pd.read_csv(RES / "r20_stealth_perseed.csv")
    h = pd.read_csv(RES / "exp_cascade_r20joint_weeks3_perseed.csv")
    # H20-1: kontrola numeru kubelka <= 0,55 (srednia)
    m, lo, hi = R18.boot_paired(h[h.model == "time_only"].auc)
    add("H20-1", "hierarchia time_only", m, lo, hi, "", "srednia <= 0,55", "spelniona" if m <= 0.55 else "niespelniona")
    for t in ("det", "emp"):
        for K in (1, 2, 3):
            m, lo, hi = R18.boot_paired(pv(p, t, K)["time_only"])
            add("H20-1", f"{t} K={K} time_only", m, lo, hi, "", "srednia <= 0,55", "spelniona" if m <= 0.55 else "niespelniona")
    family(p, "H20-2", [("det", 1), ("det", 2), ("emp", 1), ("emp", 2)], "tab_ctx", "time_only")
    family(p, "H20-3", [("det", 2), ("det", 3), ("emp", 2)], "tab_ctx", "compa")
    family(p, "H20-4", [("det", 2), ("emp", 2)], "gnn_temporal", "compa")
    family(p, "H20-5", [("det", 2), ("det", 3)], "tab_ctx", "compa_w")
    out = RES / "r20_verdicts.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0]))
        w.writeheader()
        w.writerows(ROWS)
    q = p[~p.model.str.contains("@")]
    q.groupby(["timing", "K", "model"]).auc.mean().unstack("model").round(3).to_csv(RES / "r20_auc_summary.csv")
    e = p[p.model.str.endswith("@exp")]
    e.groupby(["timing", "K", "model"]).recall_fpr1.mean().unstack("model").round(3).to_csv(RES / "r20_sens_exp_summary.csv")
    h[~h.model.str.contains("shuf|oracle|norhythm|1hop|static")].groupby("model")[["auc", "recall_fpr1"]].mean().round(3).to_csv(RES / "r20_hier_summary.csv")
    d = pd.read_csv(RES / "r20_split_diag.csv")
    d.groupby(["timing", "K"])[["att_train", "att_test", "att_excluded", "prevalence_test"]].mean().round(3).to_csv(RES / "r20_split_summary.csv")
    print(pd.DataFrame(ROWS).to_string(index=False))
    print(f"[r20] -> {out}")


if __name__ == "__main__":
    main()
