"""Run round 4 (H5 rho-scan, H6 stabilization) + figures 6-7.
Usage:  python run_round4.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e_loop.round4 import run_round4

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def figures(per_land):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # ---- Fig 6: b*/sigma vs Delta/sigma (pre-flight diagonal) ----
    fig, ax = plt.subplots(figsize=(5.0, 4.4))
    ok = [e for e in per_land if not e["nogate_censored"]]
    cens = [e for e in per_land if e["nogate_censored"]]
    ax.plot(
        [e["delta_over_sigma"] for e in ok],
        [e["nogate_bstar_over_sigma"] for e in ok],
        "o",
        c="#1f77b4",
        label="measured $b^{*}/\\sigma$",
    )
    for e in ok:
        ax.annotate(
            f"$\\rho$={e['rho']}",
            (e["delta_over_sigma"], e["nogate_bstar_over_sigma"]),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=8,
        )
    if cens:
        ax.plot(
            [e["delta_over_sigma"] for e in cens],
            [e["nogate_bstar_over_sigma"] for e in cens],
            "x",
            c="gray",
            label="censored ($b^{*}\\geq$ grid max)",
        )
    lim = [
        0,
        max(
            [e["delta_over_sigma"] for e in per_land]
            + [e["nogate_bstar_over_sigma"] for e in per_land]
        )
        * 1.15,
    ]
    ax.plot(lim, lim, "--", c="gray", lw=1, label="theory $b^{*}=\\Delta$")
    ax.set_xlabel("$\\Delta/\\sigma$ (gap over noise)")
    ax.set_ylabel("$b^{*}/\\sigma$ (measured threshold)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig6_preflight.png"), dpi=160)
    plt.close(fig)

    # ---- Fig 7: mobility drop vs b* drop (stabilization mechanism) ----
    fig, ax = plt.subplots(figsize=(5.0, 4.4))
    ax.plot(
        [e["mob_drop"] for e in per_land],
        [e["bstar_drop"] for e in per_land],
        "o",
        c="#d62728",
    )
    for e in per_land:
        ax.annotate(
            f"$\\rho$={e['rho']}",
            (e["mob_drop"], e["bstar_drop"]),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=8,
        )
    ax.axhline(0, c="gray", lw=1)
    ax.axvline(0, c="gray", lw=1)
    ax.set_xlabel("mobility reduction by the gate (fav changes last 100 rounds, $b=0$)")
    ax.set_ylabel("threshold change $b^{*}_{nogate}-b^{*}_{gate}$")
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig7_stabilization.png"), dpi=160)
    plt.close(fig)


def main():
    rows, per_land = run_round4(RESULTS)
    figures(per_land)

    ok = [e for e in per_land if not e["nogate_censored"]]
    import numpy as np

    if len(ok) >= 3:
        r_ds = float(
            np.corrcoef(
                [e["delta_over_sigma"] for e in ok],
                [e["nogate_bstar_over_sigma"] for e in ok],
            )[0, 1]
        )
        r_mob = float(
            np.corrcoef(
                [e["mob_drop"] for e in per_land], [e["bstar_drop"] for e in per_land]
            )[0, 1]
        )
    else:
        r_ds = r_mob = float("nan")
    print("\n=== H5: rho-scan (no-gate) ===")
    for e in per_land:
        print(
            f"rho={e['rho']}: delta/sigma={e['delta_over_sigma']:.2f} "
            f"b*/sigma={e['nogate_bstar_over_sigma']:.2f} "
            f"b*/delta={e['nogate_bstar_over_delta']:.3f} "
            f"|b*-delta|/sigma={e['abs_dev_over_sigma']:.2f} "
            f"censored={e['nogate_censored']}"
        )
    print(
        f" Pearson r(D/sigma, b*/sigma) = {r_ds:.3f} "
        f"(threshold H5-i: >= 0.90, n={len(ok)} uncensored)"
    )
    print("\n=== H6: stabilization mechanism ===")
    for e in per_land:
        print(
            f"rho={e['rho']}: mobility nogate={e['nogate_mobility']} "
            f"gate={e['gate_mobility']} drop={e['mob_drop']} | "
            f"b* nogate={e['nogate_bstar_over_delta']:.2f}d "
            f"gate={e['gate_bstar_over_delta']:.2f}d "
            f"drop={e['bstar_drop']:.2f}"
        )
    print(f" Pearson r(mob_drop, b*_drop) = {r_mob:.3f} (threshold H6-ii: >= 0.60)")


if __name__ == "__main__":
    main()
