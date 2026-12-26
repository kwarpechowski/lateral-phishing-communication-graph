"""Analysis of run_ablation_noise.py and post hoc re-analysis of round 5 (PLAN.md Wpis 20; descriptive, not
pre-registered). Writes results/ablation_noise_summary.json. Threshold: first 0.5 crossing, linear interpolation, as in
bootstrap_round5.py; CI of the mean over landscapes from a two-level bootstrap (B = 1000)."""

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bootstrap_round5 import GRID, RHOS, SEEDS, interp, ols  # noqa: E402

RES = os.path.join(HERE, "results")


def cube(d, col):
    """landscape x bias x seed array"""
    d = d.sort_values(["landscape_seed", "b_over_delta", "run_seed"])
    n = d.run_seed.nunique()
    a = d[col].to_numpy(float).reshape(len(SEEDS), len(GRID), n)
    return a


def mean_b(a, rng=None):
    if rng is not None:
        a = a[rng.integers(0, len(a), len(a))]
        n = a.shape[2]
        a = np.stack([[row[rng.integers(0, n, n)] for row in x] for x in a])
    v = [interp(GRID, p) for p in a.mean(axis=2)]
    return float(np.nanmean(v)), int(np.isnan(v).sum())


def main():
    d = pd.read_csv(os.path.join(RES, "ablation_noise_runs.csv"))
    r5 = pd.read_csv(os.path.join(RES, "round5_runs.csv"))
    A = r5[r5.experiment == "5A"]
    out = {}
    k = ["landscape_seed", "rho", "b_over_delta", "run_seed"]
    for c, g in (("base", "nogate"), ("base_g", "gate")):
        m = d[d.condition == c].merge(A[A.condition == g], on=k, suffixes=("", "_r5"))
        out[f"reproduces_round5_{g}"] = [int((m.fixated == m.fixated_r5).sum()), len(m)]
    rng = np.random.default_rng(2026)
    out["bstar"] = {}
    for c in d.condition.unique():
        for rho in RHOS:
            s = d[(d.condition == c) & (d.rho == rho)]
            for col, tag in (("fixated", "window30"), ("final_is_target", "final")):
                a = cube(s, col)
                est, cens = mean_b(a)
                b = [mean_b(a, rng)[0] for _ in range(1000)] if tag == "window30" else None
                out["bstar"][f"{c}|{rho}|{tag}"] = {"mean": est, "censored": cens,
                                                    **({"ci": [float(x) for x in np.nanpercentile(b, [2.5, 97.5])]} if b else {})}
    at = d[(d.b_over_delta == 1.0)]
    out["leader_at_delta"] = {f"{c}|{rho}": {q: float(g[q].mean()) for q in ("top_excess", "top_tests", "target_tests", "n_genuine", "gate_retests")}
                              for (c, rho), g in at.groupby(["condition", "rho"])}
    cl = A[(A.b_over_delta == 0) & (A.condition == "nogate")]
    out["clean_round5"] = {str(rho): {"n": len(g), "converged": float(g.converged.mean()), "local_opt": float(g[g.converged].fav_is_local_opt.mean())}
                           for rho, g in cl.groupby("rho")}
    ng = A[(A.condition == "nogate") & (A.b_over_delta > 0) & (A.b_over_delta != 1.0)].copy()
    ng["gap_run"] = 1 - ng.discovery_loss / ng.delta
    out["per_run"] = {}
    for rho, g in ng.groupby("rho"):
        out["per_run"][str(rho)] = {"acc_trained": float(((g.b_over_delta > g.gap_run) == g.fixated).mean()),
                                    "acc_delta": float(((g.b_over_delta > 1) == g.fixated).mean()), "n": len(g)}
    low = ng[(ng.b_over_delta < 1) & (ng.rho <= 2)]
    hi = low.b_over_delta > low.gap_run
    out["below_delta_rho_le_2"] = {"above_trained": [float(low[hi].fixated.mean()), int(hi.sum())], "below_trained": [float(low[~hi].fixated.mean()), int((~hi).sum())]}
    # how hard is "slope one, r >= 0.80" to fail with a grid in multiples of Delta?
    B5 = r5[r5.experiment == "5B"]
    cells = B5.groupby(["landscape_seed", "target_rank"]).delta.first()
    real = {i: interp(GRID, g.groupby("b_over_delta").fixated.mean().reindex(GRID).to_numpy()) for i, g in B5.groupby(["landscape_seed", "target_rank"])}
    ratio = np.array([real[i] for i in cells.index])
    out["round5B"] = {"ratio_min": float(ratio.min()), "ratio_max": float(ratio.max()), "censored": int(np.isnan(ratio).sum()),
                      "delta_min": float(cells.min()), "delta_max": float(cells.max())}
    D, land = cells.to_numpy(), cells.index.get_level_values(0).to_numpy()
    sl, rr = [], []
    for _ in range(5000):
        b = rng.uniform(0.6, 1.6, len(D)) * D
        dm, bm = D.copy(), b.copy()
        for ls in SEEDS:
            w = land == ls
            dm[w] -= D[w].mean()
            bm[w] -= b[w].mean()
        sl.append(float((dm * bm).sum() / (dm ** 2).sum()))
        rr.append(np.corrcoef(D, b)[0, 1])
    out["random_grid"] = {"slope_mean": float(np.mean(sl)), "slope_95": [float(x) for x in np.percentile(sl, [2.5, 97.5])],
                          "r_ge_0.80": float(np.mean(np.array(rr) >= 0.8))}
    nb = {(ls, rho): interp(GRID, g.groupby("b_over_delta").fixated.mean().reindex(GRID).to_numpy())
          for (ls, rho), g in A[A.condition == "nogate"].groupby(["landscape_seed", "rho"])}
    v = np.array(list(nb.values()))
    out["crossed"] = {"in_0.7_1.4": int(((v >= 0.7) & (v <= 1.4)).sum()), "in_0.7_1.3": int(((v >= 0.7) & (v <= 1.3)).sum()),
                      "below_first_grid_point": {f"{a}|{b}": float(x) for (a, b), x in nb.items() if x < 0.6}}
    c71 = A[(A.condition == "nogate") & (A.landscape_seed == 71) & (A.rho <= 1)].groupby(["rho", "b_over_delta"]).fixated.mean()
    out["landscape71"] = {f"{a}|{b}": float(x) for (a, b), x in c71.items()}
    json.dump(out, open(os.path.join(RES, "ablation_noise_summary.json"), "w", encoding="utf-8"), indent=1)
    for n in ("reproduces_round5_nogate", "reproduces_round5_gate", "clean_round5", "per_run", "below_delta_rho_le_2", "round5B", "random_grid", "crossed", "landscape71"):
        print(n, json.dumps(out[n]))
    for c in d.condition.unique():
        print(c, " ".join(f"{rho}:{out['bstar'][f'{c}|{rho}|window30']['mean']:.2f}/{out['bstar'][f'{c}|{rho}|final']['mean']:.2f}[{out['bstar'][f'{c}|{rho}|window30']['ci'][0]:.2f},{out['bstar'][f'{c}|{rho}|window30']['ci'][1]:.2f}]c{out['bstar'][f'{c}|{rho}|window30']['censored']}" for rho in RHOS))
    for q in ("base|2.0", "base|3.0", "base|4.0", "base_g|2.0", "base_g|3.0", "base_g|4.0", "genuine_exact|4.0", "genuine_exact_g|3.0", "genuine_exact_g|4.0"):
        print(q, {a: round(b, 2) for a, b in out["leader_at_delta"][q].items()})


if __name__ == "__main__":
    main()
