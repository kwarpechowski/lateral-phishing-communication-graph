"""Tabele rozprawy z przebiegu R24 (code/results/r24_*.csv, R24_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r24_tables.py -> tables_a/tab_r24_*.tex
"""

from pathlib import Path

import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"

GRAPHS = {"enron": "Enron", "college": r"\texttt{CollegeMsg}", "eu_temporal": r"\texttt{Eu-core}"}
REGIMES = {"blast_det": "blast", "stealthy_det": "skryty det", "stealthy_emp": "skryty emp",
           "adaptive_unbounded": "adapt.\\ nieogran.", "adaptive_bounded": "adapt.\\ $\\le 7$~d"}
FUSION = [
    ("cascade", "default", "kaskada domyślna", "det"),
    ("legal", "baseline", "moduł fal, bez fal legalnych", "det"),
    ("legal", "legal-easy", "fale legalne łagodne", "det"),
    ("legal", "legal-hard", "fale legalne trudne", "det"),
    ("legal", "stealth", "skryty $K{=}2$ (moduł fal), bez fal legalnych", "det"),
    ("legal", "stealth+legal-hard", "skryty $K{=}2$ + fale legalne trudne", "det"),
    ("stealth", "1", "skryty $K{=}1$", "emp"),
    ("stealth", "2", "skryty $K{=}2$", "emp"),
    ("stealth", "3", "skryty $K{=}3$", "emp"),
    ("stealth", "5", "skryty $K{=}5$", "emp"),
    ("stealth", "999", "kaskada masowa (blast)", "emp"),
]
SNAP_FUSION = [("blast_det", "kaskada masowa", "det"), ("stealthy_det", "skryty", "det"),
               ("stealthy_emp", "skryty", "emp"), ("adaptive_unbounded", "adapt. nieogran.", "emp"),
               ("adaptive_bounded", "adapt. ograniczony", "emp")]


def f(x, d=2):
    if pd.isna(x):
        return "---"
    s = f"{x:.{d}f}"
    if s.startswith("-"):
        return "$-" + s[1:].replace(".", "{,}") + "$"
    return "$" + s.replace(".", "{,}") + "$"


per = pd.read_csv(RES / "r24_perseed.csv")


def sel(ds, rz, det, order="random", variant="base", split="joint"):
    q = per[(per.dataset == ds) & (per.rezym == rz) & (per.detector == det) & (per.order == order)
            & (per.variant == variant) & (per.split == split)]
    return q.set_index("seed")


def auc(*a, **k):
    q = sel(*a, **k)
    return q.auc.mean() if len(q) else float("nan")


def cell(ds, rz, det, **k):
    q = sel(ds, rz, det, **k)
    if not len(q):
        return "---"
    return f"{f(q.auc.mean())} ({f(q.sens.mean())})"


def regimes(ds):
    return [r for r in REGIMES if len(sel(ds, r, "compa"))]


def write(name, rows):
    (OUT / name).write_text("\n".join(rows), encoding="utf-8")


def tab_main(graphs, name):
    rows = []
    for ds in graphs:
        if len(graphs) > 1:
            rows.append(r"\multicolumn{7}{@{}l}{\emph{" + GRAPHS[ds] + r"}} \\")
        for r in regimes(ds):
            rows.append(" & ".join([
                REGIMES[r], f(auc(ds, r, "time_only", split="victim")), f(auc(ds, r, "time_only")),
                cell(ds, r, "compa"), cell(ds, r, "compa_w"), cell(ds, r, "tab_ctx", variant="strict"),
                cell(ds, r, "gnn_temporal")]) + r" \\")
        rows.append(r"\addlinespace")
    write(name, rows[:-1])


