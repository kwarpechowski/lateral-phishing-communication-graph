"""R26: werdykty H26-1..H26-6 i regula sukcesu wg R26_PREREG.md. Pisany przed przebiegami.

Uzycie (z code/): .venv-r18/bin/python experiments/r26_analyze.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "experiments"))
from r24_analyze import boot  # noqa: E402

RES = CODE / "results"


def main():
    files = [f for f in sorted((RES / "r26_parts").glob("*.csv")) if not f.stem.endswith("run99")]
    t = pd.concat([pd.read_csv(f, dtype={"rezym": str}) for f in files], ignore_index=True)
    t.to_csv(RES / "r26_perseed.csv", index=False)
    keys = ["data", "rezym", "variant", "method", "budget"]
    t.groupby(keys)[["share", "attack_share_shown", "n_cases", "median_case", "max_case", "campaigns", "n_legit"]] \
        .mean().round(4).to_csv(RES / "r26_summary.csv")

    def get(data, rezym, method, variant="main", budget=1):
        q = t[(t.data == data) & (t.rezym == rezym) & (t.method == method) & (t.variant == variant)
              & (t.budget == budget)]
        return q.set_index("run").share

    rows = []

    def add(h, cond, a, b, rule):
        est, lo, hi, p, n = boot(a - b)
        ok = {"gain10": lambda: est >= 0.10 and lo > 0, "lo>0": lambda: lo > 0, "hi<=0.02": lambda: hi <= 0.02}[rule]()
        rows.append(dict(hypothesis=h, condition=cond, estimate=round(float(est), 4), ci_lo=round(float(lo), 4),
                         ci_hi=round(float(hi), 4), p=p, n=n, rule=rule, met=bool(ok)))
        return bool(ok), lo > 0

    g1, pos1 = add("H26-1", "default P-B0", get("study", "default", "P"), get("study", "default", "B0"), "gain10")
    g2, pos2 = add("H26-2", "blast P-B0", get("study", "999", "P"), get("study", "999", "B0"), "gain10")
    add("H26-3", "K=3 P-B0", get("study", "3", "P"), get("study", "3", "B0"), "lo>0")
    agg = {}
    for reg, positive in (("default", pos1), ("999", pos2)):
        if positive:
            agg[reg], _ = add("H26-4", f"{reg} P-B1", get("study", reg, "P"), get("study", reg, "B1"), "lo>0")
    for d in ("college", "eu_temporal"):
        for r in ("blast_det", "stealthy_emp"):
            add("H26-5", f"{d} {r} P-B0", get(d, r, "P"), get(d, r, "B0"), "lo>0")
    ctrl = []
    for reg in ("default", "999"):
        for v in ("ctrl_random", "ctrl_time"):
            ctrl.append(add("H26-6", f"{reg} {v} P-B0", get("study", reg, "P", v), get("study", reg, "B0", v),
                            "hi<=0.02")[0])
    v = pd.DataFrame(rows)
    v.to_csv(RES / "r26_verdicts.csv", index=False)
    print(v[["hypothesis", "condition", "estimate", "ci_lo", "ci_hi", "n", "met"]].to_string(index=False))
    success = all(ctrl) and ((g1 and agg.get("default", False)) or (g2 and agg.get("999", False)))
    print("REGULA SUKCESU:", "SUKCES" if success else "PORAZKA (wysylamy obecny audyt)")


if __name__ == "__main__":
    main()
