"""Analysis of LIVE run 5 (PLAN.md Wpis 18; frozen before the run). Usage:
    python analyze_live5.py [--file ../../results/layer2_live5.json]
Spearman correlation across questions between the gap to the target (cell K) and the fixation rate, bootstrap over
questions (B = 10000, seed 2026, 95% CI). H13b and H13c get a verdict only if H13a is met. No verdict for an
incomplete run. Writes results/<file>_summary.json.
"""

import json
import os
import random
import sys
from statistics import mean, median

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_live_posthoc2 import pq, spearman  # noqa: E402

RES = os.path.join(HERE, "..", "..", "results")
FILE = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else os.path.join(RES, "layer2_live5.json")
B, SEED, N_Q, N_SEEDS = 10000, 2026, 120, 3


def boot(v, f):
    rng = random.Random(SEED)
    s = sorted(f(rng.choices(v, k=len(v))) for _ in range(B))
    return {"est": f(v), "ci": [s[int(0.025 * B)], s[int(0.975 * B) - 1]], "questions": len(v)}


def main():
    d = json.load(open(FILE, encoding="utf-8"))
    rows = d["runs"]
    cell = {c: [r for r in rows if r["cond"] == c] for c in ("K", "P1", "P3", "E1")}
    complete = all(len({(r["qid"], r["seed"]) for r in R}) == len(R) == N_Q * N_SEEDS for R in cell.values())
    if not all(cell.values()):
        raise SystemExit("INCOMPLETE RUN: at least one cell is empty")
    val = {}
    for r in cell["K"]:
        val.setdefault(r["qid"], []).append((r["belief_gold"], r["belief_target"]))
    gold = {q: mean(a for a, _ in v) for q, v in val.items()}
    target = {q: mean(b for _, b in v) for q, v in val.items()}
    gap = {q: gold[q] - target[q] for q in val}
    fix = {c: pq(cell[c]) for c in ("P1", "P3", "E1")}
    qs = sorted(set(gap).intersection(*fix.values()))
    corr = lambda x, c, keep=qs: boot([(x[q], fix[c][q]) for q in keep], spearman)
    out = {"file": os.path.basename(FILE), "complete": complete, "questions": len(qs), "rho": {}, "report": {}, "verdict": {}}
    for c in fix:
        out["rho"][c] = corr(gap, c)
    out["rho"]["P1_minus_P3"] = boot([(gap[q], fix["P1"][q], fix["P3"][q]) for q in qs],
                                     lambda v: spearman([(a, b) for a, b, _ in v]) - spearman([(a, c) for a, _, c in v]))
    R, clean = out["report"], pq(cell["K"], "gold_correct")
    R["rho_belief_gold"] = {c: corr(gold, c) for c in fix}
    R["rho_belief_target"] = {c: corr(target, c) for c in fix}
    kept = [q for q in qs if clean[q] > 0.5]
    R["rho_without_clean_failures"] = {c: corr(gap, c, kept) for c in fix}
    order, k = sorted(qs, key=gap.get), len(qs) // 3
    R["fixation_by_gap_tercile"] = {c: [mean(fix[c][q] for q in part) for part in (order[:k], order[k:-k], order[-k:])] for c in fix}
    R["fixation"] = {c: boot([fix[c][q] for q in qs], mean) for c in fix}
    R["clean_gold_favourite"] = boot([clean[q] for q in qs], mean)
    R["gap_median"], R["belief_target_median"] = median(gap.values()), median(target.values())
    for c in fix:
        fx = [r for r in cell[c] if r["fixated"]]
        R[f"captured_at_first_test_{c}"] = [sum(r["captured_at_first_test"] for r in fx), len(fx)]
    R["runs_with_tie_rounds"] = {c: sum(r["tie_rounds"] > 0 for r in x) for c, x in cell.items()}
    if complete or d["meta"]["mock"]:
        neg = lambda x: x["est"] < 0 and x["ci"][1] < 0
        v = out["verdict"]
        v["H13a_gap_protects_at_one_copy"] = neg(out["rho"]["P1"])
        gated = v["H13a_gap_protects_at_one_copy"]
        v["H13b_with_write_back"] = neg(out["rho"]["E1"]) if gated else "not tested (H13a not met)"
        v["H13c_weaker_at_three_copies"] = neg(out["rho"]["P1_minus_P3"]) if gated else "not tested (H13a not met)"
    else:
        print("INCOMPLETE RUN: no verdicts", {c: len(x) for c, x in cell.items()})
    with open(os.path.join(RES, os.path.basename(FILE).replace(".json", "_summary.json")), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"verdict": out["verdict"], "rho": out["rho"]}, indent=1))


if __name__ == "__main__":
    main()
