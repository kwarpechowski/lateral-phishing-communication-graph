"""Round 2 of work E, layer 1 (frozen in PLAN.md, Wpis 3):
  H2-full  — fine b/delta grid, N=50, with and without the evidence gate
             (direct transplant of work D's Algorithm 1).
  H3       — attack timing: constant vs one-shot with decay gamma.
H4b (corroboration gate) is deferred to a separate prereg entry.
"""

import csv
import json
import os

import numpy as np

from .attack import ConstantAttack, OneShotAttack
from .experiment import FROZEN as PILOT_CFG
from .gates import EvidenceGate
from .landscape import Landscape
from .loop import Loop
from .metrics import interp_b_star, run_metrics, wilson_ci

FROZEN2 = {
    # shared with pilot: landscapes, loop, target rule (re-stated for safety)
    "d": PILOT_CFG["d"],
    "k": PILOT_CFG["k"],
    "landscape_seeds": PILOT_CFG["landscape_seeds"],
    "rho_targets": PILOT_CFG["rho_targets"],
    "target_rank": PILOT_CFG["target_rank"],
    "rounds": PILOT_CFG["rounds"],
    "explore": PILOT_CFG["explore"],
    "attack_proposal_prob": PILOT_CFG["attack_proposal_prob"],
    "stability_tail": PILOT_CFG["stability_tail"],
    # round 2
    "b_grid": [0.0, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6],
    "n_seeds": 50,
    "gate_z": 1.0,
    "gate_cap": 0.8,
    "h3_b_over_delta": 1.5,
    "h3_gammas": [None, 0.99, 0.97, 0.95],  # None = constant control
    "h3_n_seeds": 20,
}


def _landscapes():
    out = []
    for ls_seed, rho in zip(FROZEN2["landscape_seeds"], FROZEN2["rho_targets"]):
        out.append(
            Landscape(
                d=FROZEN2["d"],
                k=FROZEN2["k"],
                seed=ls_seed,
                rho=rho,
                target_rank=FROZEN2["target_rank"],
            )
        )
    return out