def tab_2x2():
    rows = []
    cells = [("appended", "victim"), ("random", "victim"), ("appended", "joint"), ("random", "joint")]
    for ds in GRAPHS:
        rows.append(r"\multicolumn{11}{@{}l}{\emph{" + GRAPHS[ds] + r"}} \\")
        for r in regimes(ds):
            row = [REGIMES[r]]
            for det in ("compa", "tab_ctx"):
                row += [f(auc(ds, r, det, order=o, split=s)) for o, s in cells]
            row += [f(auc(ds, r, "gnn_temporal", split=s)) for s in ("victim", "joint")]
            rows.append(" & ".join(row) + r" \\")
        rows.append(r"\addlinespace")
    write("tab_r24_2x2.tex", rows[:-1])


def tab_ctrl():
    diag = pd.read_csv(RES / "r24_diag.csv")

    def d(ds, r, col, variant="base"):
        q = diag[(diag.dataset == ds) & (diag.rezym == r) & (diag.order == "random") & (diag.variant == variant)]
        return q[col].iloc[0]

    rows = []
    for ds in GRAPHS:
        rows.append(r"\multicolumn{10}{@{}l}{\emph{" + GRAPHS[ds] + r"}} \\")
        for r in regimes(ds):
            t = auc(ds, r, "time_only")
            rows.append(" & ".join([
                REGIMES[r], f(auc(ds, r, "tab_ctx")), f(auc(ds, r, "tab_1hop", variant="strict")),
                f(auc(ds, r, "compa", variant="active")), f(auc(ds, r, "tab_ctx", variant="active")),
                f(auc(ds, r, "compa_w_t") - t), f(auc(ds, r, "tab_ctx_t") - t), f(d(ds, r, "probe")),
                f(d(ds, r, "inactive_share")), f(sel(ds, r, "compa").att_test.mean(), 0)]) + r" \\")
        rows.append(r"\addlinespace")
    write("tab_r24_ctrl.tex", rows[:-1])


fus = pd.read_csv(RES / "r24_fusion_perseed.csv")
fus["rezym"] = fus.rezym.astype(str)


def fusion_stats(ds, rz):
    """Średnie AUC i werdykty (dolna granica 95% CI roznicy najlepszy - fuzja <= 0), jak w r24_analyze."""
    w = fus[(fus.dataset == ds) & (fus.rezym == rz)].pivot(index="seed", columns="detector", values="auc")
    assert len(w) >= 10, (ds, rz)
    m = w.mean()
    best = m[["compa", "ctx", "gnn"]].idxmax()
    ok = {}
    for col in ("fusion_oof", "rank_fusion"):
        x = (w[best] - w[col]).values
        boot = np.random.default_rng(24).choice(x, (5000, len(x))).mean(axis=1)
        ok[col] = np.quantile(boot, 0.025) <= 0
    return m, ok


def tab_fusion():
    rows = [r"\multicolumn{9}{@{}l}{\emph{graf studyjny (20 ziaren)}} \\"]
    count = {"fusion_oof": 0, "rank_fusion": 0}

    def row(ds, rz, label, timing):
        m, ok = fusion_stats(ds, rz)
        for k in count:
            count[k] += int(ok[k])
        v = ["tak" if ok[k] else r"\textbf{nie}" for k in ("fusion_oof", "rank_fusion")]
        return " & ".join([label, timing] + [f(m[c]) for c in ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion")]
                          + v) + r" \\"

    for ds, rz, label, timing in FUSION:
        rows.append(row(ds, rz, label, timing))
    rows += [r"\midrule", r"\multicolumn{9}{@{}l}{\emph{grafy SNAP (10 ziaren)}} \\"]
    for ds in ("college", "eu_temporal"):
        for rz, label, timing in SNAP_FUSION:
            rows.append(row(ds, rz, f"{GRAPHS[ds]} {label}", timing))
    write("tab_r24_fusion.tex", rows)
    print("fuzja:", count, "z 21")
    assert count["fusion_oof"] == 16


if __name__ == "__main__":
    tab_main(["enron"], "tab_r24_enron.tex")
    tab_main(["college", "eu_temporal"], "tab_r24_snap.tex")
    tab_2x2()
    tab_ctrl()
    tab_fusion()
