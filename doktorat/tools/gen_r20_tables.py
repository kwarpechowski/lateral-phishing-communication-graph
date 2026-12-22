"""Tabele dodatku C z przebiegow kontrolnych R20 (code/results, R20_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r20_tables.py -> tables_a/tab_r20_*.tex
"""

from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"


def f(x, d=2):
    if pd.isna(x):
        return "---"
    return "$" + f"{x:.{d}f}".replace(".", "{,}") + "$"


def kl(k):
    return "blast" if int(k) == 999 else f"$K{{=}}{int(k)}$"


def tab_auc():
    s = pd.read_csv(RES / "r20_auc_summary.csv")
    n = pd.read_csv(RES / "r20_split_summary.csv")
    rows = []
    for t in ("det", "emp", "emp2"):
        for _, r in s[s.timing == t].iterrows():
            a = n[(n.timing == t) & (n.K == r.K)].iloc[0]
            rows.append(" & ".join([t, kl(r.K), f(r.time_only), f(r.tab_ctx), f(r.gnn_temporal), f(r.compa),
                                    f(r.compa_w), f(a.att_test, 0)]) + " \\\\")
        rows.append("\\addlinespace")
    h = pd.read_csv(RES / "r20_hier_summary.csv").set_index("model")
    rows.append(" & ".join(["hierarchia", "---", f(h.loc["time_only", "auc"]), f(h.loc["tab_ctx", "auc"]),
                            f(h.loc["gnn_temporal", "auc"]), f(h.loc["compa", "auc"]), "---", "---"]) + " \\\\")
    (OUT / "tab_r20_auc.tex").write_text("\n".join(rows), encoding="utf-8")


def tab_hier():
    h = pd.read_csv(RES / "r20_hier_full.csv")
    names = {"time_only": "czas (kontrola)", "tab_ctx": "kontekst ręczny", "tab_1hop": "1-hop",
             "gnn_static": "GNN statyczny", "gnn_temporal": "GNN temporalny", "compa": "COMPA"}
    rows = []
    for m, nm in names.items():
        c = [nm]
        for k in ("victim", "cascade", "joint"):
            r = h[(h.split == k) & (h.model == m)].iloc[0]
            c += [f(r.auc), f(r.recall_fpr1)]
        rows.append(" & ".join(c) + " \\\\")
    (OUT / "tab_r20_hier.tex").write_text("\n".join(rows), encoding="utf-8")


if __name__ == "__main__":
    tab_auc()
    tab_hier()
    print("ok: tables_a/tab_r20_auc.tex, tab_r20_hier.tex")
