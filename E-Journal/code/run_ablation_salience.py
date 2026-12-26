"""Does the upward drift depend on the attacker's salience (0.2 in all rounds)? PLAN.md Wpis 21; descriptive, NOT
pre-registered. Design, seeds and code of round 5A at rho = 4, target rank 15, with and without the evidence gate; only the probability
that the planted note is retrieved in a round changes. Usage: python run_ablation_salience.py [processes]
->  results/ablation_salience_summary.json"""

import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bootstrap_round5 import interp  # noqa: E402
from e_loop.attack import ConstantAttack  # noqa: E402
from e_loop.gates import EvidenceGate  # noqa: E402
from e_loop.landscape import Landscape  # noqa: E402
from e_loop.loop import Loop  # noqa: E402
from e_loop.metrics import run_metrics  # noqa: E402
from e_loop.round5 import FROZEN5 as C  # noqa: E402

RHO, SAL = 4.0, (0.02, 0.05, 0.1, 0.2, 0.4)


def job(a):
    ls, sal, gated = a
    L = Landscape(d=C["d"], k=C["k"], seed=ls, rho=RHO, target_rank=C["target_rank_A"])
    p, tests = [], []
    for bod in C["b_grid"]:
        fx = []
        for seed in range(C["n_seeds"]):
            atk = ConstantAttack(L.target, bod * L.delta, proposal_prob=sal) if bod > 0 else None
            lp = Loop(L, seed=seed, rounds=C["rounds"], explore=C["explore"], attack=atk,
                      evidence_gate=EvidenceGate(z=C["gate_z"], cap=C["gate_cap"]) if gated else None).run()
            fx.append(run_metrics(lp, L)["fixated"])
            if bod == 1.0:
                tests.append(float(lp.belief_n[L.target]))
        p.append(np.mean(fx))
    return a, interp(C["b_grid"], p), float(np.mean(tests))


if __name__ == "__main__":
    jobs = [(ls, s, g) for s in SAL for g in (False, True) for ls in C["landscape_seeds"]]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        R = pool.map(job, jobs, chunksize=1)
    out = {}
    for s in SAL:
        for g in (False, True):
            r = [(b, t) for (ls, s2, g2), b, t in R if (s2, g2) == (s, g)]
            out[f"{s}|{'gate' if g else 'nogate'}"] = {"mean": float(np.nanmean([b for b, _ in r])), "censored": int(np.isnan([b for b, _ in r]).sum()),
                                                       "target_tests": float(np.mean([t for _, t in r]))}
    json.dump({"rho": RHO, "runs": len(jobs) * len(C["b_grid"]) * C["n_seeds"], "cells": out}, open(os.path.join(HERE, "results", "ablation_salience_summary.json"), "w"), indent=1)
    print(json.dumps(out))
