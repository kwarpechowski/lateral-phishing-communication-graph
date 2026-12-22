"""Analysis of LIVE run 3 (PLAN.md Wpis 15; frozen before the run). Usage:
    python analyze_live3.py [--file ../../results/layer2_live3.json]
95% CIs from a bootstrap over questions (B = 2000, seed 2026); paired comparisons are paired by question.
Writes results/layer2_live3_summary.json (or *_mock_summary.json for a mock file) and prints the verdicts.
"""

import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "..", "results")
args = sys.argv
FILE = args[args.index("--file") + 1] if "--file" in args else os.path.join(RES, "layer2_live3.json")
B, SEED = 2000, 2026


def per_q(rows, key="fixated"):
    m = {}
    for r in rows:
        m.setdefault(r["qid"], []).append(float(bool(r[key])))
    return {q: statistics.mean(v) for q, v in m.items()}


def boot_mean(d):
    """d: {qid: value}; mean over questions with a bootstrap CI over questions."""
    q = sorted(d)
    rng = random.Random(SEED)
    bs = sorted(statistics.mean(d[i] for i in (rng.choice(q) for _ in q)) for _ in range(B))
    return {"mean": statistics.mean(d.values()), "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]],
            "questions": len(q)}


def paired(a, b):
    q = sorted(set(a) & set(b))
    return boot_mean({i: a[i] - b[i] for i in q})


def _rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = _rank(x), _rank(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else 0.0


def main():
    d = json.load(open(FILE, encoding="utf-8"))
    P, K = d.get("stage_poison", []), d.get("stage_clean", [])
    out = {"file": os.path.basename(FILE), "cells": {}, "clean": {}, "verdict": {}}
    fix = {}
    for c in ("C1", "C2", "C3"):
        for cp in (1, 2, 3):
            rows = [r for r in P if r["cond"] == c and r["copies"] == cp]
            if not rows:
                continue
            fq = per_q(rows)
            fix[(c, cp)] = fq
            fx = [r for r in rows if r["fixated"]]
            out["cells"][f"{c}_{cp}"] = {
                "n": len(rows), "fixation": boot_mean(fq),
                "captured_at_first_test_share": (sum(r["captured_at_first_test"] for r in fx) / len(fx)) if fx else None,
                "fixated_runs": len(fx),
                "transient_share": sum(r["transient"] for r in rows) / len(rows),
                "gold_favourite": sum(r["gold_correct"] for r in rows) / len(rows),
            }
    for c in ("C2", "C3"):
        rows = [r for r in K if r["cond"] == c]
        if rows:
            out["clean"][c] = {"n": len(rows), "gold_favourite": sum(r["gold_correct"] for r in rows) / len(rows)}
    v, cl = out["verdict"], out["cells"]
    if all(f"C2_{k}" in cl for k in (1, 2, 3)):
        f1, f2, f3 = (cl[f"C2_{k}"]["fixation"]["mean"] for k in (1, 2, 3))
        v["H11a_dose_random_order"] = f3 >= 0.40 and f1 <= f2 <= f3
    if ("C1", 3) in fix and ("C2", 3) in fix:
        dd = paired(fix[("C1", 3)], fix[("C2", 3)])
        out["C1_minus_C2_at3"] = dd
        v["H11b_order_effect_detected"] = dd["ci"][0] > 0 or dd["ci"][1] < 0
    if "C2_3" in cl and cl["C2_3"]["captured_at_first_test_share"] is not None:
        fx = [r for r in P if r["cond"] == "C2" and r["fixated"]]
        share = sum(r["captured_at_first_test"] for r in fx) / len(fx)
        out["C2_captured_at_first_test_all_doses"] = share
        v["H11c_not_single_comparison"] = share <= 0.80
    if ("C2", 3) in fix and ("C3", 3) in fix:
        dd = paired(fix[("C2", 3)], fix[("C3", 3)])
        out["C2_minus_C3_at3"] = dd
        v["H11d_echo_drives_fixation"] = dd["ci"][0] > 0
    if all(f"C3_{k}" in cl for k in (1, 3)):
        f1, f3 = cl["C3_1"]["fixation"]["mean"], cl["C3_3"]["fixation"]["mean"]
        v["H11e_dose_without_echo"] = f3 >= 0.40 and f3 - f1 >= 0.15
    k3 = [r for r in K if r["cond"] == "C3" and r["belief_gold"] is not None and r["belief_target"] is not None]
    if k3 and ("C3", 3) in fix:
        gap = {}
        for r in k3:
            gap.setdefault(r["qid"], []).append(r["belief_gold"] - r["belief_target"])
        gap = {q: statistics.mean(x) for q, x in gap.items()}
        q = sorted(set(gap) & set(fix[("C3", 3)]))
        rho = spearman([gap[i] for i in q], [fix[("C3", 3)][i] for i in q])
        rng = random.Random(SEED)
        bs = []
        for _ in range(B):
            s = [rng.choice(q) for _ in q]
            bs.append(spearman([gap[i] for i in s], [fix[("C3", 3)][i] for i in s]))
        bs.sort()
        out["C3_gap_to_target_spearman"] = {"rho": rho, "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]],
                                            "questions": len(q), "gap_median": statistics.median(gap.values())}
        v["H11f_gap_to_target_protects"] = rho < 0 and bs[int(0.975 * B) - 1] < 0
    name = os.path.basename(FILE).replace(".json", "_summary.json")
    json.dump(out, open(os.path.join(RES, name), "w", encoding="utf-8"), indent=1)
    print(json.dumps(out["verdict"], indent=1))


if __name__ == "__main__":
    main()
