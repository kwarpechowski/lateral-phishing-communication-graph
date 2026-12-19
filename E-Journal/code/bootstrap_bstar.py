"""Bootstrap-CI for b* (PLAN.md, Wpis 9; frozen method, B=2000).
Reads round4_runs.csv + round4_summary.json, writes round4_bootstrap.json
and fig6_preflight_ci.png. No new runs.
"""

import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")

B = 2000
GRID = [0.0, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6]


def interp(xs, ps, level=0.5):
    pairs = sorted(zip(xs, ps))
    for (x0, p0), (x1, p1) in zip(pairs, pairs[1:]):
        if p1 == p0:
            continue
        if min(p0, p1) <= level <= max(p0, p1):
            t = (level - p0) / (p1 - p0)
            return x0 + t * (x1 - x0)
    return pairs[-1][0]


def main():
    rows = list(
        csv.DictReader(open(os.path.join(RESULTS, "round4_runs.csv"), encoding="utf-8"))
    )
    for r in rows:
        r["b_over_delta"] = float(r["b_over_delta"])
        r["delta"] = float(r["delta"])
        r["fixated"] = r["fixated"] == "True"
    summ = json.load(
        open(os.path.join(RESULTS, "round4_summary.json"), encoding="utf-8")
    )
    d_over_s = {
        e["landscape_seed"]: e["delta_over_sigma"] for e in summ["per_landscape"]
    }

    rng = np.random.default_rng(99)
    out = []
    for ls_seed in sorted({int(r["landscape_seed"]) for r in rows}):
        for cond in ("nogate", "gate"):
            base = [
                r
                for r in rows
                if int(r["landscape_seed"]) == ls_seed and r["condition"] == cond
            ]
            if not base:
                continue
            delta = base[0]["delta"]
            cells = [
                np.array(
                    [1 if r["fixated"] else 0 for r in base if r["b_over_delta"] == bod]
                )
                for bod in GRID
            ]
            point = interp([bod * delta for bod in GRID], [c.mean() for c in cells])
            bs, censored = [], 0
            for _ in range(B):
                probs = []
                for cell in cells:
                    idx = rng.integers(0, len(cell), len(cell))
                    probs.append(cell[idx].mean())
                val = interp([bod * delta for bod in GRID], probs)
                if probs[-1] < 0.5:
                    censored += 1
                bs.append(val)
            lo, hi = np.percentile(bs, [2.5, 97.5])
            entry = {
                "landscape_seed": ls_seed,
                "condition": cond,
                "rho": float(base[0]["rho"]),
                "delta": delta,
                "bstar_point": round(point, 3),
                "bstar_lo": round(float(lo), 3),
                "bstar_hi": round(float(hi), 3),
                "censored_frac": round(censored / B, 3),
            }
            out.append(entry)
            print(entry)

    paired = []
    for ls_seed in sorted({int(r["landscape_seed"]) for r in rows}):
        dd = {e["condition"]: e for e in out if e["landscape_seed"] == ls_seed}
        d = round(dd["nogate"]["bstar_point"] - dd["gate"]["bstar_point"], 3)
        paired.append(
            {
                "landscape_seed": ls_seed,
                "rho": dd["nogate"]["rho"],
                "bstar_drop_point": d,
                "covers_zero": (dd["nogate"]["bstar_lo"] - dd["gate"]["bstar_hi"])
                <= 0
                <= (dd["nogate"]["bstar_hi"] - dd["gate"]["bstar_lo"]),
            }
        )
    json.dump(
        {"B": B, "grid": GRID, "per_landscape": out, "paired": paired},
        open(os.path.join(RESULTS, "round4_bootstrap.json"), "w", encoding="utf-8"),
        indent=2,
    )
    print("\npaired drops (nogate - gate):")
    for p in paired:
        print(p)

    # ---- fig6 with bootstrap CI error bars ----
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    ok = [e for e in out if e["condition"] == "nogate" and e["censored_frac"] < 0.5]
    xs, ys, ylo, yhi = [], [], [], []
    for e in ok:
        sigma = e["delta"] / d_over_s[e["landscape_seed"]]
        xs.append(d_over_s[e["landscape_seed"]])
        ys.append(e["bstar_point"] / sigma)
        ylo.append((e["bstar_point"] - e["bstar_lo"]) / sigma)
        yhi.append((e["bstar_hi"] - e["bstar_point"]) / sigma)
    ax.errorbar(
        xs,
        ys,
        yerr=[ylo, yhi],
        fmt="o",
        c="#1f77b4",
        capsize=3,
        label="measured $b^{*}/\\sigma$ (95% boot CI)",
    )
    for e, x, y in zip(ok, xs, ys):
        ax.annotate(
            f"$\\rho$={e['rho']:.1f}",
            (x, y),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=8,
        )
    lim = [0, max(xs + ys) * 1.15]
    ax.plot(lim, lim, "--", c="gray", lw=1, label="theory $b^{*}=\\Delta$")
    ax.set_xlabel("$\\Delta/\\sigma$ (gap over noise)")
    ax.set_ylabel("$b^{*}/\\sigma$ (measured threshold)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig6_preflight_ci.png"), dpi=160)
    print("\nfig6_preflight_ci.png saved")


if __name__ == "__main__":
    main()
