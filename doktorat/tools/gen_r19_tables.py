"""Tabele dodatku C z przebiegow kontrolnych R19 (code/results, R19_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r19_tables.py -> tables_a/tab_r19_*.tex
Wszystkie liczby pochodza z plikow wynikow; nic nie jest przepisywane recznie.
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


def tab_b():
    s = pd.read_csv(RES / "r19_B_auc_summary.csv")
    rows = []
    for t in ("det", "emp", "emp2"):
        for _, r in s[s.timing == t].iterrows():
            rows.append(" & ".join([t, kl(r.K), f(r.compa), f(r.compa_w), f(r.tab_ctx), f(r.gnn_temporal), f(r.time_only)]) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r19_b.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")


def tab_c():
    s = pd.read_csv(RES / "r19_C_auc_summary.csv")
    h = pd.read_csv(RES / "r19_C_hier_summary.csv").set_index("split")
    rows = [" & ".join(["hierarchia detektorów", "---"]
                       + [f"{f(h.loc['victim', m])} / {f(h.loc['cascade', m])}" for m in ("time_only", "tab_ctx", "gnn_temporal", "compa")]) + " \\\\",
            "\\addlinespace"]
    for t in ("det", "emp"):
        for K in (1, 2, 3):
            v = s[(s.split == "victim") & (s.timing == t) & (s.K == K)].iloc[0]
            c = s[(s.split == "cascade") & (s.timing == t) & (s.K == K)].iloc[0]
            rows.append(" & ".join([f"skryty {t}", kl(K)]
                                   + [f"{f(v[m])} / {f(c[m])}" for m in ("time_only", "tab_ctx", "gnn_temporal", "compa")]) + " \\\\")
    (OUT / "tab_r19_c.tex").write_text("\n".join(rows), encoding="utf-8")


def tab_d():
    s = pd.read_csv(RES / "r19_D_summary.csv")
    names = {"marginal": "marginalny", "hr_preserving": "zachowujący (h, r)", "path_preserving": "zachowujący ścieżki"}
    rows = []
    for fab, lab in names.items():
        x = s[s.fabricator == fab].set_index("feature")
        rows.append(" & ".join([lab] + [f(x.loc[c, "auc"]) for c in ("common_neighbors", "multi_rel_support", "degree_sum", "combined")]
                               + [f(x.loc["common_neighbors", "sens_fpr1"], 3), f(x.loc["common_neighbors", "sens_fpr1_exp"], 3)]) + " \\\\")
    (OUT / "tab_r19_d.tex").write_text("\n".join(rows), encoding="utf-8")


def tab_e():
    s = pd.read_csv(RES / "r19_enron_channels.csv")
    g = lambda mode, metric, ch: s[(s["mode"] == mode) & (s.metric == metric) & (s.channel == ch)]["mean"].iloc[0]  # noqa: E731
    rows = []
    for ch, lab in (("all", "wszystkie ataki"), ("takeover", "przejęcia"), ("offgraph", "spoza kontaktów nadawcy")):
        rows.append(" & ".join([lab, f(g("split", "temporal_auc", ch)), f(g("split", "temporal_r1_exp", ch), 3),
                                f(g("split", "full_auc", ch)), f(g("split", "full_r1_exp", ch), 3)]) + " \\\\")
    (OUT / "tab_r19_e.tex").write_text("\n".join(rows), encoding="utf-8")


if __name__ == "__main__":
    for fn in (tab_b, tab_c, tab_d, tab_e):
        fn()
    print("ok: tables_a/tab_r19_*.tex")
