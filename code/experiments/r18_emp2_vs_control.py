"""R18/R20: kontekst reczny (i GNN) wobec kontroli samego numeru kubelka pod generatorem emp2
(opis spoza regul prerejestracji). Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0).
Wejscie: r18_stealth_perseed.csv (podzial po ofiarach, oba tryby tla), r20_stealth_perseed.csv (joint).
Wyjscie: results/r18_emp2_vs_control.csv
"""
import numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "results"
a = pd.read_csv(R / "r18_stealth_perseed.csv"); a = a[a.timing == "emp2"]
b = pd.read_csv(R / "r20_stealth_perseed.csv"); b = b[b.timing == "emp2"]; b["bg_mode"] = "joint"
rng = np.random.default_rng(0)
rows = []
for src, d in (("r18_victim", a), ("r20_joint", b)):
    d = d[~d.model.str.contains("@")]
    for (bg, K), g in d.groupby(["bg_mode", "K"]):
        p = g.pivot_table(index="seed", columns="model", values="auc")
        for m in ("tab_ctx", "gnn_temporal"):
            x = (p[m] - p["time_only"]).dropna().to_numpy()
            bs = rng.choice(x, (5000, len(x))).mean(1)
            rows.append(dict(source=src, bg_mode=bg, K=K, contrast=f"{m}-time_only", n=len(x), estimate=round(x.mean(), 4),
                             ci_lo=round(np.percentile(bs, 2.5), 4), ci_hi=round(np.percentile(bs, 97.5), 4)))
pd.DataFrame(rows).to_csv(R / "r18_emp2_vs_control.csv", index=False)
