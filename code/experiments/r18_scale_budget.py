"""R18-C: czulosc@1% GNN temporalnego przy 19 i 200 organizacjach dla obu budzetow (80 i 120 epok).
Prerejestrowany test H18-C1 dotyczy 120 epok (r18_verdicts.csv); wiersz 80 epok jest opisowy.
Bootstrap niesparowany po ziarnach (10 000 losowan, ziarno 0), jak w prerejestracji.
Wyjscie: results/r18_scale_budget.csv
"""
import numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "results"
rows = []
samp = {}
for e in (80, 120):
    a = pd.read_csv(R / f"exp_cascade_org_weeks3_r18e{e}_perseed.csv")
    b = pd.read_csv(R / f"exp_cascade_scale1600_org_weeks3_r18e{e}_perseed.csv")
    x = a[a.model == "gnn_temporal"].recall_fpr1.to_numpy()
    y = b[b.model == "gnn_temporal"].recall_fpr1.to_numpy()
    rng = np.random.default_rng(0)
    m = rng.choice(x, (10000, len(x))).mean(1) - rng.choice(y, (10000, len(y))).mean(1)
    samp[e] = (x, y, m)
    rows.append(dict(epochs=e, n19=len(x), n200=len(y), r_19org=round(x.mean(), 4), r_200org=round(y.mean(), 4),
                     diff=round(x.mean() - y.mean(), 4), ci_lo=round(np.percentile(m, 2.5), 4), ci_hi=round(np.percentile(m, 97.5), 4),
                     preregistered=(e == 120)))
# roznica efektu skali miedzy budzetami (80 - 120 epok); proby 80 i 120 epok sa niezalezne
did = samp[80][2] - samp[120][2]
e80 = samp[80][0].mean() - samp[80][1].mean(); e120 = samp[120][0].mean() - samp[120][1].mean()
rows.append(dict(epochs="80-120", n19=None, n200=None, r_19org=None, r_200org=None, diff=round(e80 - e120, 4),
                 ci_lo=round(np.percentile(did, 2.5), 4), ci_hi=round(np.percentile(did, 97.5), 4), preregistered=False))
pd.DataFrame(rows).to_csv(R / "r18_scale_budget.csv", index=False)
print(pd.DataFrame(rows))
