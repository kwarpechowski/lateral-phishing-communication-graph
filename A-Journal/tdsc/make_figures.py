"""Figures of the TDSC version, drawn from committed result files (no new experiments).

Run from the repository root:  code/.venv-r18/bin/python A-Journal/tdsc/make_figures.py
"""
import re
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


def real_table():
    """Rows of the real-graph table as printed in main.tex (graph, regime, 12 numbers)."""
    tex = (HERE / "main.tex").read_text()
    body = tex.split("\\label{tab:real}")[1].split("\\end{tabular}")[0]
    rows, graph = [], None
    for line in body.splitlines():
        if "multirow" in line:
            graph = re.search(r"\{\*\}\{(.*)\}\s*$", line).group(1).replace("\\texttt{", "").rstrip("}")
        m = re.match(r"\s*& (.+?) & ((?:[01]\.\d\d & ){11}[01]\.\d\d)", line)
        if m:
            regime = m.group(1).replace("$\\le$7~d", "≤7 d")
            rows.append((graph, regime, [float(x) for x in m.group(2).split("&")]))
    assert len(rows) == 14, len(rows)
    return rows


def fig_leak():
    rows = real_table()
    fig, ax = plt.subplots(figsize=(COL, 3.0))
    y = np.arange(len(rows))[::-1]
    for yi, (_g, _r, v) in zip(y, rows):
        ax.plot([v[1], v[0]], [yi, yi], color=GREY, lw=0.8, zorder=1)
    ax.scatter([v[0] for *_, v in rows], y, s=18, facecolor="white", edgecolor=RED, zorder=2, label="victim split")
    ax.scatter([v[1] for *_, v in rows], y, s=18, color=BLUE, zorder=2, label="joint split")
    ax.set_yticks(y, [f"{g}: {r}" for g, r, _ in rows], fontsize=6.3)
    ax.axvline(0.5, color="black", lw=0.6, ls=":")
    ax.set_xlim(0.35, 1.02)
    ax.set_xlabel("AUC of the time-only control")
    ax.legend(loc="lower center", bbox_to_anchor=(0.3, 1.0), ncol=2)
    save(fig, "fig_leak")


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
    series = [("compa", "volume", GREEN, "^"), ("compa_w", "windowed volume", ORANGE, "v"),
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


def fig_rhythm():
    d = pd.read_csv(RES / "r29_local_decomp.csv")
    fig, axes = plt.subplots(1, 2, figsize=(COL, 1.9), sharey=True)
    ks, labels = [1, 2, 3, 5, 999], ["1", "2", "3", "5", "∞"]
    vol = a_parts()
    vol = vol[vol.detector == "compa"].groupby(["timing", "K"]).auc.mean()
    for ax, timing, title in zip(axes, ["det", "emp2"], ["det", "emp"]):
        for feat, name, color, marker in [("hop1", "all local", BLUE, "o"), ("rhythm", "rhythm bit alone", RED, "D"),
                                          ("degrees", "degrees alone", GREY, "s")]:
            s = d[(d.timing == timing) & (d.features == feat)].set_index("K").auc.loc[ks]
            ax.plot(labels, s, color=color, marker=marker, ms=3, lw=1, label=name)
        ax.plot(labels, vol.loc[timing].loc[ks], color=GREEN, marker="^", ms=3, lw=1, ls="--", label="volume")
        ax.axhline(0.5, color="black", lw=0.6, ls=":")
        ax.set_title(title, fontsize=8)
        ax.set_xlabel("$K$")
    axes[0].set_ylabel("AUC")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, bbox_to_anchor=(0.55, 1.22))
    fig.tight_layout(pad=0.3)
    save(fig, "fig_rhythm")


def fig_artifacts():
    d = pd.read_csv(RES / "r29_volume_artifacts.csv").set_index(["dataset", "rezym"])
    graphs = [("enron", "Enron"), ("college", "CollegeMsg"), ("eu_temporal", "Eu-core")]
    regimes = [("blast_det", "blast"), ("stealthy_det", "stealthy det"), ("stealthy_emp", "stealthy emp"),
               ("adaptive_unbounded", "adaptive"), ("adaptive_bounded", "adaptive, ≤7 d")]
    rows = [(f"{gn}: {rn}", d.loc[(g, r)]) for g, gn in graphs for r, rn in regimes if (g, r) in d.index]
    assert len(rows) == 14
    fig, ax = plt.subplots(figsize=(COL, 3.0))
    y = np.arange(len(rows))[::-1]
    for col, name, color, marker in [("auc_vol", "volume (three inputs)", GREEN, "^"),
                                     ("auc_n_sv_only", "count to this recipient", BLUE, "o"),
                                     ("auc_n_sb_only", "count in this bucket", ORANGE, "s")]:
        ax.scatter([r[col] for _, r in rows], y, s=16, color=color, marker=marker, label=name)
    ax.set_yticks(y, [n for n, _ in rows], fontsize=6.3)
    ax.grid(axis="y", lw=0.3, alpha=0.5)
    ax.axvline(0.5, color="black", lw=0.6, ls=":")
    ax.set_xlim(0.45, 1.0)
    ax.set_xlabel("AUC (joint split, post hoc)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.3, 1.0), ncol=2)
    save(fig, "fig_artifacts")


if __name__ == "__main__":
    fig_leak()
    fig_stealth()
    fig_rhythm()
    fig_artifacts()
