# -*- coding: utf-8 -*-
"""R14-D: wybór konfiguracji strojenia wg teorii pracy D (Kuraś et al.,
"Seed noise makes neural model search a selection problem").

Blisko optimum różnice konfiguracji < 1 odchylenie standardowe seeda, więc żal
selekcji dominuje odkrycie; wysyłka maksimum średniej = winner's curse. Procedura:

1. LCB: dla każdej konfiguracji mean - t95*sd/sqrt(n) po seedach walidacyjnych;
   ranking po LCB, nie po średniej.
2. Evidence gate: top-2 po LCB (i top-2 po średniej) porównane sparowanym
   bootstrapem po seedach; jeśli CI różnicy przecina 0 -> remis.
3. Remis (albo brak istotnej przewagi nad konfiguracją DOMYŚLNĄ) -> zostajemy
   przy domyślnej (mniej odstępstw od bazowego protokołu).
4. Re-test finalistów (remedy z D): finaliści (top-2 LCB) dodatkowo na seedach
   105-109; porównanie na 100-109 (10 seedów). [odstępstwo 4 w PREREG]

Wejście: code/results/r14_tune_perseed.csv (+ opcjonalnie r14_retest_perseed.csv).
Wyjście: raport na stdout + code/results/r14_selection.json (wybrana konfiguracja
per detektor + uzasadnienie).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
RESULTS = CODE / "results"
RNG = np.random.default_rng(0)

DEFAULTS = {  # wartości bazowe z kodu (PREREG B4)
    "gnn": "gnn_dim24_lr0.01_ep200",
    "ctx": "ctx_leaves31_est200",
    "compa": "compa_leaves31_est200",
}


def _lcb(vals, n_boot=5000):
    vals = np.asarray(vals, dtype=float)
    # t-rozkład, n-1 stopni swobody, 95% (jak w D: lower confidence bound)
    from scipy import stats

    if len(vals) < 2:
        return float(vals.mean()), float(vals.mean())
    m = vals.mean()
    half = stats.t.ppf(0.975, len(vals) - 1) * vals.std(ddof=1) / np.sqrt(len(vals))
    return float(m - half), float(m)


def _paired_boot_diff(a, b, n_boot=5000):
    """CI różnicy par (te same seedy) metodą bootstrap."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    bs = np.array([RNG.choice(d, len(d), replace=True).mean() for _ in range(n_boot)])
    return (
        float(np.percentile(bs, 2.5)),
        float(np.percentile(bs, 97.5)),
        float(d.mean()),
    )


def main():
    df = pd.read_csv(RESULTS / "r14_tune_perseed.csv")
    # doklej re-test finalistów (seeds 105-109) jeśli jest
    retest = RESULTS / "r14_retest_perseed.csv"
    if retest.exists():
        df = pd.concat([df, pd.read_csv(retest)], ignore_index=True)
    out = {}
    for det in ("gnn", "ctx", "compa"):
        sub = df[df.config.str.startswith(det + "_")]
        stats = {}
        for cfg, g in sub.groupby("config"):
            seeds = sorted(g.seed)
            vals = g.sort_values("seed").auc.to_numpy()
            lcb, mean = _lcb(vals)
            stats[cfg] = dict(
                lcb=round(lcb, 4),
                mean=round(mean, 4),
                sd=round(float(np.std(vals, ddof=1)), 4),
                n=len(vals),
                seeds=seeds,
            )
        by_lcb = sorted(stats.items(), key=lambda kv: -kv[1]["lcb"])
        by_mean = sorted(stats.items(), key=lambda kv: -kv[1]["mean"])
        # evidence gate: top-2 LCB sparowanym bootstrapem
        (c1, s1), (c2, s2) = by_lcb[0], by_lcb[1]
        common = sorted(set(s1["seeds"]) & set(s2["seeds"]))
        a = (
            sub[(sub.config == c1) & sub.seed.isin(common)]
            .sort_values("seed")
            .auc.to_numpy()
        )
        b = (
            sub[(sub.config == c2) & sub.seed.isin(common)]
            .sort_values("seed")
            .auc.to_numpy()
        )
        lo, hi, dmean = _paired_boot_diff(a, b)
        tie = lo < 0 < hi
        # remis lub brak istotnej przewagi nad domyślną -> domyślna
        dflt = DEFAULTS[det]
        if tie:
            chosen, why = (
                dflt,
                f"remis top-2 LCB ({c1} vs {c2}, d={dmean:+.4f}, CI[{lo:+.4f},{hi:+.4f}]) — zostaje domyślna",
            )
        else:
            # przewaga nad domyślną (jesli domyślna w gridzie)
            if dflt in stats:
                common_d = sorted(set(s1["seeds"]) & set(stats[dflt]["seeds"]))
                a2 = (
                    sub[(sub.config == c1) & sub.seed.isin(common_d)]
                    .sort_values("seed")
                    .auc.to_numpy()
                )
                dd = (
                    sub[(sub.config == dflt) & sub.seed.isin(common_d)]
                    .sort_values("seed")
                    .auc.to_numpy()
                )
                lo2, hi2, dm2 = _paired_boot_diff(a2, dd)
                if lo2 < 0 < hi2:
                    chosen, why = (
                        dflt,
                        f"{c1} nie bije domyślnej istotnie (d={dm2:+.4f}, CI[{lo2:+.4f},{hi2:+.4f}]) — zostaje domyślna",
                    )
                else:
                    chosen, why = (
                        c1,
                        f"{c1} LCB-best i istotnie > domyślna (d={dm2:+.4f}, CI[{lo2:+.4f},{hi2:+.4f}])",
                    )
            else:
                chosen, why = (
                    c1,
                    f"{c1} LCB-best, istotnie > {c2} (d={dmean:+.4f}, CI[{lo:+.4f},{hi:+.4f}])",
                )
        out[det] = dict(
            chosen=chosen,
            why=why,
            top5_lcb=[(c, s["lcb"]) for c, s in by_lcb[:5]],
            top5_mean=[(c, s["mean"]) for c, s in by_mean[:5]],
            winner_mean_vs_lcb=(by_mean[0][0], by_lcb[0][0]),
        )
        print(f"== {det}: chosen={chosen}\n   {why}")
        print(f"   top5 LCB: {[(c, s['lcb']) for c, s in by_lcb[:5]]}")
    (RESULTS / "r14_selection.json").write_text(
        json.dumps(out, indent=2), encoding="utf-8"
    )
    print("-> r14_selection.json")


if __name__ == "__main__":
    main()
