"""Nachylenie ASR (sędzia) względem progu bramki m, z przedziałem bootstrapowym po ziarnach.

Kwantyfikuje "płaskość" ASR(m) zamiast porównywać nakładające się przedziały: dla każdego
ziarna dopasowuje prostą ASR = a + b*m na m = 1..4, a 95% CI nachylenia średniego wyznacza
bootstrap po ziarnach (10 000 losowań, ziarno 0). Wejście: results/analysis_r8_{nq,hotpotqa}.json
(pole per_cell, wartości per ziarno). Wyjście: results/gate_slope_m.csv.
Uruchomienie z katalogu C-Conference/stage2: python analysis_slope_m.py
"""

import ast
import csv
import json
from pathlib import Path

import numpy as np

RES = Path(__file__).resolve().parent / "results"
CELLS = [("naive", "docs"), ("naive", "domains"), ("naive", "domains_age"), ("meaningful", "docs")]


def main():
    rng = np.random.default_rng(0)
    out = []
    for corpus in ("nq", "hotpotqa"):
        pc = json.loads((RES / f"analysis_r8_{corpus}.json").read_text())["per_cell"]
        cells = {ast.literal_eval(k): v["values"] for k, v in pc.items()}
        for attack, variant in CELLS:
            ms = [m for m in (1, 2, 3, 4) if (attack, m, "hard", variant) in cells]
            y = np.array([cells[(attack, m, "hard", variant)] for m in ms]).T  # ziarna x m
            x = np.array(ms, dtype=float)
            slopes = np.polyfit(x, y.T, 1)[0]  # nachylenie dla każdego ziarna
            boot = rng.choice(slopes, size=(10000, len(slopes)), replace=True).mean(axis=1)
            lo, hi = np.percentile(boot, [2.5, 97.5])
            out.append([corpus, attack, variant, len(slopes), round(slopes.mean(), 4),
                        round(lo, 4), round(hi, 4)])
    with (RES / "gate_slope_m.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["corpus", "attack", "variant", "n_seeds", "slope_per_m", "ci95_lo", "ci95_hi"])
        w.writerows(out)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
