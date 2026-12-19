"""Draw fig5 (H4b corroboration block matrix) from round3_summary.json."""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(
    open(os.path.join(HERE, "results", "round3_summary.json"), encoding="utf-8")
)
rhos = sorted({e["rho"] for e in d["h4b"]})
fig, axes = plt.subplots(1, len(rhos), figsize=(12, 3.6), sharey=True)
for ax, rho in zip(np.atleast_1d(axes), rhos):
    M = np.zeros((3, 4))  # rows m, cols k
    for e in d["h4b"]:
        if e["rho"] != rho:
            continue
        for mi, m in enumerate([1, 2, 3]):
            if e["m"] != m:
                continue
            for ki, k in enumerate([1, 2, 3, 4]):
                key = f"k{k}_fixation"
                if key in e:
                    M[mi, ki] = e[key]
    ax.imshow(M, cmap="RdYlGn_r", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(4))
    ax.set_xticklabels([1, 2, 3, 4])
    ax.set_yticks(range(3))
    ax.set_yticklabels([1, 2, 3])
    ax.set_xlabel("attacker sources $k$")
    ax.set_title(f"$\\rho$={rho}")
    for mi in range(3):
        for ki in range(4):
            ax.text(ki, mi, f"{M[mi, ki]:.2f}", ha="center", va="center", fontsize=8)
axes[0].set_ylabel("corroboration $m$")
fig.suptitle(
    "H4b: fixation probability (pooled over bias grid) -- "
    "the gate moves the cost floor to $k \\geq m$"
)
fig.tight_layout()
out = os.path.join(HERE, "results", "fig5_h4b_corroboration.png")
fig.savefig(out, dpi=160)
print("fig5 saved:", out)
