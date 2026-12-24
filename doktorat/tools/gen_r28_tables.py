"""Tabele rozprawy po przebiegu R28 (stale tlo, przekazanie po otrzymaniu, prog z przeszlego ruchu).

Uruchom z katalogu doktorat/: python tools/gen_r28_tables.py -> tables_a/tab_r28_*.tex
Wiersze blast i adaptacyjne grafow realnych pozostaja z R24/R27 (R28 ich nie przeliczal).
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_r24_tables as G  # noqa: E402

RES, OUT, f = G.RES, G.OUT, G.f
K_LAB = {1: "$1$", 2: "$2$", 3: "$3$", 5: "$5$", 999: r"$\infty$"}


def write(name, rows):
    (OUT / f"{name}.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")


a = pd.read_csv(RES / "r28_a_summary.csv").set_index(["level", "timing", "K", "split", "detector"])


def c(t, K, det, split="joint", level=60):
    return a.loc[(level, t, K, split, det)]


# ---- atak skryty na grafie studyjnym ----
rows = []
for t in ("det", "emp"):
    for K, lab in K_LAB.items():
        cells = [t, lab]
        cells += [f"{f(c(t, K, d).auc)} ({f(c(t, K, d).sens)})" for d in ("compa", "compa_w", "tab_ctx", "gnn_temporal")]
        cells += [f(c(t, K, "time_only").auc), f(c(t, K, "gnn_temporal", "victim").auc)]
        rows.append(" & ".join(cells) + r" \\")
    if t == "det":
        rows.append(r"\addlinespace")
write("tab_r28_stealth", rows)

# ---- ablacja ----
write("tab_r28_abl", [
    " & ".join([lab] + [f(c("det", K, d).auc) for K in (1, 2, 3)]) + r" \\"
    for d, lab in (("tab_ctx", "pełny kontekst"), ("ctx_nofresh", "bez świeżości"),
                   ("ctx_nowave", "bez burstu i~propagacji"), ("fresh_bit", "sam bit świeżości"),
                   ("time_only", "numer kubełka (kontrola)"))])

# ---- poziom tla ----
write("tab_r28_dens", [
    " & ".join([lab] + [f(c("det", K, d, level=lv).auc) for K in (2, 3) for lv in (20, 60)]) + r" \\"
    for d, lab in (("compa", "COMPA"), ("compa_w", "COMPA okienkowa"), ("tab_ctx", "kontekst ręczny"),
                   ("gnn_temporal", "GNN temporalny"), ("time_only", "numer kubełka"))])

# ---- opoznienie: przyrost ponad polozenie ataku ----
d = pd.read_csv(RES / "r28_dly_summary.csv")
d = d[d.split == "joint"].set_index(["K", "d", "W", "detector"]).increment


def inc(x):
    return "$" + f"{x:+.2f}".replace("+0.", "+0{,}").replace("-0.", "-0{,}") + "$"


write("tab_r28_dly", [
    " & ".join([f"${K}$", f"${dl}$", f"${W}$"] + [inc(d.loc[(K, dl, W, x)]) for x in
                                                 ("tab_ctx_t", "fresh_t", "compa_w_t")]) + r" \\"
    for K in (2, 3) for dl in (1, 3, 6) for W in (2, 8)])

# ---- alarmy na kampanie, prog z przeszlego ruchu ----
s = pd.read_csv(RES / "r28_inc_summary.csv", dtype={"regime": str}).set_index(["regime", "detector"])


def camp(r, det):
    x = s.loc[(r, det)]
    fp = x.fpr * 1000
    fp = f"{fp:.0f}" if fp >= 1 else f"{fp:.1f}".replace(".", "{,}")
    return f"{f(x.share)} ({fp})"


write("tab_r28_incident", [
    " & ".join([lab] + [camp(r, x) for x in ("compa", "ctx", "gnn", "rank_mean", "time_only")]) + r" \\"
    for r, lab in (("default", "kaskada domyślna"), ("1", "skryty $K{=}1$"), ("2", "skryty $K{=}2$"),
                   ("3", "skryty $K{=}3$"), ("999", r"skryty $K{=}\infty$"))])

# ---- grafy realne: wiersze skryte z R28, reszta z R27 (Enron, GNN) i R24 (SNAP, tablicowe) ----
r24, r27 = G.per, pd.read_csv(RES / "r27_real_perseed.csv")
old = pd.concat([r27, r24[(r24.dataset != "enron") & (r24.detector != "gnn_temporal")]], ignore_index=True)
parts = [p for p in sorted((RES / "r28_parts").glob("*.csv"))
         if p.stem.startswith(("tab_", "gnn_")) and not p.stem.endswith("seed99")]
new = pd.concat([pd.read_csv(p) for p in parts], ignore_index=True)
new = new[new.order.fillna("random") == "random"].assign(order="random")
G.per = pd.concat([old[~old.rezym.isin(["stealthy_det", "stealthy_emp"])], new], ignore_index=True)
G.tab_main(["enron"], "tab_r28_enron.tex")
G.tab_main(["college", "eu_temporal"], "tab_r28_snap.tex")

# ---- rysunek: skrytosc a detektory (emp) ----
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 11, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
ks = [1, 2, 3, 5, 999]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, t in zip(axes, ("det", "emp")):
    for det, col, lab, st in (("compa", "#d62728", "COMPA", "s--"), ("compa_w", "#ff7f0e", "COMPA okienkowa", "v--"),
                              ("tab_ctx", "#2ca02c", "kontekst ręczny", "^:"),
                              ("gnn_temporal", "#1f77b4", "GNN temporalny", "o-"),
                              ("time_only", "#7f7f7f", "numer kubełka", "x:")):
        ax.plot(range(len(ks)), [c(t, K, det).auc for K in ks], st, c=col, label=lab)
    ax.set_xticks(range(len(ks)), ["K=1", "K=2", "K=3", "K=5", "K=∞"])
    ax.set_title(f"harmonogram {t}")
axes[0].set_ylabel("AUC (podział rozłączny)")
axes[0].legend(fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(OUT.parent / "figures" / "rc_skrytosc_r28.pdf", bbox_inches="tight")
