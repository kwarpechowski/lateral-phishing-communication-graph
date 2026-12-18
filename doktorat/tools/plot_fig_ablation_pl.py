# -*- coding: utf-8 -*-
"""Fig. 5.2 (rozprawa): ablacja warstw multipleksu pod rytmem estymowanym.
Polska kopia code/analysis/plot_figures.py::fig_ablation (etykiety PL,
tytul bez tezy i bez 'real OSINT categories' --- warstwy OSINT sa syntetyczne).
Zrodlo danych: code/results/exp_ablation.csv (kumulatywna ablacja pod rytmem
estymowanym z wczesniejszych tygodni; ostatni słupek = 0,79 wg CSV)."""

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

# Etykiety jak w CSV (kolejnosc kumulatywna z exp_extended.ablation())
_LABELS = {
    "kontakty": "kontakty",
    "+konferencje": "+konferencje",
    "+certyfikaty": "+certyfikaty",
    "+umiejetnosci": "+umiejętności",
    "+rutyna": "+rutyna",
    "+wydarzenia": "+wydarzenia",
    "+pretexty": "+preteksty",
    "+platformy": "+platformy",
    "+zainteresowania": "+zainteresowania",
    "+czasowa (pelny)": "+czasowa\n(pełny)",
}


def main():
    df = pd.read_csv(RESULTS / "exp_ablation.csv")
    labels = [_LABELS.get(c, c) for c in df["config"]]
    fig, ax = plt.subplots(figsize=(6.0, 2.9))
    colors = ["#888888"] * (len(df) - 1) + ["#1f77b4"]
    ax.bar(range(len(df)), df["auc"], color=colors)
    ax.axhline(0.5, ls=":", c="grey", lw=0.8)
    for i, a in enumerate(df["auc"]):
        ax.text(i, a + 0.01, f"{a:.2f}".replace(".", ","), ha="center", fontsize=9)
    ax.set_xticks(range(len(df)))
    ax.set_xticklabels(labels, fontsize=9, rotation=25, ha="right")
    ax.tick_params(axis="y", labelsize=9)
    ax.set_ylabel("AUC", fontsize=9)
    ax.set_ylim(0.45, 0.92)
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda v, _p: f"{v:.2f}".replace(".", ","))
    )
    ax.set_title("Ablacja warstw (rytm estymowany)", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "fig_ablation.pdf")
    plt.close(fig)
    print(f"[fig] {FIG / 'fig_ablation.pdf'}")


if __name__ == "__main__":
    main()
