# -*- coding: utf-8 -*-
"""Rys. 5.4 (rozprawa): audyt Enron — dwie krzywe rytmu, wersja PL.

Polska kopia code/analysis/plot_figures.py::fig_enron_audit (te same
dane: exp_enron_leak_audit_late.csv; rytm z pełnej historii vs z
wczesnych 60%), etykiety PL z przecinkiem dziesiętnym, tytuł bez tezy
(wnioski w podpisie LaTeX)."""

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
        "font.size": 9,
        "font.family": "DejaVu Sans",
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def _pl(v, _p=None):
    return f"{v:.2f}".replace(".", ",")


def main():
    df = pd.read_csv(RESULTS / "exp_enron_leak_audit_late.csv")
    rates = sorted(df["off_hours_rate"].unique())
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 3.0))
    xs = [r * 100 for r in rates]
    # dwa modele (warstwa czasowa, pełny multipleks) x dwa okna estymacji rytmu
    for model, mk, ls, mlab in [
        ("tc_only", "o", "-", "warstwa czasowa"),
        ("full", "s", "--", "pełny multipleks"),
    ]:
        for rh, c, rlab in [
            ("full", "#1f77b4", "rytm z pełnej historii"),
            ("early", "#ff7f0e", "rytm z wczesnych 60% historii"),
        ]:
            d = df[(df.model == model) & (df.rhythm == rh)].set_index("off_hours_rate")
            lab = f"{mlab}, {rlab}"
            a1.plot(xs, [d.loc[r, "auc"] for r in rates], marker=mk, c=c,
                    linestyle=ls, label=lab)
            a2.plot(xs, [d.loc[r, "recall_fpr1"] for r in rates], marker=mk,
                    c=c, linestyle=ls, label=lab)
    a1.set_ylabel("AUC", fontsize=9)
    a1.set_title("AUC", fontsize=9)
    a1.set_ylim(0.6, 0.96)
    a2.set_ylim(0, 0.8)
    a2.set_ylabel("czułość@FPR 1%", fontsize=9)
    a2.set_title("czułość@FPR 1%", fontsize=9)
    for ax in (a1, a2):
        ax.set_xlabel("ruch legalny poza rytmem [%]", fontsize=9)
        ax.tick_params(labelsize=9)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(_pl))
        ax.grid(alpha=0.3)
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    fig.savefig(FIG / "fig_enron_audit.pdf")
    plt.close(fig)
    print(f"[fig] {FIG / 'fig_enron_audit.pdf'}")


if __name__ == "__main__":
    main()
