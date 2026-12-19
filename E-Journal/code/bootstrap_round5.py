"""Analysis of round 5 (PLAN.md Wpis 12; frozen method). Reads results/round5_runs.csv,
writes results/round5_bootstrap.json. No new runs.
Two-level bootstrap (B=2000): landscapes with replacement, then runs within each grid cell.
"""

import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
B = 2000
GRID = [0.0, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6]
RHOS = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
RANKS = [5, 10, 15, 25, 40]
SEEDS = [11, 23, 37, 5, 53, 71]


def interp(xs, ps, level=0.5):
    pairs = list(zip(xs, ps))
    for (x0, p0), (x1, p1) in zip(pairs, pairs[1:]):
        if p1 == p0:
            continue
        if min(p0, p1) <= level <= max(p0, p1):
            return x0 + (level - p0) / (p1 - p0) * (x1 - x0)
    return float("nan")  # censored / never crosses


def load():
    cells, meta = {}, {}
    with open(os.path.join(RES, "round5_runs.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            key = (r["experiment"], int(r["landscape_seed"]), float(r["rho"]), int(r["target_rank"]), r["condition"])
            cells.setdefault(key, {}).setdefault(float(r["b_over_delta"]), []).append(
                (r["fixated"] == "True", float(r["discovery_loss"])))
            meta[key] = float(r["delta"])
    out = {}
    for key, byb in cells.items():
        fx = np.array([[f for f, _ in byb[b]] for b in GRID], dtype=float)
        dl = np.mean([d for b in GRID if b > 0 for _, d in byb[b]])
        out[key] = {"fix": fx, "delta": meta[key], "dl": float(dl)}
    return out


def bstar(c, rng=None):
    fx = c["fix"]
    if rng is None:
        p = fx.mean(axis=1)
    else:
        n = fx.shape[1]
        p = np.array([row[rng.integers(0, n, n)].mean() for row in fx])
    return interp([b * c["delta"] for b in GRID], p)


def ols(x, y):
    x, y = np.asarray(x), np.asarray(y)
    ok = ~(np.isnan(x) | np.isnan(y))
    x, y = x[ok], y[ok]
    return float(np.sum((x - x.mean()) * (y - y.mean())) / np.sum((x - x.mean()) ** 2))


def stats(C, lands, rng=None):
    s = {}
    # 5A
    xs, ys = [], []
    drop = {rho: [] for rho in RHOS}
    for ls in lands:
        for rho in RHOS:
            ng = C[("5A", ls, rho, 15, "nogate")]
            g = C[("5A", ls, rho, 15, "gate")]
            bn, bg = bstar(ng, rng), bstar(g, rng)
            xs.append(rho)
            ys.append(bn / ng["delta"])
            drop[rho].append((bn - bg) / ng["delta"])
    s["slope_rho"] = ols(xs, ys)
    for rho in RHOS:
        s[f"drop_{rho}"] = float(np.nanmean(drop[rho]))
    # 5B: within-landscape slope of b* on Delta
    dx, dy = [], []
    for ls in lands:
        d = [C[("5B", ls, 1.0, tr, "nogate")]["delta"] for tr in RANKS]
        b = [bstar(C[("5B", ls, 1.0, tr, "nogate")], rng) for tr in RANKS]
        d, b = np.array(d), np.array(b)
        ok = ~np.isnan(b)
        dx += list(d[ok] - d[ok].mean())
        dy += list(b[ok] - b[ok].mean())
    s["slope_delta"] = ols(dx, dy)
    return s


def main():
    C = load()
    point = stats(C, SEEDS)
    rng = np.random.default_rng(2026)
    boots = []
    for _ in range(B):
        lands = list(rng.choice(SEEDS, size=len(SEEDS), replace=True))
        boots.append(stats(C, lands, rng))
    ci = {k: [float(np.nanpercentile([b[k] for b in boots], 2.5)),
              float(np.nanpercentile([b[k] for b in boots], 97.5))] for k in point}
    cellsA, cellsB = [], []
    for ls in SEEDS:
        for rho in RHOS:
            ng, g = C[("5A", ls, rho, 15, "nogate")], C[("5A", ls, rho, 15, "gate")]
            bn, bg = bstar(ng), bstar(g)
            cellsA.append({"landscape_seed": ls, "rho": rho, "delta": ng["delta"],
                           "bstar_nogate": bn, "bstar_gate": bg,
                           "bstar_over_delta": bn / ng["delta"], "gate_over_delta": bg / ng["delta"],
                           "discovery_loss": ng["dl"], "deltaT_over_delta": 1 - ng["dl"] / ng["delta"],
                           "censored_nogate": bool(np.isnan(bn)), "censored_gate": bool(np.isnan(bg))})
        for tr in RANKS:
            c = C[("5B", ls, 1.0, tr, "nogate")]
            b = bstar(c)
            cellsB.append({"landscape_seed": ls, "target_rank": tr, "delta": c["delta"], "bstar": b,
                           "bstar_over_delta": b / c["delta"], "censored": bool(np.isnan(b))})
    okA = [c for c in cellsA if not c["censored_nogate"]]
    h7a = sum(0.7 <= c["bstar_over_delta"] <= 1.4 for c in okA)
    low = [c for c in okA if c["rho"] <= 2.0]
    h7d = sum(abs(c["bstar_over_delta"] - c["deltaT_over_delta"]) <= 0.10 for c in low)
    okB = [c for c in cellsB if not c["censored"]]
    rB = float(np.corrcoef([c["delta"] for c in okB], [c["bstar"] for c in okB])[0, 1])
    verdict = {
        "H7a": {"in_range": h7a, "of": 36, "pass": h7a >= 30},
        "H7b": {"slope": point["slope_rho"], "ci": ci["slope_rho"], "pass": ci["slope_rho"][0] > 0},
        "H7c": {str(r): {"drop": point[f"drop_{r}"], "ci": ci[f"drop_{r}"]} for r in RHOS},
        "H7d": {"within_0.10": h7d, "of": len(low), "share": h7d / len(low), "pass": h7d / len(low) >= 0.70},
        "H8a": {"slope": point["slope_delta"], "ci": ci["slope_delta"],
                "pass": ci["slope_delta"][0] <= 1 <= ci["slope_delta"][1] and ci["slope_delta"][0] > 0},
        "H8b": {"r": rB, "n": len(okB), "pass": rB >= 0.80},
    }
    h7c = verdict["H7c"]
    verdict["H7c"]["pass"] = (h7c["3.0"]["ci"][0] > 0 and h7c["4.0"]["ci"][0] > 0
                              and all(h7c[str(r)]["ci"][0] <= 0 <= h7c[str(r)]["ci"][1] for r in (0.5, 1.0)))
    out = {"B": B, "method": "PLAN.md Wpis 12", "verdict": verdict, "cells_5A": cellsA, "cells_5B": cellsB}
    with open(os.path.join(RES, "round5_bootstrap.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=lambda o: o.item())
    print(json.dumps(verdict, indent=1, default=lambda o: o.item()))


if __name__ == "__main__":
    main()
