"""R20: pelna hierarchia detektorow przy trzech podzialach (opis spoza regul prerejestracji;
prerejestracja R20 przewidywala opis "hierarchia detektorow - wszystkie AUC i czulosci").

Wejscie: exp_cascade_weeks3_perseed.csv (po ofiarach), exp_cascade_r19cascade_weeks3_perseed.csv
(po kaskadach), exp_cascade_r20joint_weeks3_perseed.csv (rozlaczny po ofiarach i kaskadach).
Wyjscie: results/r20_hier_full.csv, results/r20_hier_full_contrasts.csv
(sparowany bootstrap po ziarnach, 5000 losowan, ziarno 0).
"""
import numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "results"
SPLITS = {"victim": "exp_cascade_weeks3_perseed.csv", "cascade": "exp_cascade_r19cascade_weeks3_perseed.csv",
          "joint": "exp_cascade_r20joint_weeks3_perseed.csv"}
MODELS = ["time_only", "tab_ctx", "tab_1hop", "gnn_static", "gnn_temporal", "compa"]
D = {k: pd.read_csv(R / v) for k, v in SPLITS.items()}
rows = []
for k, d in D.items():
    g = d[d.model.isin(MODELS)].groupby("model")[["auc", "recall_fpr1"]].mean()
    for m in MODELS:
        rows.append(dict(split=k, model=m, auc=round(g.loc[m, "auc"], 4), recall_fpr1=round(g.loc[m, "recall_fpr1"], 4)))
pd.DataFrame(rows).to_csv(R / "r20_hier_full.csv", index=False)
rng = np.random.default_rng(0)
P = {k: d.pivot_table(index="seed", columns="model", values="auc") for k, d in D.items()}
def bs(x):
    x = np.asarray(x); m = rng.choice(x, (5000, len(x))).mean(1)
    return round(x.mean(), 4), round(np.percentile(m, 2.5), 4), round(np.percentile(m, 97.5), 4)
C = []
for m in MODELS:
    C.append(("joint-victim", m, *bs(P["joint"][m] - P["victim"][m])))
for a, b in [("gnn_static", "tab_1hop"), ("gnn_static", "compa"), ("tab_ctx", "gnn_static")]:
    for k in ("victim", "joint"):
        C.append((k, f"{a}-{b}", *bs(P[k][a] - P[k][b])))
pd.DataFrame(C, columns=["split", "contrast", "estimate", "ci_lo", "ci_hi"]).to_csv(R / "r20_hier_full_contrasts.csv", index=False)
