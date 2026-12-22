"""R20: kontrola samego numeru kubelka (time_only) w uprzezy skrytej przy trzech podzialach
(opis spoza regul prerejestracji). Sparowany bootstrap po ziarnach (5000 losowan, ziarno 0).
Wejscie: r19_stealth_perseed.csv (podzial victim i cascade, blok C), r20_stealth_perseed.csv (joint).
Wyjscie: results/r20_control_split.csv
"""
import numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "results"
a = pd.read_csv(R / "r19_stealth_perseed.csv")
b = pd.read_csv(R / "r20_stealth_perseed.csv"); b["split"] = "joint"
cols = ["split", "timing", "K", "seed", "model", "auc"]
a = a[a.block == "C"]
d = pd.concat([a[a.split.isin(["victim", "cascade"])][cols], b[cols]])
d = d[d.model == "time_only"]
p = d.pivot_table(index=["timing", "K", "seed"], columns="split", values="auc")
rng = np.random.default_rng(0)
def bs(x):
    x = np.asarray(x); m = rng.choice(x, (5000, len(x))).mean(1)
    return round(x.mean(), 4), round(np.percentile(m, 2.5), 4), round(np.percentile(m, 97.5), 4)
rows = []
for (t, K), g in p.groupby(level=[0, 1]):
    g = g.dropna()
    if g.empty:
        continue
    r = dict(timing=t, K=K, n=len(g), victim=round(g.victim.mean(), 4), cascade=round(g.cascade.mean(), 4), joint=round(g.joint.mean(), 4))
    for k in ("cascade", "joint"):
        e, lo, hi = bs(g[k] - g.victim); r.update({f"{k}_minus_victim": e, f"{k}_lo": lo, f"{k}_hi": hi})
    e, lo, hi = bs(g.joint - 0.5); r.update(joint_minus_05=e, joint05_lo=lo, joint05_hi=hi)
    rows.append(r)
pd.DataFrame(rows).to_csv(R / "r20_control_split.csv", index=False)
