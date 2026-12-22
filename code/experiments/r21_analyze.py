"""R21: werdykty H21-1..H21-5 (R21_PREREG.md) i podsumowania.

Wejscie: results/r21_perseed.csv, results/r21_diag.csv
Wyjscie: results/r21_verdicts.csv, results/r21_auc_summary.csv, results/r21_diag_summary.csv,
         results/r21_descriptive_contrasts.csv
Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0), 95% CI; Wilcoxon z korekta Holma w rodzinie.
"""
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import wilcoxon

R = Path(__file__).resolve().parent.parent / "results"
d = pd.read_csv(R / "r21_perseed.csv")
d = d[~d.model.str.contains("@")]
P = d.pivot_table(index=["block", "timing", "K", "split", "window", "seed"], columns="model", values="auc")
rng = np.random.default_rng(0)


def cell(block, timing, K, split, window=2):
    return P.xs((block, timing, K, split, window), level=["block", "timing", "K", "split", "window"])


def bs(x):
    x = np.asarray(x, float); m = rng.choice(x, (5000, len(x))).mean(1)
    return x.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def pw(x):
    x = np.asarray(x, float)
    return float(wilcoxon(x).pvalue) if np.any(x != 0) else 1.0


V = []
def fam(hyp, items, rule):
    out = []
    for cond, x in items:
        e, lo, hi = bs(x); out.append([hyp, cond, e, lo, hi, pw(x), rule])
    ps = [r[5] for r in out]; order = np.argsort(ps); m = len(ps); adj = [0] * m; run = 0
    for i, j in enumerate(order):
        run = max(run, min(1, (m - i) * ps[j])); adj[j] = run
    for r, a in zip(out, adj):
        hyp_, cond, e, lo, hi, p, rule = r
        ok = (hi < 0.02) if rule.startswith("gorna") else (lo > 0)
        V.append(["R21", hyp_, cond, round(e, 4), round(lo, 4), round(hi, 4), round(a, 4), rule,
                  "spelniona" if ok else "niespelniona"])


fam("H21-1", [(f"det K={K} {s} tab_ctx-ctx_nofresh", (c.tab_ctx - c.ctx_nofresh)) for s in ("victim", "joint")
              for K in (1, 2) for c in [cell("A", "det", K, s)]], "dolna granica CI > 0")
fam("H21-2", [(f"det K={K} {s} tab_ctx-ctx_nowave", (c.tab_ctx - c.ctx_nowave)) for s in ("victim", "joint")
              for K in (2, 3) for c in [cell("A", "det", K, s)]], "gorna granica CI < 0,02")
fam("H21-3", [(f"det K={K} joint ctx_nofresh-time_only", (c.ctx_nofresh - c.time_only)) for K in (2, 3)
              for c in [cell("A", "det", K, "joint")]], "dolna granica CI > 0")
fam("H21-4", [(f"det_d3 K={K} joint tab_ctx-time_only", (c.tab_ctx - c.time_only)) for K in (2, 3)
              for c in [cell("B", "det_d3", K, "joint")]], "dolna granica CI > 0")
fam("H21-5", [(f"det_d3 K={K} joint tab_ctx-compa", (c.tab_ctx - c.compa)) for K in (2, 3)
              for c in [cell("B", "det_d3", K, "joint")]], "dolna granica CI > 0")
pd.DataFrame(V, columns=["block", "hypothesis", "condition", "estimate", "ci_lo", "ci_hi", "p_holm", "rule",
                         "verdict"]).to_csv(R / "r21_verdicts.csv", index=False)

d.groupby(["block", "timing", "K", "split", "window", "model"]).agg(auc=("auc", "mean"), recall_fpr1=("recall_fpr1", "mean")) \
    .round(4).reset_index().to_csv(R / "r21_auc_summary.csv", index=False)
g = pd.read_csv(R / "r21_diag.csv")
g.groupby(["block", "timing", "K", "split", "window"])[["fresh_att", "fresh_ben", "n_attack", "n_dropped", "att_train", "att_test"]] \
    .mean().round(4).reset_index().to_csv(R / "r21_diag_summary.csv", index=False)

C = []
for key, c in P.groupby(level=["block", "timing", "K", "split", "window"]):
    for a, b in [("tab_ctx", "ctx_nofresh"), ("tab_ctx", "ctx_nowave"), ("ctx_nofresh", "time_only"),
                 ("ctx_nowave", "time_only"), ("fresh_bit", "time_only"), ("tab_ctx", "time_only"),
                 ("tab_ctx", "compa"), ("tab_ctx", "compa_w"), ("gnn_temporal", "time_only"), ("gnn_temporal", "compa")]:
        e, lo, hi = bs(c[a] - c[b])
        C.append(list(key) + [f"{a}-{b}", round(e, 4), round(lo, 4), round(hi, 4)])
pd.DataFrame(C, columns=["block", "timing", "K", "split", "window", "contrast", "estimate", "ci_lo", "ci_hi"]) \
    .to_csv(R / "r21_descriptive_contrasts.csv", index=False)
print(pd.DataFrame(V).to_string())
