"""R23: werdykty H23-1..H23-5 (R23_PREREG.md) i podsumowania.

Wejscie: results/r23_perseed.csv, results/r23_diag.csv
Wyjscie: results/r23_verdicts.csv, results/r23_summary.csv, results/r23_increments.csv
Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0), 95% CI; Wilcoxon z korekta Holma w rodzinie.
"""
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import wilcoxon

R = Path(__file__).resolve().parent.parent / "results"
d = pd.read_csv(R / "r23_perseed.csv")
d = d[~d.model.str.contains("@")]
P = d.pivot_table(index=["t0mode", "delay", "window", "K", "seed"], columns="model", values="auc")
rng = np.random.default_rng(0)


def cell(m, dl, W, K):
    return P.xs((m, dl, W, K), level=["t0mode", "delay", "window", "K"])


def bs(x):
    x = np.asarray(x, float); s = rng.choice(x, (5000, len(x))).mean(1)
    return x.mean(), np.percentile(s, 2.5), np.percentile(s, 97.5)


def pw(x):
    x = np.asarray(x, float)
    return float(wilcoxon(x).pvalue) if np.any(x != 0) else 1.0


V = []
def fam(hyp, items):
    out = [(c, *bs(x), pw(x)) for c, x in items]
    ps = [o[4] for o in out]; order = np.argsort(ps); m = len(ps); adj = [0] * m; run = 0
    for i, j in enumerate(order):
        run = max(run, min(1, (m - i) * ps[j])); adj[j] = run
    for (c, e, lo, hi, _p), a in zip(out, adj):
        V.append(["R23", hyp, c, round(e, 4), round(lo, 4), round(hi, 4), round(a, 4), "dolna granica CI > 0",
                  "spelniona" if lo > 0 else "niespelniona"])


inc = lambda c, m: (c[m] - c.time_only)
fam("H23-1", [(f"orig d=3 W=2 K={K} ctx_t-time_only", inc(cell("orig", 3, 2, K), "ctx_t")) for K in (2, 3)])
fam("H23-2", [(f"orig d=6 W=8 K={K} ctx_t-time_only", inc(cell("orig", 6, 8, K), "ctx_t")) for K in (2, 3)])
fam("H23-3", [(f"orig W=2 K={K} przyrost(d=1)-przyrost(d=3)",
               inc(cell("orig", 1, 2, K), "ctx_t") - inc(cell("orig", 3, 2, K), "ctx_t")) for K in (2, 3)])
fam("H23-4", [(f"orig d=6 W=2 K={K} compa_w_t-time_only", inc(cell("orig", 6, 2, K), "compa_w_t")) for K in (2, 3)])
fam("H23-5", [(f"orig d={dl} W={W} K=2 ctx_t-compa_w_t", (c.ctx_t - c.compa_w_t))
              for dl, W in ((3, 2), (6, 8)) for c in [cell("orig", dl, W, 2)]])
pd.DataFrame(V, columns=["block", "hypothesis", "condition", "estimate", "ci_lo", "ci_hi", "p_holm", "rule",
                         "verdict"]).to_csv(R / "r23_verdicts.csv", index=False)

a = d.groupby(["t0mode", "delay", "window", "K", "model"]).auc.mean().unstack("model")
g = pd.read_csv(R / "r23_diag.csv").groupby(["t0mode", "delay", "window", "K"])[
    ["fresh_att", "fresh_ben", "n_attack", "n_dropped", "att_bucket_mean", "bg_bucket_mean", "att_test"]].mean()
a.join(g).round(4).reset_index().to_csv(R / "r23_summary.csv", index=False)
C = []
for key, c in P.groupby(level=["t0mode", "delay", "window", "K"]):
    for m in ("ctx_t", "fresh_t", "compa_w_t", "hop1_t"):
        e, lo, hi = bs(c[m] - c.time_only); C.append(list(key) + [f"{m}-time_only", round(e, 4), round(lo, 4), round(hi, 4)])
    e, lo, hi = bs(c.ctx_t - c.compa_w_t); C.append(list(key) + ["ctx_t-compa_w_t", round(e, 4), round(lo, 4), round(hi, 4)])
pd.DataFrame(C, columns=["t0mode", "delay", "window", "K", "contrast", "estimate", "ci_lo", "ci_hi"]).to_csv(
    R / "r23_increments.csv", index=False)
print(pd.DataFrame(V).to_string())
