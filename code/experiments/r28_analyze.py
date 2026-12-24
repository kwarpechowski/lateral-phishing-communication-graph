"""R28: podsumowania i werdykty hipotez. Uzycie (z code/): .venv-r18/bin/python experiments/r28_analyze.py"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "experiments"))
from r24_analyze import boot  # noqa: E402

RES = CODE / "results"
PARTS = RES / "r28_parts"
VERDICTS: list = []
CONTRASTS: list = []


def read(prefix):
    fs = [f for f in sorted(PARTS.glob(f"{prefix}_*.csv")) if not f.stem.endswith("seed99")]
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)


def contrast(block, cell, a, b, name):
    """a, b: Series indeksowane ziarnem."""
    j = pd.concat([a, b], axis=1, join="inner")
    m, lo, hi, p, n = boot(j.iloc[:, 0] - j.iloc[:, 1])
    CONTRASTS.append(dict(block=block, cell=cell, contrast=name, n=n, diff=round(float(m), 4),
                          lo=round(float(lo), 4), hi=round(float(hi), 4)))
    return float(m), float(lo), float(hi)


def verdict(h, ok, detail):
    VERDICTS.append(dict(hipoteza=h, spelniona="tak" if ok else "NIE", szczegoly=detail))


def fmt(r):
    return f"{r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}]"


# ---------------- A: stale tlo ----------------
def block_a():
    df = read("a")
    keys = ["level", "timing", "K", "split", "detector"]
    df.groupby(keys)[["auc", "sens", "sens_exp", "att_test", "n_attack", "n_dropped", "n_benign",
                      "same_bucket_share"]].mean().round(4).to_csv(RES / "r28_a_summary.csv")
    s = df.set_index(keys + ["seed"]).auc.sort_index()
    res = {}
    for level in (60, 20):
        for timing in ("det", "emp"):
            for K in (1, 2, 3, 5, 999):
                base = s.loc[(level, timing, K, "joint")]
                cell = f"{level}/{timing}/K={K}"
                for a, b in (("tab_ctx", "compa"), ("tab_ctx", "compa_w"), ("gnn_temporal", "compa"),
                             ("gnn_temporal", "tab_ctx"), ("tab_ctx", "time_only")):
                    res[(cell, a, b)] = contrast("A", cell, base.loc[a], base.loc[b], f"{a}-{b}")
    g = lambda K, a, b: res[(f"60/det/K={K}", a, b)]
    r = [g(K, "tab_ctx", "compa") for K in (2, 3)]
    verdict("H28-A1", all(x[1] > 0 for x in r), "ctx-compa K2 " + fmt(r[0]) + "; K3 " + fmt(r[1]))
    r = g(2, "tab_ctx", "compa_w")
    verdict("H28-A2", r[1] > 0, "ctx-compa_w K2 " + fmt(r))
    r = [g(K, "gnn_temporal", "compa") for K in (3, 5, 999)]
    verdict("H28-A3", all(x[1] > 0 for x in r), "gnn-compa K3/5/inf " + "; ".join(map(fmt, r)))


# ---------------- opoznienie ----------------
def block_dly():
    df = read("dly")
    s = df.set_index(["d", "W", "K", "split", "detector", "seed"]).auc.sort_index()
    rows, inc = [], {}
    for d in (1, 3, 6):
        for W in (2, 8):
            for K in (2, 3):
                for split in ("victim", "joint"):
                    base = s.loc[(d, W, K, split)]
                    for det in ("tab_ctx_t", "fresh_t", "compa_w_t"):
                        v = base.loc[det] - base.loc["time_only"]
                        inc[(d, W, K, split, det)] = v
                        sub = df[(df.d == d) & (df.W == W) & (df.K == K) & (df.split == split) & (df.detector == det)]
                        rows.append(dict(d=d, W=W, K=K, split=split, detector=det, increment=round(v.mean(), 4),
                                         n_attack=round(sub.n_attack.mean(), 1),
                                         att_test=round(sub.att_test.mean(), 1)))
    pd.DataFrame(rows).to_csv(RES / "r28_dly_summary.csv", index=False)
    for W in (2, 8):
        for K in (2, 3):
            for d in (3, 6):
                cell = f"d={d}/W={W}/K={K}"
                contrast("dly", cell, inc[(1, 2, K, "joint", "tab_ctx_t")], inc[(d, W, K, "joint", "tab_ctx_t")],
                         "spadek ctx wzgledem d=1,W=2")
                contrast("dly", cell, inc[(d, W, K, "joint", "tab_ctx_t")], inc[(d, W, K, "joint", "compa_w_t")],
                         "ctx-compa_w (przyrost)")
    r = contrast("dly", "H28-A4", inc[(1, 2, 2, "joint", "tab_ctx_t")], inc[(3, 2, 2, "joint", "tab_ctx_t")],
                 "spadek d=1->3, W=2, K=2")
    verdict("H28-A4", r[1] > 0, "spadek " + fmt(r))


# ---------------- B: grafy realne ----------------
def block_b():
    tab = read("tab")
    tab = tab[tab.order == "random"]
    gnn = read("gnn")
    cols = ["dataset", "rezym", "variant", "split", "detector"]
    allr = pd.concat([tab[cols + ["seed", "auc", "sens", "att_test"]],
                      gnn[cols + ["seed", "auc", "sens", "att_test"]]], ignore_index=True)
    allr.groupby(cols)[["auc", "sens", "att_test"]].mean().round(4).to_csv(RES / "r28_real_summary.csv")
    s = allr.set_index(cols + ["seed"]).auc.sort_index()
    b1, b2, d1, d2 = [], [], [], []
    for ds in ("enron", "college", "eu_temporal"):
        for rz in ("stealthy_det", "stealthy_emp"):
            base = s.loc[(ds, rz, "base", "joint")]
            past = s.loc[(ds, rz, "strict", "joint")]
            vol = max(("compa", "compa_w"), key=lambda d: base.loc[d].mean())
            cell = f"{ds}/{rz}"
            r1 = contrast("B", cell, base.loc[vol], past.loc["tab_ctx"], f"{vol}-ctx_past")
            r2 = contrast("B", cell, base.loc[vol], base.loc["gnn_temporal"], f"{vol}-gnn")
            contrast("B", cell, base.loc[vol], base.loc["tab_ctx"], f"{vol}-ctx_corpus")
            b1.append(r1[1] > 0)
            b2.append(r2[1] > 0)
            d1.append(f"{cell} {fmt(r1)}")
            d2.append(f"{cell} {fmt(r2)}")
    verdict("H28-B1", all(b1), f"{sum(b1)}/6; " + "; ".join(d1))
    verdict("H28-B2", sum(b2) >= 5, f"{sum(b2)}/6; " + "; ".join(d2))


# ---------------- C: prog z przeszlego ruchu ----------------
def calibrate(s, budget=0.001):
    """Prog i prawdopodobienstwo alarmu na remisie, tak by P(alarm | legalna historia) = budget."""
    s = np.sort(np.asarray(s))[::-1]
    k = budget * len(s)
    thr = s[min(int(np.floor(k)), len(s) - 1)]
    above, ties = (s > thr).sum(), (s == thr).sum()
    return thr, float(np.clip((k - above) / ties, 0.0, 1.0))


def block_c():
    fs = [f for f in sorted(PARTS.glob("c_*.parquet")) if not f.stem.endswith("seed99")]
    rows = []
    rng = np.random.default_rng(28)
    for f in fs:
        d = pd.read_parquet(f)
        hist = (~d.week_attack) & (d.label == 0)
        assert d.loc[~d.week_attack, "label"].sum() == 0
        ranks = []
        for c in ("compa", "ctx", "gnn"):
            h = np.sort(d.loc[hist, c].to_numpy())
            x = d[c].to_numpy()
            ranks.append((np.searchsorted(h, x, "left") + np.searchsorted(h, x, "right")) / (2 * len(h)))
        d["rank_mean"] = np.mean(ranks, axis=0)
        wk = d.week_attack
        legit = wk & (d.label == 0)
        att = wk & (d.label == 1)
        for det in ("compa", "ctx", "gnn", "rank_mean", "time_only"):
            thr, p = calibrate(d.loc[hist, det].to_numpy())
            s = d[det].to_numpy()
            fpr = float((s[legit] > thr).mean() + p * (s[legit] == thr).mean())
            alarm = (s > thr) | ((s == thr) & (rng.random(len(d)) < p))
            shares, msgs, accts = [], [], []
            for c, g in d[att].groupby("cascade_id"):
                v = s[g.index]
                ties = int((v == thr).sum())
                shares.append(1.0 if (v > thr).any() else 1 - (1 - p) ** ties)
                g = g.sort_values("order")
                hit = np.flatnonzero(alarm[g.index])
                if len(hit):
                    first = hit[0]
                    msgs.append(first + 1)
                    accts.append(g.sender.iloc[: first + 1].nunique())
            sizes = d[att].groupby("cascade_id").size()
            rows.append(dict(regime=d.regime.iloc[0], run=int(d.run.iloc[0]), detector=det, share=np.mean(shares),
                             fpr=fpr, msgs_before=np.mean(msgs) if msgs else np.nan,
                             accounts_before=np.mean(accts) if accts else np.nan,
                             campaign_msgs=sizes.mean(), n_campaigns=len(sizes), n_hist=int(hist.sum()),
                             n_legit=int(legit.sum())))
    r = pd.DataFrame(rows)
    r.to_csv(RES / "r28_inc_perrun.csv", index=False)
    r.groupby(["regime", "detector"])[["share", "fpr", "msgs_before", "accounts_before", "campaign_msgs",
                                       "n_campaigns", "n_hist", "n_legit"]].mean().round(5).to_csv(
        RES / "r28_inc_summary.csv")
    s = r.set_index(["regime", "detector", "run"]).share.sort_index()
    for reg in ("default", 1, 2, 3, 999):
        key = str(reg)
        base = s.loc[key] if key in s.index.get_level_values(0) else s.loc[reg]
        for det in ("compa", "ctx", "gnn", "rank_mean", "time_only"):
            m, lo, hi, _p, n = boot(base.loc[det])
            CONTRASTS.append(dict(block="C", cell=key, contrast=f"share {det}", n=n, diff=round(float(m), 4),
                                  lo=round(float(lo), 4), hi=round(float(hi), 4)))
        contrast("C", key, base.loc["rank_mean"], base.loc["compa"], "rank_mean-compa")
    c = pd.DataFrame(CONTRASTS)
    c = c[c.block == "C"].set_index(["cell", "contrast"])
    x = c.loc[("default", "share rank_mean")]
    verdict("H28-C1", x.lo > 0.5, f"rank_mean default {x['diff']:.3f} [{x.lo:.3f}, {x.hi:.3f}]")
    worst = max(((k, d, c.loc[(k, f"share {d}")].hi) for k in ("1", "2", "3")
                 for d in ("compa", "ctx", "gnn", "rank_mean")), key=lambda t: t[2])
    verdict("H28-C2", worst[2] <= 0.20, f"najwyzsza gorna granica {worst[2]:.3f} ({worst[1]}, K={worst[0]})")
    f = r[r.detector.isin(["compa", "ctx", "gnn", "rank_mean"])].groupby(["regime", "detector"]).fpr.mean() * 1000
    verdict("H28-C3", bool(((f >= 0.5) & (f <= 2)).all()),
            "FPR na 1000: " + "; ".join(f"{k[0]}/{k[1]} {v:.2f}" for k, v in f.items()))


def main():
    block_a()
    block_dly()
    block_b()
    block_c()
    pd.DataFrame(CONTRASTS).to_csv(RES / "r28_contrasts.csv", index=False)
    v = pd.DataFrame(VERDICTS)
    v.to_csv(RES / "r28_verdicts.csv", index=False)
    for _, r in v.iterrows():
        print(f"{r.hipoteza}: {r.spelniona} | {r.szczegoly}")


if __name__ == "__main__":
    main()
