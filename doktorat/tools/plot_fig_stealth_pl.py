# -*- coding: utf-8 -*-
"""Fig. 4.2 (rozprawa): skrytość ataku a granica detekcji wolumetrycznej.
Polska kopia code/analysis/plot_cascade.py::fig_stealth (etykiety PL, tytuły
bez twierdzeń, wariant emp --- ten sam co tab. k-stealth w rozprawie).
Zrodlo danych: code/results/exp_cascade_stealth_weeks3.csv."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    df = pd.read_csv(RESULTS / "exp_cascade_stealth_weeks3.csv")
    df = df[df.timing == "emp"]  # wariant jak w tab. k-stealth
    order = [1, 2, 3, 5, 999]
    xlab = ["K=1", "K=2", "K=3", "K=5", "kaskada\nmasowa"]
    xs = list(range(len(order)))

    def series(m, col):
        return [float(df[(df.K == k) & (df.model == m)][col].iloc[0]) for k in order]

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8))
    for m, c, lab, st in [
        ("compa", "#d62728", "detekcja wolumetryczna (COMPA)", "s--"),
        ("tab_ctx", "#2ca02c", "kontekst ręczny", "^:"),
        ("gnn_temporal", "#1f77b4", "temporalna sieć GNN", "o-"),
    ]:
        a1.plot(xs, series(m, "auc"), st, c=c, label=lab)
        a2.plot(xs, series(m, "recall_fpr1"), st, c=c, label=lab)
    for ax, t, ylab in [
        (a1, "AUC (ranking)", "AUC"),
        (a2, "czułość przy FPR 1\\%", "czułość@FPR 1\\%"),
    ]:
        ax.axhline(0.5 if t.startswith("AUC") else 0, ls=":", c="grey", lw=0.7)
        ax.set_xticks(xs)
        ax.set_xticklabels(xlab, fontsize=9)
        ax.set_xlabel("← ukrycie większe    ·    kaskada masowa →", fontsize=8)
        ax.set_title(t)
        ax.set_ylabel(ylab.replace("\\%", "%"))
    a1.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / "fig_cascade_stealth.pdf")
    print("[fig] zapisano", FIG / "fig_cascade_stealth.pdf")


if __name__ == "__main__":
    main()
