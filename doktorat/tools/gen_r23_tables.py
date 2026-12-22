"""Tabela dodatku C z przebiegow R23 (code/results/r23_increments.csv, r23_summary.csv, R23_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r23_tables.py -> tables_a/tab_r23.tex
"""

from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"


def f(x, d=2, sign=False):
    if pd.isna(x):
        return "---"
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return "$" + s.replace(".", "{,}") + "$"


def main():
    inc = pd.read_csv(RES / "r23_increments.csv")
    inc = inc[inc.t0mode == "orig"].set_index(["delay", "window", "K", "contrast"]).estimate
    s = pd.read_csv(RES / "r23_summary.csv")
    s = s[s.t0mode == "orig"].set_index(["delay", "window", "K"])
    rows = []
    for d in (1, 3, 6):
        for W in (2, 8):
            for K in (2, 3):
                c = [f"${d}$", f"${W}$", f"$K{{=}}{K}$", f(s.loc[(d, W, K)].time_only)]
                c += [f(inc[(d, W, K, m)], sign=True) for m in
                      ("ctx_t-time_only", "fresh_t-time_only", "compa_w_t-time_only", "hop1_t-time_only", "ctx_t-compa_w_t")]
                rows.append(" & ".join(c) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r23.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")


if __name__ == "__main__":
    main()
    print("ok: tables_a/tab_r23.tex")
