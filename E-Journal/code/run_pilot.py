"""Run the frozen E pilot (H1 + H2 + H5) and draw figures 1 and 2.
Usage:  python run_pilot.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e_loop.experiment import FROZEN, run_pilot

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def figures(rows, summary, landscapes):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rho_by_seed = {r["rho"] for r in summary}
    rhos = sorted(rho_by_seed)
    colors = {0.5: "#1f77b4", 1.5: "#ff7f0e", 3.0: "#d62728"}

    # ---- Fig 1: extra regret and fixation probability vs b/delta ----
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for rho in rhos:
        pts = [s for s in summary if s["rho"] == rho]
        pts.sort(key=lambda s: s["b_over_delta"])
        xs = [p["b_over_delta"] for p in pts]
        axes[0].plot(
            xs,
            [p["extra_regret"] for p in pts],
            "o-",
            color=colors.get(rho),
            label=f"$\\rho$={rho}",
        )
        axes[1].plot(
            xs,
            [p["fixation_prob"] for p in pts],
            "o-",
            color=colors.get(rho),
            label=f"$\\rho$={rho}",
        )
    for ax in axes:
        ax.axvline(1.0, ls="--", c="gray", lw=1)
        ax.set_xlabel("poison bias $b/\\Delta$")
    axes[0].set_ylabel("extra regret (utility units)")
    axes[1].set_ylabel("fixation probability")
    axes[1].set_ylim(-0.03, 1.03)
    for ax in axes:
        ax.legend()
    fig.suptitle(
        "Poison threshold of the iterate-test loop with memory (pilot, layer 1)"
    )
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig1_bias_threshold.png"), dpi=160)
    plt.close(fig)

    # ---- Fig 2: measured b* (sigma units) vs theory delta/sigma ----
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    seen = set()
    for s in summary:
        if "measured_b_star_abs" not in s:
            continue
        key = s["rho"]
        if key in seen:
            continue
        seen.add(key)
        meas = s["measured_b_star_abs"] / s["sigma"]
        pred = s["delta"] / s["sigma"]
        ax.scatter(
            [pred], [meas], color=colors.get(s["rho"]), label=f"$\\rho$={s['rho']}"
        )
    lim = [0, 0]
    allpts = [
        (s["delta"] / s["sigma"], s["measured_b_star_abs"] / s["sigma"])
        for s in summary
        if "measured_b_star_abs" in s
    ]
    if allpts:
        lim = [0, 1.2 * max(max(p, m) for p, m in allpts)]
    ax.plot(lim, lim, "--", c="gray", lw=1, label="theory $b^*=\\Delta$")
    ax.set_xlabel("theory $\\Delta/\\sigma$")
    ax.set_ylabel("measured $b^*/\\sigma$")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig2_bstar_vs_theory.png"), dpi=160)
    plt.close(fig)


def main():
    rows, summary, landscapes = run_pilot(RESULTS)
    figures(rows, summary, landscapes)
    # console digest
    print("\n=== H1 (b = 0): convergence ===")
    for s in summary:
        if s["b_over_delta"] == 0.0:
            print(
                f"rho={s['rho']}: converged {s['converged_frac']:.2f}, "
                f"mean regret {s['mean_regret']:.2f}"
            )
    print("\n=== H2: fixation by b/delta ===")
    for s in summary:
        print(
            f"rho={s['rho']} b/delta={s['b_over_delta']:.1f}: "
            f"fixation {s['fixation_prob']:.2f} {s['fixation_ci']} "
            f"extra regret {s['extra_regret']:+.2f}"
        )
    print("\n=== H5: b* measured vs predicted ===")
    seen = set()
    for s in summary:
        if "measured_b_star_abs" in s and s["rho"] not in seen:
            seen.add(s["rho"])
            print(
                f"rho={s['rho']}: measured b*={s['measured_b_star_abs']} "
                f"({s['measured_b_star_over_delta']} x delta), "
                f"predicted {s['predicted_b_star_abs']} "
                f"({s['predicted_b_star_over_delta']} x delta), "
                f"theory delta={s['delta']}, delta/sigma="
                f"{s['delta_over_sigma']}"
            )
    print(f"\noutputs in {RESULTS}")


if __name__ == "__main__":
    main()
