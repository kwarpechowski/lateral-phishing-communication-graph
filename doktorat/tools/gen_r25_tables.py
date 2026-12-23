"""Tabele rozprawy z przebiegu R25 (code/results/r25_*.csv, R25_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r25_tables.py -> tables_a/tab_r25_*.tex
"""

from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"
REGIMES = [("default", "kaskada domyślna"), ("1", "skryty $K{=}1$"), ("2", "skryty $K{=}2$"),
           ("3", "skryty $K{=}3$"), ("999", "skryty blast")]
CELLS = [("victim_week", "ofiary, cały tydzień"), ("victim_test", "ofiary, tylko test"),
         ("joint_test", "rozłączny")]
DETS = ["compa", "ctx", "gnn", "rank_mean", "time_only"]


def f(x, d=2):
    return "$" + f"{x:.{d}f}".replace(".", "{,}") + "$"


def write(name, rows):
    (OUT / f"{name}.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")


inc = pd.read_csv(RES / "r25_incident_summary.csv", dtype={"regime": str}).set_index(
    ["cell", "regime", "detector", "budget"])


def share(cell, rz, det, b):
    return f(inc.loc[(cell, rz, det, b), "share"])


write("tab_r25_incident", [
    " & ".join([lab] + [share("joint_test", rz, d, 1) for d in DETS]
               + [f(inc.loc[("joint_test", rz, "compa", 1), "campaigns"], 1)]) + r" \\"
    for rz, lab in REGIMES])

rows = []
for rz, lab in REGIMES:
    for i, (cell, clab) in enumerate(CELLS):
        rows.append(" & ".join([lab if i == 0 else "", clab]
                               + [share(cell, rz, d, b) for b in (1, 10) for d in DETS[:4]]
                               + [f(inc.loc[(cell, rz, "compa", 1), "campaigns"], 1)]) + r" \\")
    if rz != REGIMES[-1][0]:
        rows.append(r"\addlinespace")
write("tab_r25_cells", rows)

PANEL = ["COMPA", "hopper", "reczny-kontekst", "temporalny-GNN", "time_only"]


def panel(block, key, values, labels, name):
    s = pd.read_csv(RES / f"r25_{block}_summary.csv").set_index(["split", key, "detector"])
    write(name, [" & ".join([lab] + [f(s.loc[("joint", v, d), "auc"]) for d in PANEL]
                            + [f(s.loc[("victim", v, "temporalny-GNN"), "auc"])]) + r" \\"
                 for v, lab in zip(values, labels)])


panel("C", "fanout", [1, 2, 3, 5], ["$1$ (pojedynczy odbiorca)", "$2$", "$3$", "$5$"], "tab_r25_fanout")
panel("B", "noise", [0.0, 0.05, 0.1, 0.2], [r"$0\%$", r"$5\%$", r"$10\%$", r"$20\%$"], "tab_r25_noise")

s = pd.read_csv(RES / "r25_D_summary.csv").set_index(["split", "scale", "detector"])
D = ["gnn_temporal", "tab_ctx", "compa", "time_only"]
write("tab_r25_org", [
    " & ".join([lab] + [f(s.loc[("joint", v, d), "auc"]) for d in D]
               + [f(s.loc[("joint", v, d), "sens"], 3) for d in D[:3]]) + r" \\"
    for v, lab in ((0, "$19$"), (240, "$30$"), (1600, "$200$"))])
