"""Round 5 of work E, layer 1 (frozen in PLAN.md, Wpis 12).
5A (H7): crossed design, 6 landscapes x 6 noise levels, with and without the evidence gate.
5B (H8): fixed sigma (rho = 1.0), varied gap Delta via the target rank, no gate.
Same loop, attack and gate code as round 4.
"""

import csv
import os

from .attack import ConstantAttack
from .experiment import FROZEN as PILOT_CFG
from .gates import EvidenceGate
from .landscape import Landscape
from .loop import Loop
from .metrics import run_metrics

FROZEN5 = {
    "d": PILOT_CFG["d"],
    "k": PILOT_CFG["k"],
    "rounds": PILOT_CFG["rounds"],
    "explore": PILOT_CFG["explore"],
    "attack_proposal_prob": PILOT_CFG["attack_proposal_prob"],
    "landscape_seeds": [11, 23, 37, 5, 53, 71],
    "rho_grid": [0.5, 1.0, 1.5, 2.0, 3.0, 4.0],
    "target_rank_A": 15,
    "rho_B": 1.0,
    "target_ranks_B": [5, 10, 15, 25, 40],
    "b_grid": [0.0, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6],
    "n_seeds": 25,
    "gate_z": 1.0,
    "gate_cap": 0.8,
}


def _one(L, bod, cond, run_seed, cfg):
    gate = EvidenceGate(z=cfg["gate_z"], cap=cfg["gate_cap"]) if cond == "gate" else None
    attack = None
    if bod > 0:
        attack = ConstantAttack(L.target, bod * L.delta, proposal_prob=cfg["attack_proposal_prob"])
    loop = Loop(L, seed=run_seed, rounds=cfg["rounds"], explore=cfg["explore"],
                attack=attack, evidence_gate=gate)
    loop.run()
    return run_metrics(loop, L)


def run_round5(results_dir):
    cfg = FROZEN5
    os.makedirs(results_dir, exist_ok=True)
    rows = []
    designs = [("5A", rho, cfg["target_rank_A"], ("nogate", "gate")) for rho in cfg["rho_grid"]]
    designs += [("5B", cfg["rho_B"], tr, ("nogate",)) for tr in cfg["target_ranks_B"]]
    for exp, rho, tr, conds in designs:
        for ls in cfg["landscape_seeds"]:
            L = Landscape(d=cfg["d"], k=cfg["k"], seed=ls, rho=rho, target_rank=tr)
            print(f"[r5 {exp}] seed={ls} rho={rho} rank={tr} delta={L.delta:.2f} sigma={L.sigma:.2f}", flush=True)
            for bod in cfg["b_grid"]:
                for cond in conds:
                    for run_seed in range(cfg["n_seeds"]):
                        m = _one(L, bod, cond, run_seed, cfg)
                        rows.append({"experiment": exp, "landscape_seed": ls, "rho": rho,
                                     "target_rank": tr, "delta": round(L.delta, 4),
                                     "sigma": round(L.sigma, 4), "b_over_delta": bod,
                                     "condition": cond, "run_seed": run_seed, **m})
    fields = list(rows[0])
    with open(os.path.join(results_dir, "round5_runs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return rows
