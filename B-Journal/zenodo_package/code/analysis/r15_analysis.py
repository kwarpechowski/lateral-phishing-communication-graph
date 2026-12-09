# -*- coding: utf-8 -*-
"""R15: analiza H3 (fuzja OOF), H4 (fuzja rangowa), H5 (poziom incydentu).

Wejscie: code/results/r15_{cascade,legal,stealth}_*_perseed.csv (syntetyczne)
+ dumpy code/results/scores/{mode}_oof_{regime}_seed{N}.parquet.
Werdykty wg R15_PREREG (sparany bootstrap po seedach, 5000, bez korekty).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
RESULTS = CODE / "results"
SCORES = RESULTS / "scores"
RNG = np.random.default_rng(0)
N_BOOT = 5000
DETS = ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion")
BASE = ("compa", "ctx", "gnn")
BUDGETS = (1, 5, 10)


def _paired_ci(d):
    d = np.asarray(d, float)
    bs = np.array([RNG.choice(d, len(d), replace=True).mean() for _ in range(N_BOOT)])
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def _threshold(benign, budget):
    return float(np.quantile(np.asarray(benign), 1.0 - budget / 1000.0))


def _incident(seed_files, det):
    """detected_frac per budget per seed + mediana czasu do alarmu (kubełka)."""
    out = {}
    for sf in seed_files:
        d = pd.read_parquet(sf)
        d = d[
            ~d.is_train
        ]  # R15/odst.2: metryki incydentowe na TEST (uczciwe dla fuzji)
        if f"score_{det}" not in d.columns or d[f"score_{det}"].isna().all():
            return None
        s = d[f"score_{det}"].to_numpy()
        lab = d.label.to_numpy()
        cids = d.cascade_id.to_numpy()
        buckets = d.bucket.to_numpy()
        ben = s[lab == 0]
        res = {}
        for b in BUDGETS:
            thr = _threshold(ben, b)
            det_c = set()
            times = []
            for c in pd.unique(cids[lab == 1]):
                m = (cids == c) & (lab == 1)
                sc, bk = s[m], buckets[m]
                hit = np.where(sc > thr)[0]
                if len(hit):
                    det_c.add(c)
                    times.append(bk[hit[0]] - bk[0])
            res[b] = (
                len(det_c) / max(1, pd.unique(cids[lab == 1]).size),
                float(np.median(times)) if times else np.nan,
            )
        out[int(d.seed.iloc[0])] = res
    return out


def main():
    frames = []
    for f in sorted(RESULTS.glob("r15_*_perseed.csv")):
        if "100-100" in f.name:
            continue
        d = pd.read_csv(f)
        if (
            "regime" not in d.columns
        ):  # pliki real-graphs (dataset/rezym) — osobny skrypt
            continue
        d["src"] = f.name
        d["regime"] = d["regime"].astype(str)
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df["regime"] = df["regime"].replace({"999": "blast(K=999)"})

    # ---- agregaty AUC ----
    print("== AUC (mean po 20 seedach) ==")
    piv = df.pivot_table(index=["mode", "regime"], columns="detector", values="auc")
    piv = piv[[c for c in DETS if c in piv.columns]]
    print(piv.round(3).to_string())
    piv.to_csv(RESULTS / "r15_summary_auc.csv")

    # ---- H3/H4/H5 per reżim ----
    rows = []
    for (mode, regime), g in df.groupby(["mode", "regime"]):
        seeds = sorted(g.seed.unique())
        by_det = {
            d: g[g.detector == d].sort_values("seed").auc.to_numpy()
            for d in DETS
            if d in g.detector.unique()
        }
        if any(len(v) != len(seeds) for v in by_det.values()):
            print(f"[skip] {mode}/{regime}: nierowne seedy")
            continue
        best_name = max(BASE, key=lambda d: by_det[d].mean())
        rec = dict(mode=mode, regime=regime, best_single=best_name, n_seeds=len(seeds))
        # H3/H4: AUC — CI roznicy (best - fusion); kryterium: gorna granica >= 0
        for hyp, det in (("H3", "fusion_oof"), ("H4", "rank_fusion")):
            dd = by_det[best_name] - by_det[det]
            lo, hi = _paired_ci(dd)
            ok = lo <= 0  # kryterium: CI obejmuje 0 lub fuzja lepsza (lo<=0)
            rec[f"{hyp}_d"] = round(float(dd.mean()), 4)
            rec[f"{hyp}_ci"] = f"[{lo:+.4f},{hi:+.4f}]"
            rec[f"{hyp}_ok"] = ok
        # H5: detected_frac przy budzecie 1/1000
        seed_files = sorted(
            SCORES.glob(
                f"{mode}_oof_{str(regime).replace('blast(K=999)', '999')}_seed*.parquet"
            )
        )
        inc = {}
        for det in BASE + ("fusion_oof",):
            inc[det] = _incident(seed_files, det)
        b1 = {}
        for det in BASE + ("fusion_oof",):
            if inc[det] is None:
                b1[det] = None
                continue
            b1[det] = np.array([inc[det][s][1][0] for s in seeds])
        best_inc = max(BASE, key=lambda d: b1[d].mean())
        dd = b1[best_inc] - b1["fusion_oof"]
        lo, hi = _paired_ci(dd)
        rec["H5_best_single"] = best_inc
        rec["H5_detected"] = {
            d: round(float(b1[d].mean()), 3) for d in BASE + ("fusion_oof",)
        }
        rec["H5_d"] = round(float(dd.mean()), 4)
        rec["H5_ci"] = f"[{lo:+.4f},{hi:+.4f}]"
        rec["H5_ok"] = lo <= 0
        rows.append(rec)
        print(
            f"{mode}/{regime}: best={best_name} "
            f"H3 d={rec['H3_d']:+.4f} {rec['H3_ci']} ok={rec['H3_ok']} | "
            f"H4 d={rec['H4_d']:+.4f} {rec['H4_ci']} ok={rec['H4_ok']} | "
            f"H5 best={best_inc} d={rec['H5_d']:+.4f} {rec['H5_ci']} ok={rec['H5_ok']}"
        )
    v = pd.DataFrame(rows)
    v.to_csv(RESULTS / "r15_verdicts.csv", index=False)
    if len(v):
        for hyp in ("H3", "H4", "H5"):
            ok = int(v[f"{hyp}_ok"].sum())
            n = len(v)
            verdict = (
                "potwierdzona"
                if ok == n
                else "niepotwierdzona"
                if (v[f"{hyp}_ok"] == False).any()
                else "niejednoznaczna"
            )  # noqa: E712
            print(f"WERDYKT {hyp}: {verdict} ({ok}/{n} reżimow spełnia kryterium)")


if __name__ == "__main__":
    main()
