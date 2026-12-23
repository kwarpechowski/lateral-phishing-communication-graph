"""Polskojęzyczne wersje rysunków kaskadowych artykułu A (rozdział 5 i dodatek C rozprawy).
Te same dane i ten sam wybór wierszy co code/analysis/plot_cascade.py, ale z polskimi opisami
i przecinkiem dziesiętnym. Uruchomienie z katalogu repozytorium:
    python doktorat/figures/gen_figures_dodatek_c.py
Wejście: wyłącznie pliki code/results/*.csv. Wyjście: doktorat/figures/rc_*.pdf."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "code" / "results"
OUT = ROOT / "doktorat" / "figures"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.formatter.use_locale": False, "pdf.fonttype": 42})

C_1HOP, C_STAT, C_CTX, C_TEMP, C_SHUF, C_VOL = ("#999999", "#7aa6c2", "#2ca02c", "#1f77b4",
                                                "#d62728", "#ff7f0e")


def pl(v, nd=2):
    return f"{v:.{nd}f}".replace(".", ",")


def comma_axis(ax, axis="y", nd=1):
    # nd = najwięcej miejsc po przecinku; końcowe zera są obcinane, więc gęste podziałki
    # (np. co 0,05) nie dają powtórzonych etykiet
    def f(v, _):
        t = f"{v:.{max(nd, 3)}f}".rstrip("0").rstrip(".")
        return t.replace(".", ",")
    fmt = FuncFormatter(f)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def bars(ax, vals, colors, labels, nd, off):
    ax.bar(range(len(vals)), vals, color=colors)
    for i, v in enumerate(vals):
        ax.text(i, v + off, pl(v, nd), ha="center", fontsize=8)
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(labels, fontsize=8)


def detektory():
    d = pd.read_csv(RES / "exp_cascade_weeks3.csv").set_index("model")
    # GNN: poprawione cechy wezlow (R27); kontroli tasowania z nowymi cechami nie liczono
    g = pd.read_csv(RES / "r27_hier_summary.csv").set_index(["split", "detector"])
    for m in ("gnn_static", "gnn_temporal"):
        d.loc[m, ["auc", "recall_fpr1"]] = g.loc[("victim", m), ["auc", "sens"]].values
    order = ["tab_1hop", "gnn_static", "tab_ctx", "gnn_temporal"]
    labels = ["1-hop\n(tabelaryczny)", "GNN\nstatyczny", "kontekst\nręczny", "GNN\ntemporalny"]
    colors = [C_1HOP, C_STAT, C_CTX, C_TEMP]
    d = d.loc[order]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    bars(a1, d["auc"], colors, labels, 2, 0.008)
    a1.axhline(0.5, ls=":", c="grey", lw=0.8)
    a1.set_ylim(0.45, 0.95); a1.set_ylabel("AUC"); a1.set_title("AUC (ranking)")
    bars(a2, d["recall_fpr1"], colors, labels, 3, 0.002)
    a2.set_ylabel("czułość przy FPR 1%"); a2.set_title("Czułość przy FPR 1% (punkt pracy)")
    comma_axis(a1, nd=1); comma_axis(a2, nd=2)
    fig.tight_layout(); fig.savefig(OUT / "rc_detektory.pdf"); plt.close(fig)


def skala():
    pts = [(19, "exp_cascade_org_weeks3.csv"), (30, "exp_cascade_scale240_org_weeks3.csv"),
           (200, "exp_cascade_scale1600_org_weeks3.csv")]
    series = {"gnn_temporal": ("GNN temporalny", C_TEMP, "o-"),
              "tab_ctx": ("kontekst ręczny", C_CTX, "s--"),
              "compa": ("wolumetryczny", C_VOL, "^:")}
    orgs = [o for o, _ in pts]
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    for m, (lab, c, st) in series.items():
        ys = [pd.read_csv(RES / f).set_index("model").loc[m, "recall_fpr1"] for _, f in pts]
        ax.plot(orgs, ys, st, c=c, label=lab)
        dy = -0.022 if m == "gnn_temporal" else 0.008
        for o, y in zip(orgs, ys):
            ax.text(o * 1.04, y + dy, pl(y, 3), ha="left", fontsize=8, color=c)
    ax.set_xscale("log"); ax.set_xticks(orgs); ax.set_xticklabels([str(o) for o in orgs])
    ax.minorticks_off()
    ax.set_xlabel("liczba organizacji (podział indukcyjny)")
    ax.set_ylabel("czułość przy FPR 1% (nowe organizacje)")
    ax.set_ylim(0, 0.40); ax.set_xlim(16, 280); comma_axis(ax, nd=2)
    ax.legend(fontsize=8, loc="upper center", ncol=3, frameon=False); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUT / "rc_skala.pdf"); plt.close(fig)


def snap():
    # ten sam wybór co blok SNAP tab. C.3: blast z iniekcją deterministyczną, skryty z odstępami emp
    df = pd.read_csv(RES / "exp_cascade_realgraphs.csv")
    sel = [("blast", "det", "naiwny blast"), ("stealthy", "emp", "atakujący skryty (emp)")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    w = 0.27
    ser = [("compa", "wolumetryczny", C_VOL), ("tab_ctx", "kontekst ręczny", C_CTX),
           ("gnn_temporal", "GNN temporalny", C_TEMP)]
    for ax, ds in zip(axes, ["email-Eu-core", "CollegeMsg"]):
        d = df[df.dataset == ds]
        for j, (m, lab, c) in enumerate(ser):
            vals = [float(d[(d.model == m) & (d.regime == r) & (d.timing == t)]["auc"].iloc[0])
                    for r, t, _ in sel]
            xs = np.arange(2) + (j - 1) * w
            ax.bar(xs, vals, w, color=c, label=lab)
            for x, v in zip(xs, vals):
                ax.text(x, v + 0.01, pl(v), ha="center", fontsize=7)
        ax.axhline(0.5, ls=":", c="grey", lw=0.7)
        ax.set_xticks(range(2)); ax.set_xticklabels([t for _, _, t in sel])
        ax.set_title(ds, fontsize=10); ax.set_ylim(0.45, 1.0)
    axes[0].set_ylabel("AUC"); comma_axis(axes[0], nd=1)
    axes[0].legend(fontsize=8, loc="upper right")
    fig.tight_layout(); fig.savefig(OUT / "rc_snap.pdf"); plt.close(fig)


def enron():
    # blok (a) tab. C.3: Enron, rzadkie tło matched-core (exp_cascade_realtime_enron.csv)
    df = pd.read_csv(RES / "exp_cascade_realtime_enron.csv")
    order = ["tab_1hop", "tab_ctx", "compa", "gnn_temporal", "gnn_temporal_fullperm"]
    labels = ["1-hop", "kontekst\nręczny", "wolumetr.", "GNN\ntemporalny", "permutacja\nczasu"]
    colors = [C_1HOP, C_CTX, C_VOL, C_TEMP, C_SHUF]
    sel = [("blast", "det", "naiwny blast"), ("stealthy", "det", "skryty (det)"),
           ("stealthy", "emp", "skryty (emp)")]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, (r, t, tit) in zip(axes, sel):
        d = df[(df.regime == r) & (df.timing == t)].set_index("detector").loc[order]
        bars(ax, d["auc"], colors, labels, 2, 0.008)
        ax.axhline(0.5, ls=":", c="grey", lw=0.8); ax.set_ylim(0.45, 1.05); ax.set_title(tit)
    axes[0].set_ylabel("AUC"); comma_axis(axes[0], nd=1)
    fig.tight_layout(); fig.savefig(OUT / "rc_enron.pdf"); plt.close(fig)


def fpr():
    df = pd.read_csv(RES / "exp_cascade_fpr.csv")
    sty = {"compa": ("s--", C_VOL, "wolumetryczny"), "tab_ctx": ("^:", C_CTX, "kontekst ręczny"),
           "gnn_temporal": ("o-", C_TEMP, "GNN temporalny")}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    for ax, reg, t in zip(axes, ["blast", "stealthy"], ["naiwny blast", "atak skryty"]):
        d = df[df.regime == reg]
        for m, (st, c, lab) in sty.items():
            dd = d[d.model == m].sort_values("fpr")
            ax.plot(dd["fpr"], dd["recall"], st, c=c, label=lab)
        ax.set_xscale("log"); ax.set_xlabel("FPR (skala logarytmiczna)")
        ax.set_xticks([0.001, 0.005, 0.01, 0.05])
        ax.set_xticklabels(["0,1%", "0,5%", "1%", "5%"]); ax.minorticks_off()
        ax.set_title(t, fontsize=10); ax.grid(alpha=0.3)
    axes[0].set_ylabel("czułość"); comma_axis(axes[0], nd=1)
    axes[0].legend(fontsize=8, loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "rc_fpr.pdf"); plt.close(fig)


def skrytosc():
    df = pd.read_csv(RES / "exp_cascade_stealth_weeks3.csv")
    df = df[df.timing == "emp"].copy()
    # R27: GNN przy kazdym K i wszystkie detektory w blascie (nowy start kaskad), podzial po ofiarach
    r = pd.read_csv(RES / "r27_stealth_summary.csv")
    r = r[(r.timing == "emp") & (r.split == "victim")]
    for _, x in r.iterrows():
        sel = (df.K == x.K) & (df.model == x.detector)
        df.loc[sel, ["auc", "recall_fpr1"]] = [x.auc, x.sens]
    order = [1, 2, 3, 5, 999]
    xlab = ["K=1", "K=2", "K=3", "K=5", "blast"]
    xs = list(range(len(order)))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.6))
    for m, c, lab, st in [("compa", C_VOL, "wolumetryczny (dla każdego konta)", "s--"),
                          ("tab_ctx", C_CTX, "kontekst ręczny", "^:"),
                          ("gnn_temporal", C_TEMP, "GNN temporalny", "o-")]:
        for ax, col in [(a1, "auc"), (a2, "recall_fpr1")]:
            ys = [float(df[(df.K == k) & (df.model == m)][col].iloc[0]) for k in order]
            ax.plot(xs, ys, st, c=c, label=lab)
    for ax, t, base in [(a1, "AUC", 0.5), (a2, "czułość przy FPR 1%", 0.0)]:
        ax.axhline(base, ls=":", c="grey", lw=0.7)
        ax.set_xticks(xs); ax.set_xticklabels(xlab, fontsize=9)
        ax.set_xlabel("← bardziej skryty        naiwny blast →", fontsize=8)
        ax.set_title(t); ax.set_ylabel(t)
    comma_axis(a1, nd=1); comma_axis(a2, nd=2)
    a1.legend(fontsize=8, loc="lower right")
    fig.tight_layout(); fig.savefig(OUT / "rc_skrytosc.pdf"); plt.close(fig)


if __name__ == "__main__":
    for f in (detektory, skala, snap, enron, fpr, skrytosc):
        f()
        print("[rys]", f.__name__)
