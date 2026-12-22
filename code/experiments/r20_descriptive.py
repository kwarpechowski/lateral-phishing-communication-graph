"""R20: kontrasty opisowe (spoza prerejestracji) do zdan opisowych tekstu.

Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0), 95% CI.
Wejscie: results/r20_stealth_perseed.csv. Wyjscie: results/r20_descriptive_contrasts.csv.
To NIE sa werdykty; werdykty sa w r20_verdicts.csv.
"""
import numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "results"
d = pd.read_csv(R / "r20_stealth_perseed.csv")
d = d[~d.model.str.contains("@")]
p = d.pivot_table(index=["timing", "K", "seed"], columns="model", values="auc")
rng = np.random.default_rng(0)
PAIRS = [("gnn_temporal", "compa"), ("gnn_temporal", "time_only"), ("gnn_temporal", None),
         ("tab_ctx", "time_only"), ("tab_ctx", None), ("tab_ctx", "compa")]
rows = []
for (t, K), g in p.groupby(level=[0, 1]):
    for a, b in PAIRS:
        x = (g[a] - (g[b] if b else 0.5)).to_numpy()
        m = rng.choice(x, (5000, len(x))).mean(1)
        rows.append(dict(timing=t, K=K, contrast=f"{a}-{b or '0.5'}", n=len(x),
                         estimate=round(x.mean(), 4), ci_lo=round(np.percentile(m, 2.5), 4),
                         ci_hi=round(np.percentile(m, 97.5), 4)))
pd.DataFrame(rows).to_csv(R / "r20_descriptive_contrasts.csv", index=False)
print(len(rows))
