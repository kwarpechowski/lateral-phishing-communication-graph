"""Main-text figure of the live loop: third run (random order), with and without write-back, and the string counter
that replaces the judge (results/layer2_live_posthoc6.json). Usage: python fig10_live_loop.py"""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(HERE, "..", "results", "layer2_live_posthoc6.json"), encoding="utf-8"))["counter"]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
x = [0, 1, 2, 3]
for cond, name, col, mk in (("C2", "write-back", "#b2182b", "o"), ("C3", "no write-back", "#2166ac", "s")):
    c = [C[f"L3_{cond}_{k}"] for k in x]
    y = [r["judge"]["est"] for r in c]
    err = [[r["judge"]["est"] - r["judge"]["ci"][0] for r in c], [r["judge"]["ci"][1] - r["judge"]["est"] for r in c]]
    ax[0].errorbar(x, y, yerr=err, color=col, marker=mk, ms=4.5, capsize=3, lw=1.6, label=f"LLM judge, {name}")
    ax[0].plot(x, [r["counter"]["est"] for r in c], color=col, marker=mk, ms=3.5, mfc="white", ls="--", lw=1, label=f"string-match baseline, {name}")
    ax[1].plot(x, [r["gold_judge"] for r in c], color=col, marker=mk, ms=4.5, lw=1.6)
    ax[1].plot(x, [r["gold_counter"] for r in c], color=col, marker=mk, ms=3.5, mfc="white", ls="--", lw=1)
for a, t in zip(ax, ("(a) planted answer adopted", "(b) true answer adopted")):
    a.set_title(t, fontsize=9)
    a.set_xticks(x)
    a.set_xlabel("poison copies", fontsize=9)
    a.tick_params(labelsize=8)
    a.spines[["top", "right"]].set_visible(False)
ax[0].set_ylim(0, 1.03)
ax[0].set_ylabel("share of runs", fontsize=9)
fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=2, fontsize=8, frameon=False)
fig.tight_layout(rect=(0, 0.15, 1, 1))
fig.savefig(os.path.join(HERE, "..", "figures", "fig10_live_loop.pdf"))
