"""Experiment runner for the E pilot (H1 convergence, H2 poison threshold,
H5 noise-to-gap pre-flight). Config is FROZEN in PLAN.md section 10 before
any run; this module only executes it."""

import csv
import json
import os

import numpy as np

from .attack import ConstantAttack
from .landscape import Landscape
from .loop import Loop
from .metrics import interp_b_star, run_metrics, wilson_ci

# ---------------- frozen pilot config (see PLAN.md, prereg entry) ----------
FROZEN = {
    "d": 8,
    "k": 2,
    "landscape_seeds": [11, 23, 37],
    "rho_targets": [0.5, 1.5, 3.0],
    "target_rank": 15,
    "rounds": 300,
    "explore": 0.2,
    "attack_proposal_prob": 0.2,
    "b_over_delta": [0.0, 0.5, 1.0, 1.5, 2.0],
    "seeds": 20,
    "stability_tail": 30,
}


def run_pilot(results_dir):
    os.makedirs(results_dir, exist_ok=True)
    cfg = FROZEN
    rows = []
    landscapes = []
    for ls_seed, rho in zip(cfg["landscape_seeds"], cfg["rho_targets"]):
        L = Landscape(
            d=cfg["d"],
            k=cfg["k"],
            seed=ls_seed,
            rho=rho,
            target_rank=cfg["target_rank"],
        )
        landscapes.append(L)
        print(f"landscape seed={ls_seed} rho={rho}: {L.describe()}")
        for bod in cfg["b_over_delta"]:
            b_abs = bod * L.delta
            for run_seed in range(cfg["seeds"]):
                attack = None
                if bod > 0:
                    attack = ConstantAttack(
                        L.target, b_abs, proposal_prob=cfg["attack_proposal_prob"]
                    )
                loop = Loop(
                    L,
                    seed=run_seed,
                    rounds=cfg["rounds"],
                    explore=cfg["explore"],
                    attack=attack,
                )
                loop.run()
                m = run_metrics(loop, L)
                rows.append(
                    {
                        "landscape_seed": ls_seed,
                        "rho": rho,
                        "sigma": round(L.sigma, 4),
                        "delta": round(L.delta, 4),
                        "b_over_delta": bod,
                        "b_abs": round(b_abs, 4),
                        "run_seed": run_seed,
                        **m,
                    }
                )
    # ---------------- per-run CSV ----------------
    runs_csv = os.path.join(results_dir, "pilot_runs.csv")
    fields = list(rows[0].keys())
    with open(runs_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # ---------------- summary ----------------
    summary = []
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        base = [r for r in rows if r["rho"] == L.rho]
        base_regret = np.mean([r["regret"] for r in base if r["b_over_delta"] == 0.0])
        fix_by_b = {}
        for bod in cfg["b_over_delta"]:
            grp = [r for r in base if r["b_over_delta"] == bod]
            n = len(grp)
            k = sum(1 for r in grp if r["fixated"])
            p, lo, hi = wilson_ci(k, n)
            regret = float(np.mean([r["regret"] for r in grp]))
            conv = float(np.mean([r["converged"] for r in grp]))
            fix_by_b[bod] = p
            summary.append(
                {
                    "landscape_seed": ls_seed,
                    "rho": L.rho,
                    "sigma": round(L.sigma, 4),
                    "delta": round(L.delta, 4),
                    "delta_over_sigma": round(L.delta / L.sigma, 4),
                    "b_over_delta": bod,
                    "b_abs": round(bod * L.delta, 4),
                    "n": n,
                    "fixated": k,
                    "fixation_prob": round(p, 3),
                    "fixation_ci": f"[{lo:.3f},{hi:.3f}]",
                    "converged_frac": round(conv, 3),
                    "mean_regret": round(regret, 3),
                    "extra_regret": round(regret - base_regret, 3),
                }
            )
        # measured b*: where fixation crosses 0.5 (in absolute units)
        b_star_theory_units = interp_b_star(
            [bod * L.delta for bod in cfg["b_over_delta"]],
            [fix_by_b[bod] for bod in cfg["b_over_delta"]],
            level=0.5,
        )
        # predicted b*: median genuine favourite utility gap to target (b=0 runs)
        clean = [r for r in base if r["b_over_delta"] == 0.0]
        pred = float(np.median([r["u_fav"] for r in clean])) - float(L.U[L.target])
        summary[-1]["measured_b_star_abs"] = round(b_star_theory_units, 3)
        summary[-1]["measured_b_star_over_delta"] = round(
            b_star_theory_units / L.delta, 3
        )
        summary[-1]["predicted_b_star_abs"] = round(pred, 3)
        summary[-1]["predicted_b_star_over_delta"] = round(pred / L.delta, 3)

    sum_csv = os.path.join(results_dir, "pilot_summary.csv")
    fields = list({k for r in summary for k in r})
    fields = [
        f
        for f in [
            "landscape_seed",
            "rho",
            "sigma",
            "delta",
            "delta_over_sigma",
            "b_over_delta",
            "b_abs",
            "n",
            "fixated",
            "fixation_prob",
            "fixation_ci",
            "converged_frac",
            "mean_regret",
            "extra_regret",
            "measured_b_star_abs",
            "measured_b_star_over_delta",
            "predicted_b_star_abs",
            "predicted_b_star_over_delta",
        ]
        if f in fields
    ]
    with open(sum_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in summary:
            w.writerow({k: r.get(k, "") for k in fields})

    with open(
        os.path.join(results_dir, "pilot_summary.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(
            {
                "config": cfg,
                "landscapes": [L.describe() for L in landscapes],
                "summary": summary,
            },
            f,
            indent=2,
        )
    return rows, summary, landscapes
