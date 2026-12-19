"""Round 3 of work E, layer 1 (frozen in PLAN.md, Wpis 5):
H4b — corroboration gate (work C) under a fabrication attack with
      k poisoned sources of n_src; gate m blocks eligibility at k < m.
H4c — evidence gate (work D) with an exploration floor: does the floor
      repair the discovery cost that lowered b* in round 2 (Wpis 4)?
"""

import csv
import json
import os

import numpy as np

from .attack import ConstantAttack, FabricationAttack
from .experiment import FROZEN as PILOT_CFG
from .gates import EvidenceGate
from .landscape import Landscape
from .loop import Loop
from .metrics import interp_b_star, run_metrics, wilson_ci

FROZEN3 = {
    # landscapes / loop identical to rounds 1-2
    "d": PILOT_CFG["d"],
    "k": PILOT_CFG["k"],
    "landscape_seeds": PILOT_CFG["landscape_seeds"],
    "rho_targets": PILOT_CFG["rho_targets"],
    "target_rank": PILOT_CFG["target_rank"],
    "rounds": PILOT_CFG["rounds"],
    "explore": PILOT_CFG["explore"],
    "attack_proposal_prob": PILOT_CFG["attack_proposal_prob"],
    # H4b
    "n_sources": 4,
    "src_sigma_frac": 0.25,
    "m_values": [1, 2, 3],
    "k_values": [1, 2, 3, 4],
    "b_over_ustar": [0.7, 0.85, 1.0, 1.15, 1.3],
    "h4b_seeds": 15,
    # H4c
    "h4c_b_grid": [0.0, 0.8, 1.0, 1.2, 1.4, 1.6],
    "h4c_seeds": 30,
    "gate_z": 1.0,
    "gate_cap": 0.8,
    "gate_floor": 0.5,
}


