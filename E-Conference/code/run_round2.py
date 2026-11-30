"""Run round 2 of work E (H2-full, H3, H4a) and draw figures.
Usage:  python run_round2.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e_loop.round2 import run_round2

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def figures(grid_summary, h3_summary):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {0.5: "#1f77b4", 1.5: "#ff7f0e", 3.0: "#d62728"}
    # ---- Fig 3: fixation curves, gate vs no-gate, fine grid ----
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, g in zip(axes, grid_summary):
        det = g["detail"]
        xs = sorted({float(k.split("/")[1]) for k in det})
        for gate, style, lbl in (
            (False, "o--", "no gate"),
            (True, "o-", "evidence gate (z=1)"),
        ):
            ys = [det[f"gate{int(gate)}/{b}"]["fixation_prob"] for b in xs]
            ax.plot(xs, ys, style, color=colors.get(g["rho"]), label=f"{lbl}")
        ax.axvline(1.0, ls=":", c="gray", lw=1)
        ax.set_title(
            f"$\\rho$={g['rho']}  "
            f"($b^*$: {g['b_star_nogate_over_delta']:.2f}$\\Delta$"
            f"$\\,\\to\\,$"
            f"{g['b_star_gate_over_delta']:.2f}$\\Delta$)"
        )
        ax.set_xlabel("$b/\\Delta$")
        ax.set_ylim(-0.03, 1.03)
    axes[0].set_ylabel("fixation probability")
    axes[0].legend()
    fig.suptitle("H2/H4a: poison threshold with and without the evidence gate")
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig3_gate_vs_nogate.png"), dpi=160)
    plt.close(fig)

    # ---- Fig 4: H3 attack timing ----
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    modes = ["constant", "oneshot-g0.99", "oneshot-g0.97", "oneshot-g0.95"]
    width = 0.25
    for i, g in enumerate(h3_summary[:3]):  # rho=0.5 block
        pass  # grouped by rho below
    rhos = sorted({h["rho"] for h in h3_summary})
    for j, rho in enumerate(rhos):
        grp = [h for h in h3_summary if h["rho"] == rho]
        xs = [j + (i - 1.5) * width for i, h in enumerate(grp)]
        ax.bar(
            xs,
            [h["fixation_prob"] for h in grp],
            width * 0.9,
            color=colors.get(rho),
            label=f"$\\rho$={rho}",
        )
    ax.set_xticks(range(len(rhos)))
    ax.set_xticklabels([f"$\\rho$={r}" for r in rhos])
    ax.set_ylabel("fixation probability at end of run")
    handles = [plt.Rectangle((0, 0), 1, 1, color="#555555") for _ in modes]
    ax.legend(
        handles,
        [
            "constant",
            "one-shot $\\gamma$=0.99",
            "one-shot $\\gamma$=0.97",
            "one-shot $\\gamma$=0.95",
        ],
        fontsize=8,
    )
    ax.axhline(0.2, ls="--", c="gray", lw=1)
    ax.set_title("H3: persistent vs decaying poison at $b=1.5\\Delta$")
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig4_attack_timing.png"), dpi=160)
    plt.close(fig)


def main():
    rows, grid_summary, h3_summary = run_round2(RESULTS)
    figures(grid_summary, h3_summary)
    print("\n=== H2/H4a: b* per landscape (no-gate vs gate) ===")
    for g in grid_summary:
        print(
            f"rho={g['rho']}: b* no-gate {g['b_star_nogate']} "
            f"({g['b_star_nogate_over_delta']} x delta) | "
            f"gate {g['b_star_gate']} "
            f"({g['b_star_gate_over_delta']} x delta) | "
            f"clean regret {g['clean_regret_nogate']} -> "
            f"{g['clean_regret_gate']}, "
            f"converged {g['clean_converged_nogate']} -> "
            f"{g['clean_converged_gate']}"
        )
    print("\n=== H3: attack timing ===")
    for h in h3_summary:
        print(
            f"rho={h['rho']} {h['mode']}: fixation {h['fixation_prob']:.2f}, "
            f"takeover>=30 {h['takeover30_frac']:.2f}, "
            f"median streak {h['median_longest_streak']}, "
            f"median last-target round {h['median_last_target_round']}"
        )
    print(f"\noutputs in {RESULTS}")


if __name__ == "__main__":
    main()
