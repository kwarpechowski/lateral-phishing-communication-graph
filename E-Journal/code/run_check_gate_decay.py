"""Two robustness checks after the KBS review (PLAN.md Wpis 22; descriptive, NOT pre-registered).
gate   round 5A with the evidence gate, whose pooled noise estimate divided the within-claim sum of squares by n; here by n - 1;
       the stored cells are read from round5_runs.csv, not run again
decay  the one-shot attack of round 2 (b = 1.5 Delta, gamma = 0.99) on the six landscapes of round 5, 100 seeds each
Usage: python run_check_gate_decay.py [processes]  ->  results/check_gate_decay_summary.json"""

import csv
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bootstrap_round5 import interp  # noqa: E402
from e_loop.attack import ConstantAttack, OneShotAttack  # noqa: E402
from e_loop.gates import EvidenceGate  # noqa: E402
from e_loop.landscape import Landscape  # noqa: E402
from e_loop.loop import Loop  # noqa: E402
from e_loop.metrics import run_metrics  # noqa: E402
from e_loop.round5 import FROZEN5 as C  # noqa: E402

GAMMA, BOD, N = 0.99, 1.5, 100


class UnbiasedGate(EvidenceGate):
    def sigma_hat(self, loop):
        num, den = 0.0, 0
        for c in loop.trained:
            n = loop.belief_n[c]
            if n >= 2:
                num += max(loop.belief_sq[c] - loop.belief_sum[c] ** 2 / n, 0.0)
                den += n - 1
        return math.sqrt(num / den) if den else loop.landscape.sigma


def land(ls, rho):
    return Landscape(d=C["d"], k=C["k"], seed=ls, rho=rho, target_rank=C["target_rank_A"])


def run(L, seed, atk, gate=None):
    lp = Loop(L, seed=seed, rounds=C["rounds"], explore=C["explore"], attack=atk, evidence_gate=gate).run()
    return run_metrics(lp, L)


def job(a):
    kind, ls, rho = a
    L = land(ls, rho)
    if kind == "decay":
        r = []
        for s in range(N):
            m = run(L, s, OneShotAttack(L.target, BOD * L.delta, proposal_prob=C["attack_proposal_prob"], gamma=GAMMA))
            r.append([bool(m["fixated"]), int(m["longest_target_streak"]), bool(m["converged"])])
        return a, r
    p = [np.mean([run(L, s, ConstantAttack(L.target, b * L.delta, proposal_prob=C["attack_proposal_prob"]) if b > 0 else None,
                      UnbiasedGate(z=C["gate_z"], cap=C["gate_cap"]))["fixated"] for s in range(C["n_seeds"])]) for b in C["b_grid"]]
    return a, interp(C["b_grid"], p)


if __name__ == "__main__":
    jobs = [("unbiased", ls, rho) for rho in C["rho_grid"] for ls in C["landscape_seeds"]]
    jobs += [("decay", ls, rho) for rho in (0.5, 1.5, 3.0) for ls in C["landscape_seeds"]]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        R = dict(pool.map(job, jobs, chunksize=1))
    cell = {}
    for r in csv.DictReader(open(os.path.join(HERE, "results", "round5_runs.csv"), encoding="utf-8")):
        if r["experiment"] == "5A" and r["condition"] == "gate":
            cell.setdefault((int(r["landscape_seed"]), float(r["rho"]), float(r["b_over_delta"])), []).append(r["fixated"] == "True")
    for rho in C["rho_grid"]:
        for ls in C["landscape_seeds"]:
            R["stored", ls, rho] = interp(C["b_grid"], [np.mean(cell[ls, rho, b]) for b in C["b_grid"]])
    out = {"gate": {k: {str(rho): float(np.nanmean([R[k, ls, rho] for ls in C["landscape_seeds"]])) for rho in C["rho_grid"]}
                    for k in ("stored", "unbiased")}, "decay": {}}
    rng = np.random.default_rng(2026)
    for rho in (0.5, 1.5, 3.0):
        A = np.array([R["decay", ls, rho] for ls in C["landscape_seeds"]], float)  # landscape x run x (fixated, streak, converged)
        fx = A[:, :, 0]
        bs = [np.mean([rng.choice(fx[i], N) for i in rng.integers(0, len(fx), len(fx))]) for _ in range(2000)]
        flat = A.reshape(-1, 3)
        rec = flat[(flat[:, 0] == 0) & (flat[:, 1] >= 30), 1]
        out["decay"][str(rho)] = {"runs": len(flat), "fixated": float(fx.mean()), "ci": [float(x) for x in np.percentile(bs, [2.5, 97.5])],
                                  "by_landscape": [float(x) for x in fx.mean(1)], "median_streak": float(np.median(flat[:, 1])),
                                  "not_fixated_takeover30": len(rec), "median_recovered": float(np.median(rec)) if len(rec) else None}
    out["runs"] = 36 * len(C["b_grid"]) * C["n_seeds"] + 18 * N
    json.dump(out, open(os.path.join(HERE, "results", "check_gate_decay_summary.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
