# -*- coding: utf-8 -*-
"""R14: agregacja wyników + testy H1/H2 (bootstrap po seedach, jak w preregu).

Wejście: code/results/r14_{cascade,stealth,legal}*_perseed.csv (+ _tuned).
Wyjście: stdout (tabele + werdykty) + code/results/r14_summary.csv.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parent.parent / "results"
RNG = np.random.default_rng(0)
N_BOOT = 5000


def paired_boot_ci(d, n_boot=N_BOOT):
    d = np.asarray(d, float)
    bs = np.array([RNG.choice(d, len(d), replace=True).mean() for _ in range(n_boot)])
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def load_all():
    frames = []
    for f in sorted(RESULTS.glob("r14_*_perseed.csv")):
        if "tune" in f.name or "retest" in f.name:
            continue
        d = pd.read_csv(f)
        d["src"] = f.name
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def main():
    df = load_all()
    df["mode"] = df["mode"].replace({"cascade_tuned": "cascade_tuned"})
    # --- agregaty ---
    agg = (
        df.groupby(["mode", "regime", "detector"])
        .agg(
            auc_mean=("auc", "mean"),
            auc_sd=("auc", "std"),
            sens_mean=("sens_fpr1", "mean"),
            sens_sd=("sens_fpr1", "std"),
            n=("seed", "nunique"),
        )
        .reset_index()
    )
    agg.to_csv(RESULTS / "r14_summary.csv", index=False)
    print("== AUC (mean±sd, seeds) ==")
    piv = agg.pivot_table(
        index=["mode", "regime"], columns="detector", values="auc_mean"
    )
    print(piv.round(3).to_string())

    print("\n== sens@FPR1% ==")
    piv2 = agg.pivot_table(
        index=["mode", "regime"], columns="detector", values="sens_mean"
    )
    print(piv2.round(3).to_string())

    # --- H1: hybrid vs max(ctx, gnn); H2: stack vs best single ---
    print("\n== Testy H1 (hybrid >= max(ctx,gnn)) i H2 (stack w CI najlepszego) ==")
    verdicts = []
    for (mode, regime), g in df[
        df.seed.groupby(df.seed).transform("count") > 0
    ].groupby(["mode", "regime"]):
        if mode not in ("cascade", "stealth", "legal"):
            continue
        seeds = sorted(g.seed.unique())
        by_det = {
            d: g[g.detector == d].sort_values("seed").auc.to_numpy()
            for d in ("compa", "ctx", "gnn", "hybrid", "stack")
        }
        if any(len(v) != len(seeds) for v in by_det.values()):
            print(f"[skip] {mode}/{regime}: nierowne liczby seedow")
            continue
        best_single_name = max(("compa", "ctx", "gnn"), key=lambda d: by_det[d].mean())
        best_single = by_det[best_single_name]
        # H1
        h1_ref = np.maximum(by_det["ctx"], by_det["gnn"])
        d1 = by_det["hybrid"] - h1_ref
        lo1, hi1 = paired_boot_ci(d1)
        h1 = (
            "potwierdzona"
            if lo1 > 0
            else "niepotwierdzona"
            if hi1 < 0
            else "niejednoznaczna"
        )
        # H2
        d2 = by_det["stack"] - best_single
        lo2, hi2 = paired_boot_ci(d2)
        h2 = (
            "lepsza" if lo2 > 0 else "w CI najlepszego" if lo2 <= 0 <= hi2 else "gorsza"
        )
        verdicts.append(
            dict(
                mode=mode,
                regime=regime,
                best_single=best_single_name,
                h1_delta=round(float(d1.mean()), 4),
                h1_ci=(round(lo1, 4), round(hi1, 4)),
                h1=h1,
                h2_delta=round(float(d2.mean()), 4),
                h2_ci=(round(lo2, 4), round(hi2, 4)),
                h2=h2,
            )
        )
        print(
            f"{mode}/{regime}: best_single={best_single_name} "
            f"H1 hybrid-max(ctx,gnn) d={d1.mean():+.3f} CI[{lo1:+.3f},{hi1:+.3f}] -> {h1}; "
            f"H2 stack-best d={d2.mean():+.3f} CI[{lo2:+.3f},{hi2:+.3f}] -> {h2}"
        )

    # H1 globalny werdykt: wszystkie wskazane reżimy
    v = pd.DataFrame(verdicts)
    if len(v):
        h1_all = (
            "potwierdzona"
            if (v.h1 == "potwierdzona").all()
            else "niepotwierdzona"
            if (v.h1 == "niepotwierdzona").any()
            else "niejednoznaczna"
        )
        h2_all = "potwierdzona" if (v.h2 != "gorsza").all() else "niepotwierdzona"
        print(f"\nWERDYKT H1 (hybryda): {h1_all}; H2 (fuzja): {h2_all}")

    # --- metryki incydentowe (B3) ---
    inc = RESULTS / "r14_incident.csv"
    if inc.exists():
        di = pd.read_csv(inc)
        print("\n== B3: wykryte kaskady (budget 1/10 na 1000) — mean po seedach ==")
        s = (
            di.groupby(["mode", "regime", "detector", "budget"])
            .detected_frac.mean()
            .reset_index()
        )
        for b in (1, 10):
            piv3 = s[s.budget == b].pivot_table(
                index=["mode", "regime"], columns="detector", values="detected_frac"
            )
            print(f"budget {b}/1000:")
            print(piv3.round(3).to_string())


if __name__ == "__main__":
    main()
