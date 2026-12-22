"""R22: kontrasty opisowe (spoza regul prerejestracji) po przegladzie 98.

- wzrost kontroli numeru kubelka z opoznieniem: time_only(d) - time_only(d=1), orig, W=2
- bezwzgledne AUC kontekstu: tab_ctx(d, W) - tab_ctx(d=1, W), orig
- licznik okienkowy i kontekst wobec kontroli: compa_w - time_only, tab_ctx - time_only, orig, W=2
Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0). Wejscie: r22_perseed.csv.
Wyjscie: results/r22_descriptive.csv
"""
import numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "results"
d = pd.read_csv(R / "r22_perseed.csv"); d = d[~d.model.str.contains("@")]
P = d[d.t0mode == "orig"].pivot_table(index=["delay", "window", "K", "seed"], columns="model", values="auc")
rng = np.random.default_rng(0)
def bs(x):
    x = np.asarray(x, float); s = rng.choice(x, (5000, len(x))).mean(1)
    return round(x.mean(), 4), round(np.percentile(s, 2.5), 4), round(np.percentile(s, 97.5), 4)
rows = []
for K in (2, 3):
    for dl in (3, 4, 6):
        a, b = P.xs((dl, 2, K)), P.xs((1, 2, K))
        rows.append(("time_only(d)-time_only(1)", dl, 2, K, *bs(a.time_only - b.time_only)))
        for W in (2, 4, 6, 8):
            a, b = P.xs((dl, W, K)), P.xs((1, W, K))
            rows.append(("tab_ctx(d)-tab_ctx(1)", dl, W, K, *bs(a.tab_ctx - b.tab_ctx)))
    for dl in (1, 3, 4, 6):
        c = P.xs((dl, 2, K))
        rows.append(("compa_w-time_only", dl, 2, K, *bs(c.compa_w - c.time_only)))
        rows.append(("tab_ctx-time_only", dl, 2, K, *bs(c.tab_ctx - c.time_only)))
pd.DataFrame(rows, columns=["contrast", "delay", "window", "K", "estimate", "ci_lo", "ci_hi"]).to_csv(R / "r22_descriptive.csv", index=False)
