"""Figure for the TNSM version, drawn from the R20 result files (no new runs)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parents[1] / "code" / "results"

# tablicowe K<=5: R20 (joint) i przebiegi R11 (victim); GNN wszystkie K i K=999 wszystkie detektory: R27
old_j = pd.read_csv(RES / "r20_auc_summary.csv")
old_j = old_j[old_j.timing == "det"].set_index("K")
old_v = pd.read_csv(RES / "exp_cascade_stealth_weeks3.csv")
old_v = old_v[old_v.timing == "det"].pivot(index="K", columns="model", values="auc")
new = pd.read_csv(RES / "r27_stealth_summary.csv")
new = new[new.timing == "det"]


def merged(old, split):
    out = old[["tab_ctx", "compa", "gnn_temporal"]].copy()
    n = new[new.split == split].pivot(index="K", columns="detector", values="auc")
    out["gnn_temporal"] = n["gnn_temporal"]
    out.loc[999, ["tab_ctx", "compa"]] = n.loc[999, ["tab_ctx", "compa"]]
    return out


joint, victim = merged(old_j, "joint"), merged(old_v, "victim")

ks, labels = [1, 2, 3, 5, 999], ["1", "2", "3", "5", "∞"]
plt.rcParams.update({"font.size": 8, "font.family": "serif", "pdf.fonttype": 42})
fig, ax = plt.subplots(figsize=(3.45, 2.3))
for model, name, color, marker in [
    ("tab_ctx", "cascade context", "C0", "o"),
    ("gnn_temporal", "temporal GNN", "C3", "s"),
    ("compa", "volume", "C2", "^"),
]:
    ax.plot(labels, victim.loc[ks, model], "--", color=color, marker=marker, ms=3, mfc="white")
    ax.plot(labels, joint.loc[ks, model], "-", color=color, marker=marker, ms=3, label=name)
ax.axhline(0.5, color="grey", lw=0.6, ls=":")
ax.set_xlabel("messages per carrier, K")
ax.set_ylabel("AUC")
ax.set_ylim(0.45, 0.9)
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.45, 1.0), fontsize=6.5, columnspacing=0.8)
fig.tight_layout(pad=0.3)
fig.savefig(HERE / "figures" / "fig_split.pdf")
