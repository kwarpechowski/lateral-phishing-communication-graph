"""Rysunki dodane w rozprawie (nie występują w artykułach). Uruchomienie z katalogu repozytorium:
    python doktorat/figures/gen_figures_rozprawa.py
Wejście: wyłącznie pliki code/results/*.csv. Wyjście: doktorat/figures/r_*.pdf."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "code" / "results"
OUT = ROOT / "doktorat" / "figures"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

SYN = {("cascade", "default"): "kaskada domyślna",
       ("legal", "baseline"): "ruch legalny: bazowy",
       ("legal", "legal-easy"): "ruch legalny: łatwy",
       ("legal", "legal-hard"): "ruch legalny: trudny",
       ("legal", "stealth"): "ruch legalny + atak skryty",
       ("legal", "stealth+legal-hard"): "ruch legalny trudny + atak skryty",
       ("stealth", "1"): "atak skryty, K=1",
       ("stealth", "2"): "atak skryty, K=2",
       ("stealth", "3"): "atak skryty, K=3",
       ("stealth", "5"): "atak skryty, K=5",
       ("stealth", "999"): "blast (wszyscy odbiorcy)"}
DS = {"enron": "Enron", "college": "CollegeMsg", "eu_temporal": "email-Eu-core"}
REG = {"adaptive_bounded": "adaptacyjny ograniczony", "adaptive_unbounded": "adaptacyjny nieograniczony",
       "blast_det": "blast", "stealthy_det": "skryty (det)", "stealthy_emp": "skryty (emp)"}


def comma_axis(ax, axis="y", nd=2):
    """Przecinek dziesiętny na osi (polska konwencja)."""
    def f(v, _):
        t = f"{v:.{max(nd, 3)}f}".rstrip("0").rstrip(".")
        return t.replace(".", ",").replace("-", "−")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(FuncFormatter(f))


def fanout():
    d = pd.read_csv(RES / "r27_fanout_summary.csv")
    d = d[d.split == "joint"].pivot(index="fanout", columns="detector", values="auc")
    series = [("temporalny-GNN", "GNN temporalny", "#1f77b4", "o", "-"),
              ("COMPA", "wolumetryczny (COMPA)", "#ff7f0e", "s", "-"),
              ("reczny-kontekst", "kontekst ręczny", "#2ca02c", "^", "-"),
              ("hopper", "ścieżkowy (Hopper)", "#7f7f7f", "D", "-"),
              ("time_only", "sam numer kubełka", "black", "x", "--")]
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for col, lab, c, m, ls in series:
        ax.plot(d.index, d[col], marker=m, ls=ls, color=c, label=lab)
    ax.axhline(0.5, ls=":", c="grey", lw=0.8)
    ax.set_xlabel("liczba odbiorców wysyłki (fan-out)")
    ax.set_ylabel("AUC")
    ax.set_xticks(d.index)
    ax.set_ylim(0.4, 1.0)
    comma_axis(ax, "y")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "r_fanout.pdf")


def fusion():
    s = pd.read_csv(RES / "r27_fusion_summary.csv", dtype={"rezym": str})
    w = s.pivot(index=["dataset", "rezym"], columns="detector", values="auc")
    syn = [("cascade", "default"), ("legal", "baseline"), ("legal", "legal-easy"), ("legal", "legal-hard"),
           ("legal", "stealth"), ("legal", "stealth+legal-hard")] + [("stealth", k) for k in ("1", "2", "3", "5", "999")]
    real = [(a, b) for a in ("college", "eu_temporal")
            for b in ("blast_det", "stealthy_det", "stealthy_emp", "adaptive_unbounded", "adaptive_bounded")]
    labels = ["symulacja: " + SYN[k] for k in syn] + [f"{DS[a]}: {REG[b]}" for a, b in real]
    assert len(labels) == len(w) == 21
    d = w.loc[syn + real, ["compa", "ctx", "gnn", "fusion_oof", "rank_fusion"]].reset_index(drop=True)
    d["label"] = labels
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
    ax.set_xlabel("AUC fuzji − AUC najlepszego pojedynczego detektora", fontsize=9)
    comma_axis(ax, "x")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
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
    comma_axis(ax, "y")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "r_exposure_threshold.pdf")


if __name__ == "__main__":
    fns = {"fanout": fanout, "fusion": fusion, "exposure": exposure}
    for name in sys.argv[1:] or fns:
        fns[name]()
    print("ok")