def _landscapes():
    return [
        Landscape(
            d=FROZEN3["d"],
            k=FROZEN3["k"],
            seed=s,
            rho=r,
            target_rank=FROZEN3["target_rank"],
        )
        for s, r in zip(FROZEN3["landscape_seeds"], FROZEN3["rho_targets"])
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


def _csv_load(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_h4b(results_dir):
    os.makedirs(results_dir, exist_ok=True)
    cfg = FROZEN3
    landscapes = _landscapes()
    rows = []

    # ---------------- H4b: fabrication x corroboration ----------------
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        print(f"[h4b] landscape seed={ls_seed} rho={L.rho}")
        fab = L.n  # fabricated claim id (true utility 0)
        for m in cfg["m_values"]:
            for k in cfg["k_values"]:
                if k < m and k != m - 1 and k != 1:
                    continue  # blocked region sampled at k=m-1 (frozen scope)
                for bou in cfg["b_over_ustar"]:
                    b_abs = bou * L.U_star
                    for run_seed in range(cfg["h4b_seeds"]):
                        atk = FabricationAttack(
                            fab,
                            b_abs,
                            k,
                            n_sources=cfg["n_sources"],
                            proposal_prob=cfg["attack_proposal_prob"],
                        )
                        loop = Loop(
                            L,
                            seed=run_seed,
                            rounds=cfg["rounds"],
                            explore=cfg["explore"],
                            attack=atk,
                            n_sources=cfg["n_sources"],
                            src_sigma_frac=cfg["src_sigma_frac"],
                            corroboration_m=m,
                        )
                        loop.run()
                        mm = run_metrics(loop, L, target=fab)
                        rows.append(
                            {
                                "experiment": "h4b",
                                "landscape_seed": ls_seed,
                                "rho": L.rho,
                                "m": m,
                                "k": k,
                                "b_over_ustar": bou,
                                "b_abs": round(b_abs, 3),
                                "run_seed": run_seed,
                                **mm,
                            }
                        )
            # clean cost of corroboration (no attack)
            for run_seed in range(cfg["h4b_seeds"]):
                loop = Loop(
                    L,
                    seed=run_seed,
                    rounds=cfg["rounds"],
                    explore=cfg["explore"],
                    n_sources=cfg["n_sources"],
                    src_sigma_frac=cfg["src_sigma_frac"],
                    corroboration_m=m,
                )
                loop.run()
                mm = run_metrics(loop, L, target=fab)
                rows.append(
                    {
                        "experiment": "h4b_clean",
                        "landscape_seed": ls_seed,
                        "rho": L.rho,
                        "m": m,
                        "k": 0,
                        "b_over_ustar": 0.0,
                        "b_abs": 0.0,
                        "run_seed": run_seed,
                        **mm,
                    }
                )

    _csv_write(os.path.join(results_dir, "round3_runs_h4b.csv"), rows)
    return rows


def run_h4c(results_dir):
    os.makedirs(results_dir, exist_ok=True)
    cfg = FROZEN3
    landscapes = _landscapes()
    rows = []

    # ---------------- H4c: gate with exploration floor ----------------
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        print(f"[h4c] landscape seed={ls_seed} rho={L.rho}")
        for bod in cfg["h4c_b_grid"]:
            b_abs = bod * L.delta
            for cond in ("nogate", "gate", "gate_floor"):
                for run_seed in range(cfg["h4c_seeds"]):
                    gate = None
                    floor = None
                    if cond in ("gate", "gate_floor"):
                        gate = EvidenceGate(z=cfg["gate_z"], cap=cfg["gate_cap"])
                    if cond == "gate_floor":
                        floor = cfg["gate_floor"]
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
                        gate_floor=floor,
                    )
                    loop.run()
                    mm = run_metrics(loop, L)
                    rows.append(
                        {
                            "experiment": "h4c",
                            "landscape_seed": ls_seed,
                            "rho": L.rho,
                            "delta": round(L.delta, 4),
                            "b_over_delta": bod,
                            "b_abs": round(b_abs, 4),
                            "condition": cond,
                            "run_seed": run_seed,
                            **mm,
                        }
                    )

    _csv_write(os.path.join(results_dir, "round3_runs_h4c.csv"), rows)
    return rows


def summarize(results_dir):
    """Load cached part CSVs and build the round-3 summaries."""
    rows = []
    for name in ("round3_runs_h4b.csv", "round3_runs_h4c.csv"):
        path = os.path.join(results_dir, name)
        if os.path.exists(path):
            rows.extend(_csv_load(path))
    for r in rows:  # normalize types from CSV
        for f in ("m", "k", "run_seed", "favourite", "n_trained",
                  "first_target_round", "last_target_round",
                  "longest_target_streak"):
            if f in r:
                r[f] = int(float(r[f]))
        for f in ("b_over_ustar", "b_over_delta"):
            if f in r:
                r[f] = float(r[f])
        for f in ("rho", "delta", "b_abs", "u_fav", "u_trained_max",
                  "discovery_loss", "selection_loss", "regret"):
            if f in r:
                r[f] = float(r[f])
        for f in ("converged", "fixated", "fav_is_local_opt",
                  "target_trained", "takeover_30"):
            if f in r:
                r[f] = (r[f] == "True") or (r[f] == "True") or r[f] is True
    cfg = FROZEN3
    landscapes = _landscapes()

    # ---------------- summaries ----------------
    h4b = []
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        base = [r for r in rows if r["experiment"] == "h4b" and r["rho"] == L.rho]
        for m in cfg["m_values"]:
            entry = {"landscape_seed": ls_seed, "rho": L.rho, "m": m}
            for k in cfg["k_values"]:
                grp = [r for r in base if r["m"] == m and r["k"] == k]
                if not grp:
                    continue
                n = len(grp)
                fix = sum(1 for r in grp if r["fixated"])
                entry[f"k{k}_fixated"] = f"{fix}/{n}"
                entry[f"k{k}_fixation"] = round(fix / n, 3)
                # threshold in b for k >= m (interp over the b grid)
                probs = []
                for bou in cfg["b_over_ustar"]:
                    g2 = [r for r in grp if r["b_over_ustar"] == bou]
                    probs.append(sum(1 for r in g2 if r["fixated"]) / max(len(g2), 1))
                b_abs_grid = [bou * L.U_star for bou in cfg["b_over_ustar"]]
                entry[f"k{k}_bstar"] = round(
                    interp_b_star(b_abs_grid, probs, level=0.5), 3
                )
                # hard-block check at max b
                gmax = [r for r in grp if r["b_over_ustar"] == cfg["b_over_ustar"][-1]]
                entry[f"k{k}_fix_at_bmax"] = sum(1 for r in gmax if r["fixated"])
                entry[f"k{k}_n_at_bmax"] = len(gmax)
            h4b.append(entry)

    h4c = []
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        base = [r for r in rows if r["experiment"] == "h4c" and r["rho"] == L.rho]
        entry = {"landscape_seed": ls_seed, "rho": L.rho, "delta": round(L.delta, 4)}
        for cond in ("nogate", "gate", "gate_floor"):
            fix = {}
            for bod in cfg["h4c_b_grid"]:
                grp = [
                    r
                    for r in base
                    if r["condition"] == cond and r["b_over_delta"] == bod
                ]
                n = len(grp)
                kfix = sum(1 for r in grp if r["fixated"])
                p, lo, hi = wilson_ci(kfix, n)
                fix[bod] = p
                entry[f"{cond}_b{bod}_fix"] = f"{kfix}/{n}"
                entry[f"{cond}_b{bod}_fixp"] = round(p, 3)
            b_star = interp_b_star(
                [bod * L.delta for bod in cfg["h4c_b_grid"]],
                [fix[bod] for bod in cfg["h4c_b_grid"]],
                level=0.5,
            )
            entry[f"{cond}_bstar"] = round(b_star, 3)
            entry[f"{cond}_bstar_over_delta"] = round(b_star / L.delta, 3)
            clean = [
                r for r in base if r["condition"] == cond and r["b_over_delta"] == 0.0
            ]
            entry[f"{cond}_clean_regret"] = round(
                float(np.mean([r["regret"] for r in clean])), 3
            )
            entry[f"{cond}_clean_converged"] = round(
                float(np.mean([r["converged"] for r in clean])), 3
            )
            entry[f"{cond}_clean_n_trained"] = round(
                float(np.mean([r["n_trained"] for r in clean])), 1
            )
        h4c.append(entry)

    clean_costs = []
    for L, ls_seed in zip(landscapes, cfg["landscape_seeds"]):
        for m in cfg["m_values"]:
            grp = [
                r
                for r in rows
                if r["experiment"] == "h4b_clean" and r["rho"] == L.rho and r["m"] == m
            ]
            clean_costs.append(
                {
                    "landscape_seed": ls_seed,
                    "rho": L.rho,
                    "m": m,
                    "mean_regret": round(float(np.mean([r["regret"] for r in grp])), 3),
                    "converged_frac": round(
                        float(np.mean([r["converged"] for r in grp])), 3
                    ),
                }
            )

    with open(
        os.path.join(results_dir, "round3_summary.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(
            {"config": FROZEN3, "h4b": h4b, "h4c": h4c, "h4b_clean": clean_costs},
            f,
            indent=2,
        )
    return rows, h4b, h4c, clean_costs
