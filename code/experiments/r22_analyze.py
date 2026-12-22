"""R22: werdykty H22-1..H22-4 (R22_PREREG.md) i podsumowania.

Wejscie: results/r22_perseed.csv, results/r22_diag.csv
Wyjscie: results/r22_verdicts.csv, results/r22_summary.csv (AUC + diagnostyka na komorke),
         results/r22_contrasts.csv (tab_ctx-time_only, tab_ctx-compa_w na komorke)
Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0), 95% CI; Wilcoxon z korekta Holma w rodzinie.
"""
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import wilcoxon

R = Path(__file__).resolve().parent.parent / "results"
d = pd.read_csv(R / "r22_perseed.csv")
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
def fam(hyp, items, rule, ok):
    out = [(c, *bs(x), pw(x)) for c, x in items]
    ps = [o[4] for o in out]; order = np.argsort(ps); m = len(ps); adj = [0] * m; run = 0
    for i, j in enumerate(order):
        run = max(run, min(1, (m - i) * ps[j])); adj[j] = run
    for (c, e, lo, hi, _p), a in zip(out, adj):
        V.append(["R22", hyp, c, round(e, 4), round(lo, 4), round(hi, 4), round(a, 4), rule,
                  "spelniona" if ok(e, lo, hi) else "niespelniona"])


fam("H22-1", [(f"orig d={dl} W={dl+1} K={K} tab_ctx-time_only", (c.tab_ctx - c.time_only))
              for dl in (3, 4) for K in (2, 3) for c in [cell("orig", dl, dl + 1, K)]],
    "dolna granica CI > 0", lambda e, lo, hi: lo > 0)
fam("H22-2", [(f"orig d=6 W={W} K={K} tab_ctx-time_only", (c.tab_ctx - c.time_only))
              for W in (2, 3, 4, 6, 8) for K in (2, 3) for c in [cell("orig", 6, W, K)]],
    "brak istotnej przewagi (dolna granica CI <= 0)", lambda e, lo, hi: lo <= 0)
fam("H22-3", [(f"fit d=3 W=2 K={K} tab_ctx-time_only", (c.tab_ctx - c.time_only))
              for K in (2, 3) for c in [cell("fit", 3, 2, K)]],
    "dolna granica CI <= 0", lambda e, lo, hi: lo <= 0)
fam("H22-4", [(f"fit d=3 W=2 K={K} tab_ctx-compa_w", (c.tab_ctx - c.compa_w))
              for K in (2, 3) for c in [cell("fit", 3, 2, K)]],
    "gorna granica CI < 0", lambda e, lo, hi: hi < 0)
pd.DataFrame(V, columns=["block", "hypothesis", "condition", "estimate", "ci_lo", "ci_hi", "p_holm", "rule",
                         "verdict"]).to_csv(R / "r22_verdicts.csv", index=False)

a = d.groupby(["t0mode", "delay", "window", "K", "model"]).auc.mean().unstack("model")
g = pd.read_csv(R / "r22_diag.csv").groupby(["t0mode", "delay", "window", "K"])[
    ["fresh_att", "fresh_ben", "n_attack", "n_dropped", "att_bucket_mean", "bg_bucket_mean", "att_train", "att_test"]].mean()
a.join(g).round(4).reset_index().to_csv(R / "r22_summary.csv", index=False)
C = []
for key, c in P.groupby(level=["t0mode", "delay", "window", "K"]):
    for x, y in (("tab_ctx", "time_only"), ("tab_ctx", "compa_w"), ("tab_ctx", "compa"), ("fresh_bit", "time_only")):
        e, lo, hi = bs(c[x] - c[y]); C.append(list(key) + [f"{x}-{y}", round(e, 4), round(lo, 4), round(hi, 4)])
pd.DataFrame(C, columns=["t0mode", "delay", "window", "K", "contrast", "estimate", "ci_lo", "ci_hi"]).to_csv(
    R / "r22_contrasts.csv", index=False)
print(pd.DataFrame(V).to_string())
