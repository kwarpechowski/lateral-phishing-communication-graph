"""Rysunki dodane w rozprawie (nie występują w artykułach). Uruchomienie z katalogu repozytorium:
    python doktorat/figures/gen_figures_rozprawa.py
Wejście: wyłącznie pliki code/results/*.csv. Wyjście: doktorat/figures/r_*.pdf."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "code" / "results"
OUT = ROOT / "doktorat" / "figures"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def fanout():
    d = pd.read_csv(RES / "cb_surgical_fanout.csv")
    series = [("auc_temporalny-GNN", "GNN temporalny", "#1f77b4", "o"),
              ("auc_COMPA", "wolumetryczny (COMPA)", "#ff7f0e", "s"),
              ("auc_reczny-kontekst", "kontekst ręczny", "#2ca02c", "^"),
              ("auc_hopper", "ścieżkowy (Hopper)", "#7f7f7f", "D")]
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for col, lab, c, m in series:
        ax.plot(d["fanout"], d[col], marker=m, color=c, label=lab)
    ax.axhline(0.5, ls=":", c="grey", lw=0.8)
    ax.set_xlabel("liczba odbiorców wysyłki (fan-out)")
    ax.set_ylabel("AUC")
    ax.set_xticks(d["fanout"])
    ax.set_ylim(0.4, 1.0)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "r_fanout.pdf")


def fusion():
    syn = pd.read_csv(RES / "r15_summary_auc.csv")
    syn["label"] = "symulacja: " + syn["mode"] + "/" + syn["regime"].astype(str)
    real = pd.read_csv(RES / "r15_real_summary_auc.csv")
    real["label"] = real["dataset"] + ": " + real["rezym"] + " (" + real["timing"] + ")"
    d = pd.concat([syn[["label", "compa", "ctx", "gnn", "fusion_oof", "rank_fusion"]],
                   real[["label", "compa", "ctx", "gnn", "fusion_oof", "rank_fusion"]]], ignore_index=True)
    best = d[["compa", "ctx", "gnn"]].max(axis=1)
    d["sup"] = d["fusion_oof"] - best
    d["rank"] = d["rank_fusion"] - best
    d = d.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.2, 7.2))
    y = range(len(d))
    ax.axvline(0, c="grey", lw=0.8)
    ax.scatter(d["sup"], y, color="#1f77b4", label="fuzja nadzorowana", zorder=3)
    ax.scatter(d["rank"], y, color="#ff7f0e", marker="x", label="średnia rang", zorder=3)
    ax.set_yticks(list(y))
    ax.set_yticklabels(d["label"], fontsize=7)
    ax.set_xlabel("AUC fuzji minus AUC najlepszego pojedynczego detektora")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT / "r_fusion_regimes.pdf")


def exposure():
    d = pd.read_csv(RES / "exp_susceptibility_cf_agg.csv")
    d = d[d["channel"] == "compromised"]
    groups = [("executive", "zarząd"), ("senior", "wyższa\nkadra"), ("mid", "średni\nszczebel"),
              ("junior", "młodszy\npersonel")]
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    w = 0.38
    for k, (suffix, lab, c) in enumerate([("", "próg globalny", "#bbbbbb"),
                                         ("|per_group_thr", "próg osobny dla grupy", "#1f77b4")]):
        vals, lo, hi = [], [], []
        for g, _ in groups:
            r = d[d["group"] == f"seniority:{g}{suffix}"].iloc[0]
            vals.append(r["recall_mean"]); lo.append(r["recall_mean"] - r["ci_lo"]); hi.append(r["ci_hi"] - r["recall_mean"])
        xs = [i + (k - 0.5) * w for i in range(len(groups))]
        ax.bar(xs, vals, w, yerr=[lo, hi], capsize=3, color=c, label=lab)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[1] for g in groups])
    ax.set_ylabel("czułość przy FPR 1%")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "r_exposure_threshold.pdf")


if __name__ == "__main__":
    fanout(); fusion(); exposure()
    print("ok")
