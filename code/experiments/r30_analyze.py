"""R30: podsumowania i werdykty. Uzycie (z code/): .venv-r18/bin/python experiments/r30_analyze.py

Ziarno 99 (proba kodu) jest pomijane. Brakujaca komorka = hipoteza nierozstrzygnieta, nie spelniona."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "experiments"))
from r24_analyze import boot  # noqa: E402

RES = CODE / "results"
PARTS = RES / "r30_parts"
VERDICTS: list = []


def read(block):
    fs = [f for f in sorted(PARTS.glob(f"{block}_*.csv")) if not f.stem.endswith("_seed99")]
    fs = [f for f in fs if f.stem.split("_")[0] == block]
    return pd.concat([pd.read_csv(f, dtype={"regime": str, "rezym": str}) for f in fs], ignore_index=True)


def verdict(h, ok, detail):
    VERDICTS.append(dict(hipoteza=h, spelniona={True: "tak", False: "NIE", None: "nierozstrzygnieta"}[ok],
                         szczegoly=detail))


def gate3_summary(d, cell, runs):
    """Na komorke i regim: srednia, 95% CI, odsetek przebiegow w pasmie, udzial kampanii z CI."""
    rows = []
    for key, g in d.groupby(cell, sort=True):
        n_rows = len(g)
        g = g[g.fpr.notna()]
        # regula z prerejestracji: komorka rozstrzygalna przy komplecie wierszy i co najmniej 3/4 przebiegow
        if n_rows != runs or len(g) < 0.75 * runs:
            continue
        f = g.fpr * 1000
        m, lo, hi, _p, _n = boot(f)
        s = g.share.dropna()
        sm, slo, shi, _p2, sn = boot(s) if len(s) > 1 else (np.nan,) * 4 + (len(s),)
        rows.append(dict(zip(cell, key), fpr=round(float(m), 3), fpr_lo=round(float(lo), 3),
                         fpr_hi=round(float(hi), 3), in_band=round(float(((f >= 0.5) & (f <= 2)).mean()), 3),
                         share=round(float(sm), 4), share_lo=round(float(slo), 4), share_hi=round(float(shi), 4),
                         share_runs=sn, n_legit=round(float(g.n_legit.mean())),
                         n_attack=round(float(g.n_attack.mean()), 1), runs=len(g),
                         windows=int(g.week.nunique()) if "week" in g else None))
    return pd.DataFrame(rows)


def holds(s, **sel):
    g = s
    for k, v in sel.items():
        g = g[g[k] == v]
    if not len(g):
        return None, "brak rozstrzygalnych komorek"
    ok = bool(((g.fpr >= 0.5) & (g.fpr <= 2)).all())
    return ok, f"{g.fpr.min():.2f}-{g.fpr.max():.2f} ({len(g)} rezimow)"


def block_a():
    s = gate3_summary(read("a"), ["level", "calibration", "detector", "regime"], 40)
    s.to_csv(RES / "r30_a_summary.csv", index=False)
    for h, level, det in (("H30-A1", 60, "hop1"), ("H30-A2", 600, "ctx"), ("H30-A3", 600, "compa")):
        g = s[(s.level == level) & (s.calibration == "rolling") & (s.detector == det)]
        if len(g) != 5:
            verdict(h, None, f"{len(g)}/5 rezimow")
            continue
        verdict(h, *holds(s, level=level, calibration="rolling", detector=det))


def block_b():
    s = gate3_summary(read("b"), ["dataset", "calibration", "detector", "rezym"], 40)
    s.to_csv(RES / "r30_b_summary.csv", index=False)
    main = ("enron", "eu_temporal")
    for h, det in (("H30-B1", "compa"), ("H30-B2", "ctx")):
        res = {}
        for g in main:
            x = s[(s.dataset == g) & (s.calibration == "rolling") & (s.detector == det)]
            res[g] = holds(s, dataset=g, calibration="rolling", detector=det) if len(x) == 4 else (None, f"{len(x)}/4")
        oks = [r[0] for r in res.values()]
        verdict(h, None if None in oks else all(oks), "; ".join(f"{g}: {r[1]}" for g, r in res.items()))
    worst, names, complete = [], [], True
    for g in main:
        for cal in ("rolling",):
            for det in ("hop1", "ctx", "compa"):
                x = s[(s.dataset == g) & (s.calibration == cal) & (s.detector == det)]
                complete &= len(x) == 4
                if len(x) == 4 and holds(s, dataset=g, calibration=cal, detector=det)[0]:
                    names.append(f"{g}/{cal}/{det}")
                    worst += [(r.share_hi, f"{g}/{cal}/{det}/{r.rezym}") for r in x.itertuples()
                              if r.rezym.startswith("stealthy")]
    if not complete or not worst:
        verdict("H30-B3", None, "brak kompletu lub zadna konfiguracja nie trzyma budzetu")
    else:
        hi, where = max(worst)
        verdict("H30-B3", bool(hi <= 0.5), f"trzymaja: {', '.join(names)}; najwyzsza gorna granica {hi:.3f} ({where})")


def paired(d, idx, a, b):
    w = d.pivot_table(index=idx, columns="detector", values="auc")
    m, lo, hi, _p, n = boot(w[a] - w[b])
    return float(m), float(lo), float(hi), n


def better_volume(d):
    m = d.groupby("detector").auc.mean()
    return "compa" if m["compa"] >= m["compa_w"] else "compa_w"


def block_c():
    d = read("c")
    d.groupby(["dataset", "rezym", "detector"])[["auc", "sens", "n_attack", "att_train", "att_test"]].mean().round(
        4).to_csv(RES / "r30_c_summary.csv")
    for h, kind in (("H30-C1", "mass001"), ("H30-C2", "mimic")):
        out, oks = [], []
        for g in ("enron", "eu_temporal", "college"):
            x = d[(d.dataset == g) & (d.rezym == kind)]
            if x.seed.nunique() != 20:
                oks.append(None)
                out.append(f"{g}: brak")
                continue
            vol = better_volume(x)
            m, lo, hi, n = paired(x, "seed", vol, "tab_ctx")
            oks.append(None if n < 20 else (lo > 0 if h == "H30-C1" else hi < 0.05))
            out.append(f"{g}: {vol}-ctx {m:+.3f} [{lo:+.3f}, {hi:+.3f}] n={n}")
        verdict(h, None if None in oks else all(oks), "; ".join(out))


def block_c3():
    d = read("c3")
    d.groupby(["timing", "K", "detector"])[["auc", "att_test", "rhythm_attack"]].mean().round(4).to_csv(
        RES / "r30_c3_summary.csv")
    out, oks = [], []
    for t in ("det", "emp2"):
        for K in (1, 2):
            x = d[(d.timing == t) & (d.K == K)]
            if x.seed.nunique() != 20:
                oks.append(None)
                out.append(f"{t} K{K}: brak")
                continue
            m, lo, hi, n = paired(x, "seed", "hop1", "compa")
            oks.append(None if n < 20 else hi < 0.05)
            out.append(f"{t} K{K}: {m:+.3f} [{lo:+.3f}, {hi:+.3f}] n={n}")
    verdict("H30-C3", None if None in oks else all(oks), "; ".join(out))


def main():
    for f in (block_a, block_b, block_c, block_c3):
        try:
            f()
        except (ValueError, KeyError, AssertionError) as e:  # brakujacy blok nie blokuje pozostalych
            print(f"[r30] {f.__name__}: nierozstrzygniety ({type(e).__name__}: {e})")
    v = pd.DataFrame(VERDICTS)
    v.to_csv(RES / "r30_verdicts.csv", index=False)
    print(v.to_string(index=False))


if __name__ == "__main__":
    main()
