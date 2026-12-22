"""Tabela dodatku C z przebiegow R22 (code/results/r22_summary.csv, R22_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r22_tables.py -> tables_a/tab_r22.tex
"""

from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"


def f(x, d=2):
    if pd.isna(x):
        return "---"
    return "$" + f"{x:.{d}f}".replace(".", "{,}") + "$"


def main():
    s = pd.read_csv(RES / "r22_summary.csv").set_index(["t0mode", "delay", "window", "K"])
    rows = []
    for mode, ds in (("orig", (1, 3, 4, 6)), ("fit", (3, 4, 6))):
        for d in ds:
            for K in (2, 3):
                base = s.loc[(mode, d, 2, K)]
                c = [mode, f"${d}$", f"$K{{=}}{K}$", f(base.time_only)]
                c += [f(s.loc[(mode, d, W, K)].tab_ctx) for W in (2, 3, 4, 6, 8)]
                c += [f(base.fresh_ben), f(s.loc[(mode, d, 8, K)].fresh_ben), f(base.n_attack, 0)]
                rows.append(" & ".join(c) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r22.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")


if __name__ == "__main__":
    main()
    print("ok: tables_a/tab_r22.tex")