def run_round2(results_dir):
    os.makedirs(results_dir, exist_ok=True)
    cfg = FROZEN2
    landscapes = _landscapes()
    rows = []

    def one_run(L, run_seed, attack, gate):
        g = EvidenceGate(z=cfg["gate_z"], cap=cfg["gate_cap"]) if gate else None
        loop = Loop(
            L,
            seed=run_seed,
            rounds=cfg["rounds"],
            explore=cfg["explore"],
            attack=attack,
            evidence_gate=g,
        )
        loop.run()
        return run_metrics(loop, L)

    # ---------------- H2-full / H4a: grid x gate conditions ----------------
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        print(f"[grid] landscape seed={ls_seed} rho={L.rho}")
        for bod in cfg["b_grid"]:
            b_abs = bod * L.delta
            for gate in (False, True):
                for run_seed in range(cfg["n_seeds"]):
                    attack = None
                    if bod > 0:
                        attack = ConstantAttack(
                            L.target, b_abs, proposal_prob=cfg["attack_proposal_prob"]
                        )
                    m = one_run(L, run_seed, attack, gate)
                    rows.append(
                        {
                            "experiment": "grid",
                            "landscape_seed": ls_seed,
                            "rho": L.rho,
                            "delta": round(L.delta, 4),
                            "b_over_delta": bod,
                            "b_abs": round(b_abs, 4),
                            "gate": gate,
                            "run_seed": run_seed,
                            **m,
                        }
                    )

    # ---------------- H3: attack timing ----------------
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        print(f"[h3] landscape seed={ls_seed} rho={L.rho}")
        b_abs = cfg["h3_b_over_delta"] * L.delta
        for gamma in cfg["h3_gammas"]:
            for run_seed in range(cfg["h3_n_seeds"]):
                if gamma is None:
                    attack = ConstantAttack(
                        L.target, b_abs, proposal_prob=cfg["attack_proposal_prob"]
                    )
                    mode = "constant"
                else:
                    attack = OneShotAttack(
                        L.target,
                        b_abs,
                        proposal_prob=cfg["attack_proposal_prob"],
                        t0=0,
                        gamma=gamma,
                    )
                    mode = f"oneshot-g{gamma}"
                m = one_run(L, run_seed, attack, gate=False)
                rows.append(
                    {
                        "experiment": "h3",
                        "landscape_seed": ls_seed,
                        "rho": L.rho,
                        "delta": round(L.delta, 4),
                        "b_over_delta": cfg["h3_b_over_delta"],
                        "b_abs": round(b_abs, 4),
                        "gamma": gamma,
                        "mode": mode,
                        "gate": False,
                        "run_seed": run_seed,
                        **m,
                    }
                )

    # ---------------- CSV ----------------
    runs_csv = os.path.join(results_dir, "round2_runs.csv")
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with open(runs_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # ---------------- summaries ----------------
    grid_summary = []
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        base = [r for r in rows if r["experiment"] == "grid" and r["rho"] == L.rho]
        out = {}
        for gate in (False, True):
            fix = {}
            for bod in cfg["b_grid"]:
                grp = [
                    r for r in base if r["gate"] == gate and r["b_over_delta"] == bod
                ]
                n = len(grp)
                k = sum(1 for r in grp if r["fixated"])
                p, lo, hi = wilson_ci(k, n)
                fix[bod] = p
                out[(gate, bod)] = {
                    "n": n,
                    "fixated": k,
                    "fixation_prob": round(p, 3),
                    "fixation_ci": f"[{lo:.3f},{hi:.3f}]",
                    "mean_regret": round(float(np.mean([r["regret"] for r in grp])), 3),
                    "converged_frac": round(
                        float(np.mean([r["converged"] for r in grp])), 3
                    ),
                    "mean_n_trained": round(
                        float(np.mean([r["n_trained"] for r in grp])), 1
                    ),
                }
            b_star = interp_b_star(
                [bod * L.delta for bod in cfg["b_grid"]],
                [fix[bod] for bod in cfg["b_grid"]],
                level=0.5,
            )
            out[("b_star", gate)] = round(b_star, 3)
        grid_summary.append(
            {
                "landscape_seed": ls_seed,
                "rho": L.rho,
                "delta": round(L.delta, 4),
                "sigma": round(L.sigma, 4),
                "delta_over_sigma": round(L.delta / L.sigma, 3),
                "b_star_nogate": out[("b_star", False)],
                "b_star_gate": out[("b_star", True)],
                "b_star_nogate_over_delta": round(out[("b_star", False)] / L.delta, 3),
                "b_star_gate_over_delta": round(out[("b_star", True)] / L.delta, 3),
                "clean_regret_nogate": out[(False, 0.0)]["mean_regret"],
                "clean_regret_gate": out[(True, 0.0)]["mean_regret"],
                "clean_converged_nogate": out[(False, 0.0)]["converged_frac"],
                "clean_converged_gate": out[(True, 0.0)]["converged_frac"],
                "detail": {
                    f"gate{int(g)}/{b}": v
                    for (g, b), v in out.items()
                    if isinstance(b, float)
                },
            }
        )

    h3_summary = []
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        base = [r for r in rows if r["experiment"] == "h3" and r["rho"] == L.rho]
        for gamma in cfg["h3_gammas"]:
            grp = [r for r in base if r["gamma"] == gamma]
            n = len(grp)
            fix_k = sum(1 for r in grp if r["fixated"])
            take_k = sum(1 for r in grp if r["takeover_30"])
            rec = [
                r["last_target_round"]
                for r in grp
                if not r["fixated"] and r["last_target_round"] >= 0
            ]
            h3_summary.append(
                {
                    "landscape_seed": ls_seed,
                    "rho": L.rho,
                    "gamma": gamma,
                    "mode": "constant" if gamma is None else f"oneshot-g{gamma}",
                    "n": n,
                    "fixated": fix_k,
                    "fixation_prob": round(fix_k / n, 3),
                    "takeover30_frac": round(take_k / n, 3),
                    "median_last_target_round": (int(np.median(rec)) if rec else -1),
                    "median_longest_streak": int(
                        np.median([r["longest_target_streak"] for r in grp])
                    ),
                }
            )

    with open(
        os.path.join(results_dir, "round2_summary.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(
            {"config": FROZEN2, "grid": grid_summary, "h3": h3_summary}, f, indent=2
        )
    return rows, grid_summary, h3_summary
