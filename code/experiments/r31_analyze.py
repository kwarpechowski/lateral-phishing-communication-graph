"""R31: podsumowania i werdykty. Uzycie (z code/): .venv-r18/bin/python experiments/r31_analyze.py

Ziarno 99 pomijane. Niepelna komorka = hipoteza nierozstrzygnieta."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "experiments"))
from r24_analyze import boot  # noqa: E402

RES = CODE / "results"
PARTS = RES / "r31_parts"
VERDICTS: list = []
MAIN_REAL = {"enron": ["blast_det", "stealthy_det", "stealthy_emp", "adaptive_unbounded"]}
MAIN_REAL["college"] = MAIN_REAL["eu_temporal"] = MAIN_REAL["enron"] + ["adaptive_bounded"]


def read(block):
    fs = [f for f in sorted(PARTS.glob(f"{block}__*.csv")) if not f.stem.endswith("seed99")]
    return pd.concat([pd.read_csv(f, dtype={"regime": str, "rezym": str}) for f in fs], ignore_index=True)


def verdict(h, ok, detail):
    VERDICTS.append(dict(hipoteza=h, spelniona={True: "tak", False: "NIE", None: "nierozstrzygnieta"}[ok],
                         szczegoly=detail))


def ci(x):
    m, lo, hi, _p, _n = boot(x)
    return float(m), float(lo), float(hi)


def gate3_summary(d, cell, runs=40):
    rows = []
    for key, g in d.groupby(cell, sort=True):
        n_rows, g = len(g), g[g.fpr.notna()]
        if n_rows != runs or len(g) < 0.75 * runs:
            continue
        f = g.fpr * 1000
        m, lo, hi = ci(f)
        s = g.share.dropna()
        sm, slo, shi = ci(s) if len(s) > 1 else (np.nan,) * 3
        row = dict(zip(cell, key), fpr=round(m, 3), fpr_lo=round(lo, 3), fpr_hi=round(hi, 3),
                   in_band=round(float(((f >= 0.5) & (f <= 2)).mean()), 3), share=round(sm, 4),
                   share_lo=round(slo, 4), share_hi=round(shi, 4), runs=len(g))
        if "decoy_alarms" in g:
            row["decoy_alarms"] = round(float(g.decoy_alarms.mean()), 2)
        rows.append(row)
    return pd.DataFrame(rows)


def holds(s):
    return bool(((s.fpr >= 0.5) & (s.fpr <= 2)).all()), f"{s.fpr.min():.2f}-{s.fpr.max():.2f} ({len(s)})"


def block_a():
    syn = gate3_summary(read("a_syn"), ["level", "calibration", "detector", "regime"])
    syn.to_csv(RES / "r31_a_syn_summary.csv", index=False)
    real = gate3_summary(read("a_real"), ["dataset", "calibration", "detector", "rezym"])
    real.to_csv(RES / "r31_a_real_summary.csv", index=False)
    res = {}
    for g in ("enron", "eu_temporal"):
        x = real[(real.dataset == g) & (real.calibration == "rolling") & (real.detector == "compa_wv")]
        res[g] = holds(x) if len(x) == 4 else (None, f"{len(x)}/4")
    oks = [r[0] for r in res.values()]
    verdict("H31-A1", None if None in oks else all(oks), "; ".join(f"{g}: {r[1]}" for g, r in res.items()))
    x = syn[(syn.level == 600) & (syn.calibration == "rolling") & (syn.detector == "compa_wv")]
    verdict("H31-A2", *(holds(x) if len(x) == 5 else (None, f"{len(x)}/5")))


def block_b():
    d = pd.concat([read("b_real"), read("b_syn")], ignore_index=True)
    cells = {}
    for key, g in d.groupby(["testbed", "rezym", "detector"]):
        x = g.auc.dropna()
        if len(x) == 20:
            m, lo, hi = ci(x)
            cells[key] = (m, lo, hi)
    s = pd.DataFrame([dict(testbed=k[0], rezym=k[1], detector=k[2], auc=round(v[0], 4), lo=round(v[1], 4),
                           hi=round(v[2], 4)) for k, v in cells.items()])
    cols = ["dropped", "camps_train", "camps_test", "att_train", "att_test"]
    extra = d.groupby(["testbed", "rezym"])[cols].mean().round(3).reset_index()
    s.merge(extra, on=["testbed", "rezym"]).to_csv(RES / "r31_b_summary.csv", index=False)

    n_cells = 41  # 8 + 8 + 7 komorek realnych i 18 syntetycznych
    t = s[s.detector == "time_only"]
    bad = t[(t.lo < 0.4) | (t.hi > 0.6)]
    verdict("H31-B1", None if len(t) < n_cells else bad.empty,
            f"{len(t) - len(bad)}/{len(t)} komorek; poza: " + ", ".join(f"{r.testbed}/{r.rezym} {r.auc:.2f}" for r in bad.itertuples()))

    main = [(g, r) for g, rs in MAIN_REAL.items() for r in rs]
    wins, done = 0, 0
    for g, r in main:
        x = {det: cells.get((g, r, det)) for det in ("tab_1hop", "tab_ctx", "compa", "compa_w")}
        if any(v is None for v in x.values()):
            continue
        done += 1
        wins += max(x, key=lambda k: x[k][0]) in ("compa", "compa_w")
    verdict("H31-B2", None if done < 14 else wins >= 12, f"wolumetria pierwsza w {wins}/{done}")

    w = d.pivot_table(index=["testbed", "rezym", "seed"], columns="detector", values="auc")

    def paired(t_, r_, a, b):
        x = (w.loc[(t_, r_)][a] - w.loc[(t_, r_)][b]).dropna()
        return (*ci(x), len(x))

    out, oks = [], []
    for g in ("enron", "eu_temporal", "college"):
        vol = max(("compa", "compa_w"), key=lambda k: cells[(g, "mimic", k)][0])
        m, lo, hi, n = paired(g, "mimic", vol, "tab_ctx")
        oks.append(None if n < 20 else lo > 0)
        out.append(f"{g}: {vol}-ctx {m:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    verdict("H31-B3", None if None in oks else all(oks), "; ".join(out))
    out, oks = [], []
    for K in (2, 3, 5, 999):
        m, lo, hi, n = paired("study", f"emp2_{K}", "tab_1hop", "compa")
        oks.append(None if n < 20 else lo > 0)
        out.append(f"K{K} {m:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    verdict("H31-B4", None if None in oks else all(oks), "; ".join(out))


def block_c():
    d = read("c")
    s = gate3_summary(d, ["dataset", "rezym", "calibration", "detector", "level"])
    s.to_csv(RES / "r31_c_summary.csv", index=False)
    idx = ["dataset", "rezym", "calibration", "detector", "run"]
    w = d[d.fpr.notna()].pivot_table(index=idx, columns="level", values="share")
    rows = []
    for level, h, rule in ((0.01, "H31-C1", "half"), (0.001, "H31-C2", "quarter")):
        out, oks = [], []
        for g in ("enron", "eu_temporal"):
            for det in ("compa", "compa_wv", "hop1", "ctx"):
                x = w.loc[(g, "blast_det", "rolling", det)][[0.0, level]].dropna()
                if len(x) < 30:
                    oks.append(None)
                    continue
                m, lo, hi = ci(x[0.0] - x[level])
                base, after = float(x[0.0].mean()), float(x[level].mean())
                if rule == "half":
                    oks.append(bool(lo > 0 and after <= 0.5 * base))
                else:  # spadek mniejszy niz o jedna czwarta: srednia i gorna granica
                    oks.append(bool(after > 0.75 * base and hi < 0.25 * base))
                out.append(f"{g}/{det}: {base:.3f}->{after:.3f}")
                rows.append(dict(level=level, dataset=g, detector=det, base=base, after=after, drop=m, lo=lo, hi=hi))
        verdict(h, None if None in oks else all(oks), "; ".join(out))
    pd.DataFrame(rows).to_csv(RES / "r31_c_drops.csv", index=False)


def block_d():
    d = read("d")
    n = d.groupby(["dataset", "config"]).seed.nunique()
    assert len(n) == 12 and (n == 10).all(), f"blok D niepelny: {n.to_dict()}"
    g = d.groupby(["dataset", "config", "calibration", "detector", "scenario"]).fpr.mean() * 1000
    s = g.groupby(["dataset", "config", "calibration", "detector"]).agg(["min", "max"]).round(2)
    s["holds"] = (s["min"] >= 0.5) & (s["max"] <= 2)
    s.to_csv(RES / "r31_d_summary.csv")


def main():
    for f in (block_a, block_b, block_c, block_d):
        try:
            f()
        except (ValueError, KeyError, AssertionError, AttributeError) as e:
            print(f"[r31] {f.__name__}: nierozstrzygniety ({type(e).__name__}: {e})")
    v = pd.DataFrame(VERDICTS)
    v.to_csv(RES / "r31_verdicts.csv", index=False)
    print(v.to_string(index=False))


if __name__ == "__main__":
    main()
