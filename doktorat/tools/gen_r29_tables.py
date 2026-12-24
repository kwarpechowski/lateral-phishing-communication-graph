"""Tabele rozprawy po przebiegu R29 (kolejnosc emp, wariant 1-hop, progi alarmow).

Uruchom z katalogu doktorat/: python tools/gen_r29_tables.py -> tables_a/tab_r29_*.tex, figures/rc_skrytosc_r29.pdf
Zastepuje tabele R28 ataku skrytego, ablacji, opoznienia i alarmow. Tabela poziomu tla (R28) i grafy realne
pozostaja z gen_r28_tables.py. Schemat „emp” w R29 to generator emp2.
"""

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT.parent / "code" / "results", ROOT / "tables_a"
K_LAB = {1: "$1$", 2: "$2$", 3: "$3$", 5: "$5$", 999: r"$\infty$"}
TIMING = (("det", "det"), ("emp2", "emp"))


def num(x, sign=False):
    s = f"{x:+.2f}" if sign else f"{x:.2f}"
    return "$" + s.replace(".", "{,}") + "$"


def write(name, rows):
    (OUT / f"{name}.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")


a = pd.read_csv(RES / "r29_a_summary.csv").set_index(["timing", "K", "split", "detector"])
con = pd.read_csv(RES / "r29_contrasts.csv").set_index(["block", "cell", "contrast"])


# ---- atak skryty na grafie studyjnym: AUC (czulosc@1%) ----
rows = []
for t, tlab in TIMING:
    for K, lab in K_LAB.items():
        cells = [tlab, lab]
        for d in ("compa", "compa_w", "hop1", "hop1_fresh", "tab_ctx", "gnn_temporal"):
            x = a.loc[(t, K, "joint", d)]
            cells.append(f"{num(x.auc)} ({num(x.sens)})")
        cells.append(num(a.loc[(t, K, "joint", "time_only")].auc))
        rows.append(" & ".join(cells) + r" \\")
    if t == "det":
        rows.append(r"\addlinespace")
write("tab_r29_stealth", rows)


# ---- wklad statystyk kaskadowych ponad cechy lokalne: roznica AUC [95% CI] ----
def diff(block, cell, contrast):
    x = con.loc[(block, cell, contrast)]
    return f"{num(x['diff'], True)} [{num(x.lo, True)}; {num(x.hi, True)}]"


rows = []
for t, tlab in TIMING:
    for K, lab in K_LAB.items():
        cell = f"{t}/K={K}"
        rows.append(" & ".join([tlab, lab, diff("A", cell, "tab_ctx-hop1"), diff("A", cell, "hop1_fresh-hop1")])
                    + r" \\")
    if t == "det":
        rows.append(r"\addlinespace")
write("tab_r29_wklad", rows)

# ---- opoznienie przekazania ----
d = pd.read_csv(RES / "r29_dly_summary.csv")
d = d[d.split == "joint"].set_index(["K", "d", "detector"]).increment
rows = []
for K in (2, 3):
    for dl in (1, 3):
        cell = f"d={dl}/K={K}"
        rows.append(" & ".join(
            [f"${K}$", f"${dl}$"]
            + [num(d.loc[(K, dl, x)], True) for x in ("hop1_t", "hop1_fresh_t", "tab_ctx_t")]
            + [diff("dly", cell, "hop1_fresh_t-hop1_t"), diff("dly", cell, "tab_ctx_t-hop1_t")]) + r" \\")
write("tab_r29_dly", rows)

# ---- alarmy na kampanie: 2 x 2 (wejscia x prog) ----
s = pd.read_csv(RES / "r29_inc_summary.csv", dtype={"regime": str}).set_index(
    ["inputs", "calibration", "detector", "regime"])


def fpr(x):
    x *= 1000
    return f"{x:.0f}" if x >= 10 else f"{x:.1f}".replace(".", "{,}")


rows = []
for inp, cal, lab in (("cum", "fixed", "kumulacyjne, stały"), ("cum", "rolling", "kumulacyjne, kroczący"),
                      ("win", "fixed", "okienkowe, stały"), ("win", "rolling", "okienkowe, kroczący")):
    for det, dlab in (("compa", "COMPA"), ("ctx", "kontekst ręczny"), ("gnn", "GNN temporalny"),
                      ("rank_mean", "średnia rang")):
        x = s.loc[(inp, cal, det)]
        rows.append(" & ".join([
            lab if det == "compa" else "", dlab, f"${fpr(x.fpr.min())}$--${fpr(x.fpr.max())}$",
            num(x.loc["default"].share), num(x.loc[["1", "2", "3"]].share.max())]) + r" \\")
    rows.append(r"\addlinespace")
write("tab_r29_incident", rows[:-1])

# ---- rysunek: skrytosc a detektory ----
plt.rcParams.update({"font.size": 11, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
ks = list(K_LAB)
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, (t, tlab) in zip(axes, TIMING):
    for det, col, lab, st in (("compa", "#d62728", "COMPA", "s--"), ("compa_w", "#ff7f0e", "COMPA okienkowa", "v--"),
                              ("hop1", "#9467bd", "cechy lokalne (1-hop)", "D-"),
                              ("tab_ctx", "#2ca02c", "kontekst ręczny", "^:"),
                              ("gnn_temporal", "#1f77b4", "GNN temporalny", "o-"),
                              ("time_only", "#7f7f7f", "numer kubełka", "x:")):
        ax.plot(range(len(ks)), [a.loc[(t, K, "joint", det)].auc for K in ks], st, c=col, label=lab)
    ax.set_xticks(range(len(ks)), ["K=1", "K=2", "K=3", "K=5", "K=∞"])
    ax.set_title(f"harmonogram {tlab}")
axes[0].set_ylabel("AUC (podział rozłączny)")
axes[0].legend(fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(ROOT / "figures" / "rc_skrytosc_r29.pdf", bbox_inches="tight")
