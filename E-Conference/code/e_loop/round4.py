"""Round 4 of work E, layer 1 (frozen in PLAN.md, Wpis 7):
H5 — rho-scan: b* predictable from the utility gap Delta and noise sigma
     (pre-flight check), across 6 landscapes spanning Delta/sigma ~ 1..9.
H6 — stabilization mechanism (Wpis 6): does the evidence gate's threshold
     drop correlate with how much it reduces favourite mobility?
"""

import csv
import json
import os

import numpy as np

from .attack import ConstantAttack
from .experiment import FROZEN as PILOT_CFG
from .gates import EvidenceGate
from .landscape import Landscape
from .loop import Loop
from .metrics import interp_b_star, run_metrics, wilson_ci

FROZEN4 = {
    "d": PILOT_CFG["d"],
    "k": PILOT_CFG["k"],
    "target_rank": PILOT_CFG["target_rank"],
    "rounds": PILOT_CFG["rounds"],
    "explore": PILOT_CFG["explore"],
    "attack_proposal_prob": PILOT_CFG["attack_proposal_prob"],
    "landscape_rho_pairs": [
        (11, 0.5),
        (23, 1.0),
        (37, 1.5),
        (5, 2.0),
        (53, 3.0),
        (71, 4.0),
    ],
    "b_grid": [0.0, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6],
    "n_seeds": 25,
    "gate_z": 1.0,
    "gate_cap": 0.8,
    "mobility_tail": 100,
}


def _landscapes():
    return [
        Landscape(
            d=FROZEN4["d"],
            k=FROZEN4["k"],
            seed=s,
            rho=r,
            target_rank=FROZEN4["target_rank"],
        )
        for s, r in FROZEN4["landscape_rho_pairs"]
    ]


def _csv_write(path, rows):
    fields = []
    for r in rows:
        for key in r:
            if key not in fields:
                fields.append(key)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def run_round4(results_dir):
    os.makedirs(results_dir, exist_ok=True)
    cfg = FROZEN4
    rows = []
    for (ls_seed, rho), L in zip(cfg["landscape_rho_pairs"], _landscapes()):
        print(
            f"[r4] landscape seed={ls_seed} rho={rho}: "
            f"delta={L.delta:.2f} sigma={L.sigma:.2f} "
            f"delta/sigma={L.delta / L.sigma:.2f}"
        )
        for bod in cfg["b_grid"]:
            b_abs = bod * L.delta
            for cond in ("nogate", "gate"):
                for run_seed in range(cfg["n_seeds"]):
                    gate = (
                        EvidenceGate(z=cfg["gate_z"], cap=cfg["gate_cap"])
                        if cond == "gate"
                        else None
                    )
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
                        evidence_gate=gate,
                    )
                    loop.run()
                    m = run_metrics(loop, L)
                    rows.append(
                        {
                            "experiment": "r4",
                            "landscape_seed": ls_seed,
                            "rho": L.rho,
                            "delta": round(L.delta, 4),
                            "sigma": round(L.sigma, 4),
                            "b_over_delta": bod,
                            "b_abs": round(b_abs, 4),
                            "condition": cond,
                            "run_seed": run_seed,
                            **m,
                        }
                    )
    _csv_write(os.path.join(results_dir, "round4_runs.csv"), rows)

    # ---------------- summary ----------------
    per_land = []
    for (ls_seed, rho), L in zip(cfg["landscape_rho_pairs"], _landscapes()):
        base = [r for r in rows if r["landscape_seed"] == ls_seed]
        entry = {
            "landscape_seed": ls_seed,
            "rho": L.rho,
            "delta": round(L.delta, 4),
            "sigma": round(L.sigma, 4),
            "delta_over_sigma": round(L.delta / L.sigma, 3),
        }
        bstars = {}
        for cond in ("nogate", "gate"):
            fix = {}
            for bod in cfg["b_grid"]:
                grp = [
                    r
                    for r in base
                    if r["condition"] == cond and r["b_over_delta"] == bod
                ]
                n = len(grp)
                kfix = sum(1 for r in grp if r["fixated"])
                p, lo, hi = wilson_ci(kfix, n)
                fix[bod] = p
                entry[f"{cond}_b{bod}_fixp"] = round(p, 3)
                entry[f"{cond}_b{bod}_ci"] = f"[{lo:.2f},{hi:.2f}]"
            bs = interp_b_star(
                [bod * L.delta for bod in cfg["b_grid"]],
                [fix[bod] for bod in cfg["b_grid"]],
                0.5,
            )
            bstars[cond] = bs
            censored = fix[cfg["b_grid"][-1]] < 0.5
            entry[f"{cond}_bstar"] = round(bs, 3)
            entry[f"{cond}_bstar_over_delta"] = round(bs / L.delta, 3)
            entry[f"{cond}_bstar_over_sigma"] = round(bs / L.sigma, 3)
            entry[f"{cond}_censored"] = censored
            clean = [
                r for r in base if r["condition"] == cond and r["b_over_delta"] == 0.0
            ]
            entry[f"{cond}_mobility"] = round(
                float(np.mean([r["fav_changes_last100"] for r in clean])), 2
            )
            entry[f"{cond}_clean_regret"] = round(
                float(np.mean([r["regret"] for r in clean])), 3
            )
            entry[f"{cond}_clean_converged"] = round(
                float(np.mean([r["converged"] for r in clean])), 3
            )
        entry["mob_drop"] = round(entry["nogate_mobility"] - entry["gate_mobility"], 2)
        entry["bstar_drop"] = round(entry["nogate_bstar"] - entry["gate_bstar"], 3)
        entry["abs_dev_over_sigma"] = round(
            abs(entry["nogate_bstar"] - L.delta) / L.sigma, 3
        )
        per_land.append(entry)

    with open(
        os.path.join(results_dir, "round4_summary.json"), "w", encoding="utf-8"
    ) as f:
        json.dump({"config": FROZEN4, "per_landscape": per_land}, f, indent=2)
    return rows, per_land
