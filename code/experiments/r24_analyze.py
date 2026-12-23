"""R24: werdykty H24-1..H24-8 wg R24_PREREG.md. Pisany przed przebiegami.

Uzycie (z code/): .venv-r18/bin/python experiments/r24_analyze.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

RES = Path(__file__).resolve().parent.parent / "results"
PARTS = RES / "r24_parts"
DS = ["enron", "college", "eu_temporal"]
STEALTH = [(d, r) for d in DS for r in ("stealthy_det", "stealthy_emp")]
KEY = ["dataset", "rezym", "seed", "order", "variant", "split", "detector"]


def read(prefix):
    files = [f for f in sorted(PARTS.glob(f"{prefix}_*.csv")) if not f.stem.endswith("seed99")]
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True) if files else pd.DataFrame()


def boot(d, n=5000):
    d = np.asarray(d, float)
    d = d[np.isfinite(d)]
    if len(d) < 2:
        return np.nan, np.nan, np.nan, np.nan, len(d)
    m = np.random.default_rng(24).choice(d, (n, len(d))).mean(axis=1)
    p = wilcoxon(d).pvalue if np.any(d != 0) else 1.0
    return d.mean(), np.quantile(m, 0.025), np.quantile(m, 0.975), p, len(d)


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj, run = np.empty_like(p), 0.0
    for k, i in enumerate(order):
        run = max(run, (len(p) - k) * p[i])
        adj[i] = min(1.0, run)
    return adj


def pick(t, d, r, det, order="random", variant="base", split="joint"):
    q = t[(t.dataset == d) & (t.rezym == r) & (t.detector == det) & (t.order == order)
          & (t.variant == variant) & (t.split == split)]
    return q.set_index("seed").auc


def pair(a, b):
    j = pd.concat([a, b], axis=1, join="inner")
    return j.iloc[:, 0] - j.iloc[:, 1]


def main():
    tab, gnn, fus = read("tab"), read("gnn"), read("fus")
    t = pd.concat([tab, gnn], ignore_index=True)
    rows = []

    def add(h, cond, diff, rule):
        est, lo, hi, p, n = boot(diff)
        if not np.isfinite(est):
            ok = None
        elif rule == "lo>0":
            ok = lo > 0
        elif rule == "hi<0":
            ok = hi < 0
        elif rule == "within":
            ok = lo >= -0.02 and hi <= 0.02
        else:  # lo<=0 (fuzja)
            ok = lo <= 0
        rows.append(dict(hypothesis=h, condition=cond, estimate=round(est, 4), ci_lo=round(lo, 4),
                         ci_hi=round(hi, 4), p=p, n=n, rule=rule, met=ok))

    for r in ("blast_det", "stealthy_det", "stealthy_emp"):
        add("H24-1", f"enron {r}", pair(pick(t, "enron", r, "compa", split="victim"),
                                         pick(t, "enron", r, "compa", order="appended", split="victim")), "hi<0")
    for d, r in STEALTH:
        c = f"{d} {r}"
        add("H24-2", c, pair(pick(t, d, r, "gnn_temporal"), pick(t, d, r, "gnn_temporal", split="victim")), "hi<0")
        add("H24-3", c, pair(pick(t, d, r, "compa"), pick(t, d, r, "tab_ctx")), "lo>0")
        add("H24-4", c, pair(pick(t, d, r, "compa"), pick(t, d, r, "gnn_temporal")), "lo>0")
        for det in ("tab_ctx_t", "compa_w_t"):
            add("H24-5", f"{c} {det}", pair(pick(t, d, r, det), pick(t, d, r, "time_only")), "lo>0")
        for det in ("compa", "tab_ctx"):
            add("H24-6", f"{c} {det}", pair(pick(t, d, r, det, variant="strict"), pick(t, d, r, det)), "within")
        add("H24-7", c, pair(pick(t, d, r, "compa", variant="active"),
                             pick(t, d, r, "tab_ctx", variant="active")), "lo>0")
    if len(fus):
        for (d, r), g in fus.groupby(["dataset", "rezym"]):
            w = g.pivot(index="seed", columns="detector", values="auc")
            best = w[["compa", "ctx", "gnn"]].mean().idxmax()
            add("H24-8", f"{d} {r} (najlepszy: {best})", w[best] - w["fusion_oof"], "lo<=0")

    v = pd.DataFrame(rows)
    v["p_holm"] = np.nan
    for h, g in v.groupby("hypothesis"):
        m = g.p.notna()
        v.loc[g.index[m], "p_holm"] = holm(g.p[m])
    v.to_csv(RES / "r24_verdicts.csv", index=False)

    cols = ["dataset", "rezym", "order", "variant", "split", "detector"]
    agg = dict(auc=("auc", "mean"), sd=("auc", "std"), sens=("sens", "mean"), sens_exp=("sens_exp", "mean"),
               n=("auc", "count"), att_test=("att_test", "mean"))
    t.groupby(cols, dropna=False).agg(**agg).round(4).to_csv(RES / "r24_summary.csv")
    tab.groupby(cols[:4]).agg(probe=("probe", "mean"), inactive_share=("inactive_share", "mean"),
                              followed=("attack_followed_share", "mean"), n_att=("n_att", "mean")
                              ).round(4).to_csv(RES / "r24_diag.csv")
    if len(fus):
        fus.groupby(["dataset", "rezym", "detector"]).agg(**{k: agg[k] for k in agg}).round(4).to_csv(
            RES / "r24_fusion_summary.csv")
        fus.to_csv(RES / "r24_fusion_perseed.csv", index=False)
    t.to_csv(RES / "r24_perseed.csv", index=False)
    for h, g in v.groupby("hypothesis"):
        print(f"{h}: {int(g.met.fillna(False).sum())}/{len(g)} spelnione")


if __name__ == "__main__":
    main()
