"""R29: podsumowania i werdykty. Uzycie (z code/): .venv-r18/bin/python experiments/r29_analyze.py"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "experiments"))
from r24_analyze import boot  # noqa: E402
from r28_analyze import calibrate  # noqa: E402

RES = CODE / "results"
PARTS = RES / "r29_parts"
CONTRASTS: list = []
VERDICTS: list = []
REGIMES = ["default", "1", "2", "3", "999"]
DETS = ["compa", "ctx", "gnn", "rank_mean", "time_only"]


def read(prefix):
    fs = [f for f in sorted(PARTS.glob(f"{prefix}_*.csv")) if not f.stem.endswith("seed99")]
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)


def contrast(block, cell, a, b, name):
    j = pd.concat([a, b], axis=1, join="inner")
    m, lo, hi, _p, n = boot(j.iloc[:, 0] - j.iloc[:, 1])
    CONTRASTS.append(dict(block=block, cell=cell, contrast=name, n=n, diff=round(float(m), 4),
                          lo=round(float(lo), 4), hi=round(float(hi), 4)))
    return float(m), float(lo), float(hi)


def verdict(h, ok, detail):
    VERDICTS.append(dict(hipoteza=h, spelniona=ok, szczegoly=detail))


def fmt(r):
    return f"{r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}]"


def yn(x):
    return "tak" if x else "NIE"


def block_a():
    df = read("a")
    keys = ["timing", "K", "split", "detector"]
    df.groupby(keys)[["auc", "sens", "att_test", "n_attack", "n_dropped", "same_bucket_share"]].mean().round(4).to_csv(
        RES / "r29_a_summary.csv")
    s = df.set_index(keys + ["seed"]).auc.sort_index()
    res = {}
    pairs = (("tab_ctx", "hop1"), ("hop1_fresh", "hop1"), ("hop1_fresh", "tab_ctx"), ("tab_ctx", "compa"),
             ("tab_ctx", "compa_w"), ("gnn_temporal", "compa"), ("gnn_temporal", "tab_ctx"), ("hop1", "compa"))
    for timing in ("det", "emp2"):
        for K in (1, 2, 3, 5, 999):
            base = s.loc[(timing, K, "joint")]
            for a, b in pairs:
                res[(timing, K, a, b)] = contrast("A", f"{timing}/K={K}", base.loc[a], base.loc[b], f"{a}-{b}")
    r = {(t, K): res[(t, K, "tab_ctx", "hop1")] for t in ("det", "emp2") for K in (1, 2, 3)}
    verdict("H29-A1", yn(all(x[1] > 0 for x in r.values())),
            f"{sum(x[1] > 0 for x in r.values())}/6; " + "; ".join(f"{t} K{K} {fmt(x)}" for (t, K), x in r.items()))
    for h, t, Ks, a, b in (("H29-A2", "det", (2, 3), "hop1_fresh", "hop1"), ("H29-A3", "det", (2,), "hop1_fresh", "tab_ctx"),
                           ("H29-A4", "emp2", (2, 3), "tab_ctx", "compa"),
                           ("H29-A5", "emp2", (1, 2, 3, 5, 999), "gnn_temporal", "compa")):
        x = [res[(t, K, a, b)] for K in Ks]
        verdict(h, yn(all(v[1] > 0 for v in x)), "; ".join(f"K{K} {fmt(v)}" for K, v in zip(Ks, x)))


def block_dly():
    df = read("dly")
    s = df.set_index(["d", "K", "split", "detector", "seed"]).auc.sort_index()
    rows = []
    for d in (1, 3):
        for K in (2, 3):
            for split in ("victim", "joint"):
                base = s.loc[(d, K, split)]
                for det in ("hop1_t", "hop1_fresh_t", "tab_ctx_t"):
                    v = base.loc[det] - base.loc["time_only"]
                    rows.append(dict(d=d, K=K, split=split, detector=det, increment=round(v.mean(), 4)))
                    if split == "joint" and det != "hop1_t":
                        contrast("dly", f"d={d}/K={K}", base.loc[det], base.loc["hop1_t"], f"{det}-hop1_t")
    pd.DataFrame(rows).to_csv(RES / "r29_dly_summary.csv", index=False)


def evaluate(d, det_cols, rolling):
    """Prog i alarmy dla jednego przebiegu. det_cols: nazwa -> kolumna. Zwraca detektor -> (udzial kampanii, FPR)."""
    wk = d.week_attack.to_numpy()
    b = d.bucket.to_numpy()
    lab = d.label.to_numpy()
    start = int(b[wk].min()) // 28 * 28
    blocks = [(start + k, start + k + 4) for k in range(0, 28, 4)] if rolling else [(start, start + 28)]
    X = {n: d[c].to_numpy() for n, c in det_cols.items()}
    prob = {n: np.zeros(len(d)) for n in [*det_cols, "rank_mean"]}
    for lo, hi in blocks:
        if rolling:
            cal = (b >= lo - 28) & (b < lo)  # lacznie z atakiem: operator nie ma etykiet
        else:
            cal = (b >= start - 28) & (b < start) & (lab == 0)  # drugi tydzien historii
        ev = wk & (b >= lo) & (b < hi)
        ranks_c, ranks_e = [], []
        for n in ("compa", "ctx", "gnn"):
            h = np.sort(X[n][cal])
            pct = lambda x: (np.searchsorted(h, x, "left") + np.searchsorted(h, x, "right")) / (2 * len(h))
            ranks_c.append(pct(X[n][cal]))
            ranks_e.append(pct(X[n][ev]))
        scores = {n: (X[n][cal], X[n][ev]) for n in det_cols}
        scores["rank_mean"] = (np.mean(ranks_c, axis=0), np.mean(ranks_e, axis=0))
        for n, (c, e) in scores.items():
            thr, p = calibrate(c)
            prob[n][ev] = (e > thr) + p * (e == thr)
    legit = wk & (lab == 0)
    att = wk & (lab == 1)
    cid = d.cascade_id.to_numpy()
    out = {}
    for n, pr in prob.items():
        shares = [1 - np.prod(1 - pr[att & (cid == c)]) for c in np.unique(cid[att])]
        out[n] = (float(np.mean(shares)), float(pr[legit].mean()))
    return out


def block_c():
    rows = []
    fs = [f for f in sorted(PARTS.glob("c_*.parquet")) if not f.stem.endswith("seed99")]
    for f in fs:
        d = pd.read_parquet(f)
        for inputs in ("cum", "win"):
            cols = {"compa": f"compa_{inputs}", "ctx": "ctx", "gnn": f"gnn_{inputs}", "time_only": "time_only"}
            for cal in ("fixed", "rolling"):
                for det, (share, fpr) in evaluate(d, cols, cal == "rolling").items():
                    rows.append(dict(regime=str(d.regime.iloc[0]), run=int(d.run.iloc[0]), inputs=inputs,
                                     calibration=cal, detector=det, share=share, fpr=fpr))
    r = pd.DataFrame(rows)
    r.to_csv(RES / "r29_inc_perrun.csv", index=False)
    g = r.groupby(["inputs", "calibration", "detector", "regime"])[["share", "fpr"]].mean()
    g.round(5).to_csv(RES / "r29_inc_summary.csv")
    s = r.set_index(["inputs", "calibration", "detector", "regime", "run"]).share.sort_index()
    holds = {}
    for inputs in ("cum", "win"):
        for cal in ("fixed", "rolling"):
            for det in DETS:
                f = g.loc[(inputs, cal, det)].fpr * 1000
                holds[(inputs, cal, det)] = bool(((f >= 0.5) & (f <= 2)).all())
                for reg in REGIMES:
                    m, lo, hi, _p, n = boot(s.loc[(inputs, cal, det, reg)])
                    CONTRASTS.append(dict(block="C", cell=f"{inputs}/{cal}/{det}/{reg}", contrast="share", n=n,
                                          diff=round(float(m), 4), lo=round(float(lo), 4), hi=round(float(hi), 4)))

    def rng(k):
        f = g.loc[k].fpr * 1000
        return f"{k[0]}/{k[1]}/{k[2]}: {f.min():.2f}-{f.max():.2f}"

    verdict("H29-C1", yn(holds[("win", "fixed", "compa")]), rng(("win", "fixed", "compa")))
    verdict("H29-C2", yn(holds[("win", "fixed", "gnn")]), rng(("win", "fixed", "gnn")))
    four = ["compa", "ctx", "gnn", "rank_mean"]
    verdict("H29-C3", yn(all(holds[("win", "rolling", d)] for d in four)),
            "; ".join(rng(("win", "rolling", d)) for d in four))
    good = [k for k, v in holds.items() if v and k[2] != "time_only"]
    names = ", ".join("/".join(k) for k in good) or "brak"
    c = {(x["cell"]): x for x in CONTRASTS if x["block"] == "C"}
    if good:
        best = max(good, key=lambda k: c["/".join(k) + "/default"]["diff"])
        x = c["/".join(best) + "/default"]
        verdict("H29-C4", yn(any(c["/".join(k) + "/default"]["lo"] > 0.5 for k in good)),
                f"trzymaja budzet: {names}; najlepsza domyslna {'/'.join(best)} {x['diff']:.3f} [{x['lo']:.3f}, {x['hi']:.3f}]")
        worst = max((c["/".join(k) + f"/{reg}"]["hi"], "/".join(k), reg) for k in good for reg in ("1", "2", "3"))
        verdict("H29-C5", yn(worst[0] <= 0.20), f"najwyzsza gorna granica {worst[0]:.3f} ({worst[1]}, K={worst[2]})")
    else:
        verdict("H29-C4", "NIE", "zadna kombinacja nie trzyma budzetu")
        verdict("H29-C5", "nierozstrzygnieta", "zadna kombinacja nie trzyma budzetu")


def main():
    block_a()
    block_dly()
    block_c()
    pd.DataFrame(CONTRASTS).to_csv(RES / "r29_contrasts.csv", index=False)
    v = pd.DataFrame(VERDICTS)
    v.to_csv(RES / "r29_verdicts.csv", index=False)
    for _, r in v.iterrows():
        print(f"{r.hipoteza}: {r.spelniona} | {r.szczegoly}")


if __name__ == "__main__":
    main()
