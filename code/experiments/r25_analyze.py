"""R25: werdykty H25-1..H25-7 wg R25_PREREG.md. Pisany przed przebiegami.

Uzycie (z code/): .venv-r18/bin/python experiments/r25_analyze.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "analysis"))
sys.path.insert(0, str(CODE / "experiments"))
from a_incident import calibrate  # noqa: E402
from r24_analyze import boot  # noqa: E402

RES = CODE / "results"
PARTS = RES / "r25_parts"
DETS = ("compa", "ctx", "gnn", "rank_mean", "time_only")
REGIMES = ("default", "1", "2", "3", "999")


def files(pattern):
    return [f for f in sorted(PARTS.glob(pattern)) if not f.stem.endswith("seed99")]


def incidents():
    rows = []
    for reg in REGIMES:
        fs = files(f"A_{reg}_seed*.parquet")
        if not fs:
            continue
        data = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        for cell, dc in data.groupby("cell"):
            seeds = [d for _s, d in dc.groupby("seed")]
            per_seed_thr = float(np.median([(d.label == 0).sum() for d in seeds])) >= 1000
            for det in DETS:
                pool = dc[dc.label == 0][det].to_numpy()
                for budget in (1, 5, 10):
                    for d in seeds:
                        s, lab, cid = d[det].to_numpy(), d.label.to_numpy(), d.cascade_id.to_numpy()
                        thr, p = calibrate(s[lab == 0] if per_seed_thr else pool, budget)
                        vals = []
                        for c in pd.unique(cid[lab == 1]):
                            sc = s[(cid == c) & (lab == 1)]
                            vals.append(1.0 if (sc > thr).any() else (p if (sc == thr).any() else 0.0))
                        rows.append(dict(cell=cell, regime=reg, detector=det, budget=budget, seed=int(d.seed.iloc[0]),
                                         share=float(np.mean(vals)) if vals else np.nan, campaigns=len(vals)))
    return pd.DataFrame(rows)


def main():
    inc = incidents()
    inc.to_csv(RES / "r25_incident_perseed.csv", index=False)
    inc.groupby(["cell", "regime", "detector", "budget"])[["share", "campaigns"]].mean().round(4).to_csv(
        RES / "r25_incident_summary.csv")
    blocks = {}
    for b in "BCD":
        fs = files(f"{b}_*.csv")
        blocks[b] = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
        blocks[b].to_csv(RES / f"r25_{b}_perseed.csv", index=False)
    B, C, D = blocks["B"], blocks["C"], blocks["D"]
    B.groupby(["split", "noise", "detector"])[["auc", "sens", "att_test"]].mean().round(4).to_csv(RES / "r25_B_summary.csv")
    C.groupby(["split", "fanout", "detector"])[["auc", "sens", "att_test"]].mean().round(4).to_csv(RES / "r25_C_summary.csv")
    D.groupby(["split", "scale", "detector"])[["auc", "sens", "att_test"]].mean().round(4).to_csv(RES / "r25_D_summary.csv")

    rows = []

    def add(h, cond, diff, rule):
        est, lo, hi, p, n = boot(diff)
        ok = {"lo>0": lambda: lo > 0, "hi<=0.15": lambda: hi <= 0.15, "lo<=0": lambda: lo <= 0,
              "chance": lambda: lo >= 0.45 and hi <= 0.55}[rule]()
        rows.append(dict(hypothesis=h, condition=cond, estimate=round(float(est), 4), ci_lo=round(float(lo), 4),
                         ci_hi=round(float(hi), 4), p=p, n=n, rule=rule, met=bool(ok)))

    def share(reg, det, cell="joint_test", budget=1):
        q = inc[(inc.cell == cell) & (inc.regime == reg) & (inc.detector == det) & (inc.budget == budget)]
        return q.set_index("seed").share

    for other in ("ctx", "gnn"):
        add("H25-1", f"default compa-{other}", share("default", "compa") - share("default", other), "lo>0")
    for reg in ("1", "2"):
        for det in ("compa", "ctx", "gnn", "rank_mean"):
            add("H25-2", f"K={reg} {det}", share(reg, det), "hi<=0.15")

    def auc(df, det, split="joint", **kw):
        q = df[(df.detector == det) & (df.split == split)]
        for k, v in kw.items():
            q = q[q[k] == v]
        return q.set_index("seed").auc

    g, c = "temporalny-GNN", "COMPA"
    add("H25-3", "szum 20%", (auc(B, g, noise=0.0) - auc(B, g, noise=0.2))
        - (auc(B, c, noise=0.0) - auc(B, c, noise=0.2)), "lo>0")
    for det in (c, "reczny-kontekst", "hopper"):
        add("H25-4", f"fan-out 1 {det}", auc(C, det, fanout=1), "chance")
    for F in (2, 3, 5):
        for det in (c, g):
            add("H25-5", f"fan-out {F} {det}", auc(C, det, fanout=F) - auc(C, "time_only", fanout=F), "lo>0")
    add("H25-6", "200 firm ctx-GNN", auc(D, "tab_ctx", scale=1600) - auc(D, "gnn_temporal", scale=1600), "lo>0")

    def sens(scale):
        q = D[(D.detector == "gnn_temporal") & (D.split == "joint") & (D.scale == scale)]
        return q.set_index("seed").sens

    add("H25-7", "GNN cz. 19-200 firm", sens(0) - sens(1600), "lo<=0")
    v = pd.DataFrame(rows)
    v.to_csv(RES / "r25_verdicts.csv", index=False)
    print(v[["hypothesis", "condition", "estimate", "ci_lo", "ci_hi", "met"]].to_string(index=False))


if __name__ == "__main__":
    main()
