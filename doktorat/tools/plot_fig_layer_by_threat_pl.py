# -*- coding: utf-8 -*-
"""Fig. 5.3 (rozprawa): ablacja grupowa per zagrozenie.
Polska kopia code/analysis/plot_figures.py::fig_layer_by_threat
(etykiety PL). Zrodlo: code/results/exp_layer_by_threat.csv
(kanal przejec: tylko czas 0,78; pelny model 0,78; tylko OSINT 0,51)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent  # artykuly_bogdan
RESULTS = ROOT / "code" / "results"
FIG = Path(__file__).resolve().parent.parent / "figures"

plt.rcParams.update(
    {
        "font.size": 11,
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "axes.unicode_minus": False,
        "font.family": "DejaVu Sans",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def main():
    df = pd.read_csv(RESULTS / "exp_layer_by_threat.csv")
    tasks = [
        ("nowi_nadawcy", "Nowi nadawcy (fałszywe alarmy)"),
        ("przejecia", "Przejęcia kont (przeoczenia)"),
    ]
    cfgs = [
        ("tylko_OSINT", "tylko OSINT", "#2ca02c"),
        ("tylko_czas", "tylko czas", "#ff7f0e"),
        ("full", "pełny", "#1f77b4"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(6.2, 2.8), sharey=True)
    for ax, (tk, tlab) in zip(axes, tasks):
        sub = df[df["task"] == tk].set_index("config")["auc"]
        vals = [sub.get(c, 0) for c, _l, _col in cfgs]
        ax.bar(range(len(cfgs)), vals, color=[c for _k, _l, c in cfgs])
        ax.axhline(0.5, ls=":", c="grey", lw=0.8)
        for i, v in enumerate(vals):
            ax.text(i, v + 0.01, f"{v:.2f}".replace(".", ","), ha="center", fontsize=9)
        ax.set_xticks(range(len(cfgs)))
        ax.set_xticklabels([l for _k, l, _c in cfgs], fontsize=9)
        ax.set_title(tlab, fontsize=10)
        ax.set_ylim(0.45, 0.95)
        ax.yaxis.set_major_formatter(
            mticker.FuncFormatter(lambda v, _p: f"{v:.2f}".replace(".", ","))
        )
    axes[0].set_ylabel("AUC", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "fig_layer_by_threat.pdf")
    plt.close(fig)
    print(f"[fig] {FIG / 'fig_layer_by_threat.pdf'}")


if __name__ == "__main__":
    main()
