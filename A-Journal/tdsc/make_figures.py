"""Figures of the TDSC version, drawn from committed result files (no new experiments).

Run from the repository root:  code/.venv-r18/bin/python A-Journal/tdsc/make_figures.py
The organization figure replays the study generator for one seed; it trains nothing.
"""
import csv
import math
import os
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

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


def fig_alerts():
    d = pd.read_csv(RES / "r29_inc_summary.csv", dtype={"regime": str})
    dets = [("compa", "volume", GREEN, "^"), ("ctx", "cascade context", GREY, "s"), ("gnn", "GNN", RED, "D"),
            ("rank_mean", "combined score", BLUE, "o")]
    confs = [("cum", "fixed", "cumulative,\nfixed"), ("cum", "rolling", "cumulative,\nrolling"),
             ("win", "fixed", "windowed,\nfixed"), ("win", "rolling", "windowed,\nrolling")]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(WIDE, 2.4), gridspec_kw={"width_ratios": [1.25, 1]})
    ax.axhspan(0.5, 2, color="#dcead9", zorder=0)
    ax.axhline(1, color="black", lw=0.6, ls=":")
    for i, (inp, cal, _lab) in enumerate(confs):
        for j, (det, name, color, marker) in enumerate(dets):
            s = d[(d.inputs == inp) & (d.calibration == cal) & (d.detector == det)]
            assert len(s) == 5
            lo, hi = s.fpr.min() * 1000, s.fpr.max() * 1000
            x = i + 0.18 * (j - 1.5)
            ax.plot([x, x], [lo, hi], color=color, lw=2)
            ax.plot([x, x], [lo, hi], color=color, marker=marker, ms=3.5, ls="none", label=name if i == 0 else None)
            share = s[s.regime == "default"].share.iloc[0]
            stealth = s[s.regime.isin(["1", "2", "3"])].share.max()
            bx.bar(x, share, width=0.16, color=color)
            bx.plot(x, stealth, marker="_", ms=7, mew=1.6, color="black")
    ax.set_yscale("log")
    ax.set_yticks([0.3, 1, 3, 10, 30, 100], ["0.3", "1", "3", "10", "30", "100"])
    ax.set_ylabel("false alarms per 1000")
    ax.set_title("(a) realized rate over five attack regimes", fontsize=8)
    bx.set_title("(b) campaigns noticed", fontsize=8)
    bx.set_ylabel("share of campaigns")
    for a in (ax, bx):
        a.set_xticks(range(len(confs)), [c[2] for c in confs], fontsize=6.5)
    handles, labels = ax.get_legend_handles_labels()
    handles.append(Line2D([], [], color="black", marker="_", ls="none", ms=7, mew=1.6))
    labels.append("stealthy, $K\\leq 3$ (b)")
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(pad=0.3, w_pad=1.5)
    save(fig, "fig_alerts")


def fig_fanout():
    d = pd.read_csv(RES / "r27_fanout_summary.csv")
    d = d[d.split == "joint"]
    fig, ax = plt.subplots(figsize=(COL, 2.0))
    for det, name, color, marker in [("COMPA", "volume", GREEN, "^"), ("temporalny-GNN", "temporal GNN", RED, "D"),
                                     ("reczny-kontekst", "cascade context", GREY, "s"),
                                     ("hopper", "path-based", ORANGE, "v"), ("time_only", "time only", "black", "x")]:
        s = d[d.detector == det].set_index("fanout").auc.loc[[1, 2, 3, 5]]
        ax.plot(["1", "2", "3", "5"], s, color=color, marker=marker, ms=3.2, lw=1, label=name)
    ax.axhline(0.5, color="black", lw=0.6, ls=":")
    ax.set_ylim(0.38, 0.86)
    ax.set_xlabel("recipients per compromised account")
    ax.set_ylabel("AUC (joint split)")
    ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.45, 1.0))
    save(fig, "fig_fanout")


def fig_org():
    """Study organization and one injected default cascade (seed 0 of the generator)."""
    os.environ["R9_WEEKS"] = "3"
    os.environ.setdefault("PYTHONHASHSEED", "0")
    sys.path[:0] = [str(CODE), str(CODE / "experiments")]
    import exp_r28 as R28

    E, _ = R28.study_gen()
    twins, nbr, events, cids = E._simulate("cascade", "default", 0)
    with (RES / "twin_self.csv").open(encoding="utf-8") as f:
        org = {r["twin_id"]: r["org"] for r in csv.DictReader(f)}
    firms = sorted({org[t] for t in twins})
    pos = {}
    for i, firm in enumerate(firms):
        a = 2 * math.pi * i / len(firms) - math.pi / 2
        members = sorted(t for t in twins if org[t] == firm)
        for j, t in enumerate(members):
            b = 2 * math.pi * j / len(members)
            pos[t] = (math.cos(a) + 0.12 * math.cos(b), math.sin(a) + 0.12 * math.sin(b))
    edges = {tuple(sorted((u, v))) for u in nbr for v in nbr[u]}
    assert (len(twins), len(firms), len(edges)) == (150, 19, 556), (len(twins), len(firms), len(edges))
    camp = {}
    for e, c in zip(events, cids):
        if e[3] == 1:
            camp.setdefault(c, []).append(e)
    # the campaign shown: it crosses a firm boundary and is small enough to read
    def key(c):
        ev = camp[c]
        crosses = len({org[v] for _, v, *_ in ev}) > 1
        return (not crosses, abs(len(ev) - 18), str(c))

    ev = sorted(camp[min(camp, key=key)], key=lambda e: e[2])
    first = ev[0][0]
    fig, ax = plt.subplots(figsize=(COL, COL))
    for u, v in edges:
        ax.plot(*zip(pos[u], pos[v]), color=GREY if org[u] == org[v] else BLUE,
                lw=0.25 if org[u] == org[v] else 0.5, alpha=0.35 if org[u] == org[v] else 0.45, zorder=1)
    depth = {first: 0}
    for u, v, *_ in ev:
        d = depth.get(u, 0) + 1
        depth.setdefault(v, d)
        ax.annotate("", xy=pos[v], xytext=pos[u], zorder=3,
                    arrowprops=dict(arrowstyle="->", color=RED if d == 1 else ORANGE, lw=0.8, shrinkA=1, shrinkB=2))
    ax.scatter(*zip(*pos.values()), s=5, color="#444444", zorder=2, linewidths=0)
    ax.scatter(*pos[first], s=80, marker="*", color=RED, zorder=4)
    ax.set_xlim(-1.18, 1.18)
    ax.set_ylim(-1.18, 1.18)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.legend(handles=[Line2D([], [], color=RED, marker="*", ls="none", ms=7, label="first compromised account"),
                       Line2D([], [], color=RED, label="first hop"), Line2D([], [], color=ORANGE, label="later hops"),
                       Line2D([], [], color=BLUE, lw=0.8, label="partnership contact")],
              loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2)
    save(fig, "fig_org")
    print("campaign: sends", len(ev), "firms", len({org[v] for _, v, *_ in ev}))


if __name__ == "__main__":
    fig_leak()
    fig_stealth()
    fig_rhythm()
    fig_artifacts()
    fig_alerts()
    fig_fanout()
    fig_org()
