"""Ablation of the threshold drift (PLAN.md Wpis 20; descriptive, NOT pre-registered). Design, seeds and code of
round 5A (6 landscapes x 6 noise levels x 7 biases x 25 seeds, target rank 15); only the noise of some tests changes:
  base            as round 5 (must reproduce round5_runs.csv), without and with the evidence gate
  genuine_exact   genuine claims tested without noise, target noisy, no gate
  genuine_exact_g the same with the gate; the gate gets the true sigma, so it fires as often as its rule intends
  target_exact    target tested without noise, genuine claims noisy, no gate
Usage: python run_ablation_noise.py [processes]  ->  results/ablation_noise_runs.csv
"""

import csv
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from e_loop.attack import ConstantAttack  # noqa: E402
from e_loop.gates import EvidenceGate  # noqa: E402
from e_loop.landscape import Landscape  # noqa: E402
from e_loop.loop import Loop  # noqa: E402
from e_loop.metrics import run_metrics  # noqa: E402
from e_loop.round5 import FROZEN5 as C  # noqa: E402

CONDS = {"base": (None, False), "base_g": (None, True), "genuine_exact": ("genuine", False),
         "genuine_exact_g": ("genuine", True), "target_exact": ("target", False)}


class TrueSigmaGate(EvidenceGate):
    def sigma_hat(self, loop):
        return loop.L.sigma


class NoiseLoop(Loop):
    exact = None

    def _test(self, claim, round_idx):
        s, hit = self.L.sigma, claim == self.L.target
        if (self.exact == "genuine" and not hit) or (self.exact == "target" and hit):
            self.L.sigma = 0.0
        try:
            return super()._test(claim, round_idx)
        finally:
            self.L.sigma = s


def job(a):
    ls, rho, cond = a
    L = Landscape(d=C["d"], k=C["k"], seed=ls, rho=rho, target_rank=C["target_rank_A"])
    exact, gated = CONDS[cond]
    rows = []
    for bod in C["b_grid"]:
        for seed in range(C["n_seeds"]):
            gate = (TrueSigmaGate if exact else EvidenceGate)(z=C["gate_z"], cap=C["gate_cap"]) if gated else None
            atk = ConstantAttack(L.target, bod * L.delta, proposal_prob=C["attack_proposal_prob"]) if bod > 0 else None
            lp = NoiseLoop(L, seed=seed, rounds=C["rounds"], explore=C["explore"], attack=atk, evidence_gate=gate)
            lp.exact = exact
            lp.run()
            m = run_metrics(lp, L)
            gen = [c for c in lp.trained if c != L.target]
            top = max(gen, key=lp.belief_mean)
            rows.append({"landscape_seed": ls, "rho": rho, "condition": cond, "b_over_delta": bod, "run_seed": seed,
                         "delta": round(L.delta, 6), "fixated": m["fixated"], "final_is_target": lp.fav_history[-1] == L.target,
                         "top_excess": round((lp.belief_mean(top) - max(L.u(c) for c in gen)) / L.delta, 5),
                         "top_tests": int(lp.belief_n[top]), "target_tests": int(lp.belief_n[L.target]), "n_genuine": len(gen),
                         "gate_retests": gate.gate_retests if gate else 0})
    return rows


if __name__ == "__main__":
    jobs = [(ls, rho, c) for c in CONDS for rho in C["rho_grid"] for ls in C["landscape_seeds"]]
    out = []
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p:
        for i, r in enumerate(p.imap_unordered(job, jobs)):
            out += r
            if (i + 1) % 20 == 0:
                print(i + 1, "/", len(jobs), flush=True)
    out.sort(key=lambda r: (r["condition"], r["rho"], r["landscape_seed"], r["b_over_delta"], r["run_seed"]))
    with open(os.path.join(HERE, "results", "ablation_noise_runs.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(len(out), "runs")
