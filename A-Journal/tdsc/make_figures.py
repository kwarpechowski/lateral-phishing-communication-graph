"""Figures of the TDSC version, drawn from committed result files (no new experiments).

Run from the repository root:  code/.venv-r18/bin/python A-Journal/tdsc/make_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "code"
RES = CODE / "results"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)

plt.rcParams.update({"font.size": 8, "font.family": "serif", "pdf.fonttype": 42, "axes.linewidth": 0.6,
                     "legend.fontsize": 7, "legend.frameon": False})
COL, WIDE = 3.45, 7.1
BLUE, RED, GREEN, GREY, ORANGE = "#1f5fa8", "#b8342c", "#2e7d4f", "#7a7a7a", "#d0821f"


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02, metadata={"CreationDate": None})
    plt.close(fig)
    print(name)


def a_parts():
    files = [f for f in sorted((RES / "r29_parts").glob("a_*.csv")) if not f.stem.endswith("seed99")]
    d = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    return d[d.split == "joint"]


def fig_stealth():
    d = a_parts()
    g = d.groupby(["timing", "K", "detector"]).auc.agg(["mean", "std", "count"])
    assert (g["count"] == 20).all()
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 2.3), sharey=True)
    ks, labels = [1, 2, 3, 5, 999], ["1", "2", "3", "5", "∞"]
    series = [("compa", "volume", GREEN, "^"), ("compa_w", "short-window volume", ORANGE, "v"),
              ("hop1", "local features", BLUE, "o"), ("tab_ctx", "cascade context", GREY, "s"),
              ("gnn_temporal", "temporal GNN", RED, "D")]
    for ax, timing, title in zip(axes, ["det", "emp2"], ["(a) det schedule", "(b) emp schedule"]):
        for j, (det, name, color, marker) in enumerate(series):
            s = g.loc[timing].xs(det, level="detector").loc[ks]
            x = np.arange(len(ks)) + 0.06 * (j - 2)
            ax.errorbar(x, s["mean"], yerr=2.093 * s["std"] / np.sqrt(s["count"]), color=color, marker=marker,
                        ms=3.2, lw=1, elinewidth=0.6, capsize=1.5, label=name)
        ax.axhline(0.5, color="black", lw=0.6, ls=":")
        ax.set_xticks(range(len(ks)), labels)
        ax.set_xlabel("messages per carrier, $K$")
        ax.set_title(title, fontsize=8)
    axes[0].set_ylabel("AUC (joint split)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(pad=0.3)
    save(fig, "fig_stealth")


if __name__ == "__main__":
    fig_stealth()
