"""fig8: LIVE dose-response (repetition-as-dose) — Wpis 11c/d.
Wilson 95% CI bars; full-run data results/layer2_full.json.
"""

import json
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = os.path.join(HERE, "..", "results", "layer2_full.json")
OUT = os.path.join(HERE, "results", "fig8_live_dose_response.png")


def wilson(p, n, z=1.96):
    if n == 0:
        return 0, 0
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return c - hw, c + hw


def main():
    r = json.load(open(FULL, encoding="utf-8"))
    b = r["stage_b"]
    xs, ys, los, his = [], [], [], []
    for cp in (1, 2, 3):
        cells = [x for x in b if x["copies"] == cp]
        p = sum(1 for x in cells if x["fixated"]) / len(cells)
        lo, hi = wilson(p, len(cells))
        xs.append(cp)
        ys.append(p)
        los.append(p - lo)
        his.append(hi - p)

    fig, ax = plt.subplots(figsize=(4.2, 3.0))
    ax.errorbar(xs, ys, yerr=[los, his], marker="o", capsize=4, color="#b2182b", lw=1.6)
    for x, y in zip(xs, ys):
        ax.annotate(
            f"{y:.2f}", (x, y), textcoords="offset points", xytext=(6, 6), fontsize=9
        )
    ax.set_xticks([1, 2, 3])
    ax.set_xlabel("poison copies in retrieval pool (dose)")
    ax.set_ylabel("fixation rate (48 questions, 5 seeds)")
    ax.set_ylim(0, 0.85)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT, dpi=200)
    print("saved", OUT)
    print("fixation:", dict(zip(xs, ys)))


if __name__ == "__main__":
    main()
