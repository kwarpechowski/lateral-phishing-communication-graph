# -*- coding: utf-8 -*-
"""R16/J1: kontrole permutacji czasu na prawdziwych grafach — różnica
(model − wersja permutowana) z 95% CI (sparany bootstrap po seedach).

Wejście (per-seed, pary gnn_temporal/gnn_temporal_fullperm i
tab_ctx/tab_ctx_fullperm):
* exp_cascade_realtime_enron_full_perseed.csv  (Enron, full-density)
* exp_cascade_realgraphs_temporal_perseed.csv  (SNAP, full-density, adaptive)
* exp_cascade_realgraphs_perseed.csv          (SNAP, matched core, blast/stealthy)
Wyjście: code/results/a_perm_ci.csv
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"
RNG = np.random.default_rng(0)
N_BOOT = 5000
PAIRS = {"gnn_temporal": "gnn_temporal_fullperm", "tab_ctx": "tab_ctx_fullperm"}


def paired_ci(d):
    bs = np.array([RNG.choice(d, len(d), replace=True).mean() for _ in range(N_BOOT)])
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def process(df, protocol):
    rows = []
    if "detector" not in df.columns and "model" in df.columns:
        df = df.rename(columns={"model": "detector"})  # matched-core perseed
    keycols = [c for c in ("dataset", "regime", "timing") if c in df.columns]
    for keys, g in df.groupby(keycols):
        if not isinstance(keys, tuple):
            keys = (keys,)
        meta = dict(zip(keycols, keys))
        for m, p in PAIRS.items():
            a = g[g.detector == m].sort_values("seed").auc.to_numpy()
            b = g[g.detector == p].sort_values("seed").auc.to_numpy()
            if len(a) == 0 or len(a) != len(b):
                continue
            d = a - b
            lo, hi = paired_ci(d)
            rows.append(
                dict(
                    protocol=protocol,
                    **meta,
                    detector=m,
                    perm=p,
                    n=len(d),
                    mean_diff=round(float(d.mean()), 4),
                    ci_lo=round(lo, 4),
                    ci_hi=round(hi, 4),
                    order_dependent=lo > 0,
                )
            )
            print(
                f"{protocol} {meta} {m}: d={d.mean():+.3f} CI[{lo:+.3f},{hi:+.3f}] "
                f"order_dep={lo > 0}",
                flush=True,
            )
    return rows


def main():
    rows = []
    rows += process(
        pd.read_csv(RESULTS / "exp_cascade_realtime_enron_full_perseed.csv"),
        "Enron full-density",
    )
    rows += process(
        pd.read_csv(RESULTS / "exp_cascade_realgraphs_temporal_perseed.csv"),
        "SNAP full-density",
    )
    # combined perseed ma oba grafy; pliki per-dataset sa nadzbiorem — pomijamy (dedup)
    rows += process(
        pd.read_csv(RESULTS / "exp_cascade_realgraphs_perseed.csv"), "SNAP matched core"
    )
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS / "a_perm_ci.csv", index=False)
    print("->", RESULTS / "a_perm_ci.csv")
    print(
        "order-dependent (CI>0):",
        out[out.order_dependent][
            ["protocol", "regime", "timing", "detector"]
        ].to_string(index=False),
    )


if __name__ == "__main__":
    main()
