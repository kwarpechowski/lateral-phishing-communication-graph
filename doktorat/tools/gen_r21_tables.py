"""Tabele dodatku C z przebiegow R21 (code/results/r21_*.csv, R21_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r21_tables.py -> tables_a/tab_r21_*.tex
"""

from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"


def f(x, d=2):
    if pd.isna(x):
        return "---"
    return "$" + f"{x:.{d}f}".replace(".", "{,}") + "$"


S = pd.read_csv(RES / "r21_auc_summary.csv").pivot_table(
    index=["block", "timing", "K", "split", "window"], columns="model", values="auc")
G = pd.read_csv(RES / "r21_diag_summary.csv").set_index(["block", "timing", "K", "split", "window"])
NAMES = {"det": "det", "emp": "emp", "emp2": "emp2", "det_nowrap": "det (bez zawijania)",
         "det_d3": "opóźnienie 3", "det_d6": "opóźnienie 6"}


def tab_ablate():
    rows = []
    for t in ("det", "emp", "emp2"):
        for K in (1, 2, 3, 5):
            k = ("A", t, K, "joint", 2)
            r, g = S.loc[k], G.loc[k]
            rows.append(" & ".join([NAMES[t], f"$K{{=}}{K}$", f(r.time_only), f(r.tab_ctx), f(r.ctx_nofresh),
                                    f(r.ctx_nowave), f(r.fresh_bit), f(g.fresh_att), f(g.fresh_ben)]) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r21_ablate.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")


def tab_delay():
    rows = []
    for blk, t, W in (("B", "det_nowrap", 2), ("B", "det_d3", 2), ("B", "det_d6", 2), ("C", "det_d6", 6)):
        for K in ((1, 2, 3) if blk == "B" else (2, 3)):
            k = (blk, t, K, "joint", W)
            r, g = S.loc[k], G.loc[k]
            nm = NAMES[t] + (", okno $6$" if blk == "C" else "")
            rows.append(" & ".join([nm, f"$K{{=}}{K}$", f(r.time_only), f(r.tab_ctx), f(r.fresh_bit), f(r.compa),
                                    f(r.compa_w), f(r.gnn_temporal), f(g.fresh_att), f(g.fresh_ben),
                                    f(g.n_attack, 0)]) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r21_delay.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")


if __name__ == "__main__":
    tab_ablate()
    tab_delay()
    print("ok: tables_a/tab_r21_ablate.tex, tab_r21_delay.tex")
