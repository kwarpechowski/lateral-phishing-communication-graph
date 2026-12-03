# -*- coding: utf-8 -*-
"""R15: analiza H3/H4 na prawdziwych grafach (Enron/CollegeMsg/Eu-core).

Wejscie: code/results/r15_{dataset}_{rezym}_{timing}_{seeds}_perseed.csv.
Werdykty wg R15_PREREG (sparany bootstrap po seedach; H5 poza real graphs —
odst. 4).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parent.parent / "results"
RNG = np.random.default_rng(0)
N_BOOT = 5000
DETS = ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion")
BASE = ("compa", "ctx", "gnn")


def _paired_ci(d):
    d = np.asarray(d, float)
    bs = np.array([RNG.choice(d, len(d), replace=True).mean() for _ in range(N_BOOT)])
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main():
    frames = []
    for f in sorted(RESULTS.glob("r15_*_perseed.csv")):
        d = pd.read_csv(f)
        if set(("dataset", "rezym", "timing")).issubset(d.columns):
            frames.append(d)
    if not frames:
        print("brak wynikow real graphs")
        return
    df = pd.concat(frames, ignore_index=True)
    print("== AUC (mean po seedach) ==")
    piv = df.pivot_table(
        index=["dataset", "rezym", "timing"], columns="detector", values="auc"
    )
    piv = piv[[c for c in DETS if c in piv.columns]]
    print(piv.round(3).to_string())
    piv.to_csv(RESULTS / "r15_real_summary_auc.csv")

    print("\n== H3/H4 per reżim ==")
    rows = []
    for (ds, rz, tm), g in df.groupby(["dataset", "rezym", "timing"]):
        seeds = sorted(g.seed.unique())
        by_det = {
            d: g[g.detector == d].sort_values("seed").auc.to_numpy()
            for d in DETS
            if d in g.detector.unique()
        }
        if any(len(v) != len(seeds) for v in by_det.values()):
            print(f"[skip] {ds}/{rz}/{tm}: nierowne seedy")
            continue
        best_name = max(BASE, key=lambda d: by_det[d].mean())
        rec = dict(dataset=ds, rezym=rz, timing=tm, best_single=best_name, n=len(seeds))
        for hyp, det in (("H3", "fusion_oof"), ("H4", "rank_fusion")):
            dd = by_det[best_name] - by_det[det]
            lo, hi = _paired_ci(dd)
            rec[f"{hyp}_d"] = round(float(dd.mean()), 4)
            rec[f"{hyp}_ci"] = f"[{lo:+.4f},{hi:+.4f}]"
            rec[f"{hyp}_ok"] = lo <= 0
        rows.append(rec)
        print(
            f"{ds}/{rz}/{tm}: best={best_name} "
            f"H3 d={rec['H3_d']:+.4f} {rec['H3_ci']} ok={rec['H3_ok']} | "
            f"H4 d={rec['H4_d']:+.4f} {rec['H4_ci']} ok={rec['H4_ok']}"
        )
    v = pd.DataFrame(rows)
    v.to_csv(RESULTS / "r15_real_verdicts.csv", index=False)
    if len(v):
        # werdykt globalny liczy wszystkie reżimy (syntetyczne + real)
        for hyp in ("H3", "H4"):
            ok = int(v[f"{hyp}_ok"].sum())
            print(f"REAL {hyp}: {ok}/{len(v)} reżimow OK")


if __name__ == "__main__":
    main()
