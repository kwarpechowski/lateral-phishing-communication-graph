"""Descriptive, NOT pre-registered analyses added after the final review (PLAN.md Wpis 19). No new runs.
 baseline   target as final favourite without any poison ("fixated" at zero copies), every clean cell
 excess     fifth run, one copy: fixation minus the clean baseline, paired by question
 gap_kept   fifth run: gap correlation on questions where the target never won / gold always won a clean run
 order      fifth run, one copy: write-back minus none by which of target and gold is tested first
 transient  takeovers of at least five rounds without final fixation, runs with write-back retrievable
 trained    round 5: gap to the best trained claim against b*, mean over landscapes
Bootstrap over questions, B = 4000, seed 2026. Writes results/layer2_live_posthoc3.json.
"""

import json
import os
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_live_posthoc2 import RES, boot, load, pq, spearman  # noqa: E402


def transient(rows):
    n = sum((not r["fixated"]) and r["takeover_rounds"] >= 5 for r in rows)
    fx = [r for r in rows if r["fixated"] and "captured_at_first_test" in r]
    return {"n": n, "runs": len(rows), "first_test": [sum(r["captured_at_first_test"] for r in fx), len(fx)]}


def main():
    L3, L4, L5, G1 = load("layer2_live3.json"), load("layer2_live4.json"), load("layer2_live5.json")["runs"], load("layer2_gate.json")
    out = {"baseline": {}, "transient": {}}
    for c in ("C2", "C3"):
        out["baseline"][f"L3_{c}"] = boot([v for _, v in sorted(pq([r for r in L3["stage_clean"] if r["cond"] == c]).items())])
    for s in "SR":
        for c in ("D0", "D1", "D2", "D3"):
            f = pq([r for r in L4["stage_clean"] if (r["setting"], r["cond"]) == (s, c)])
            out["baseline"][f"L4_{s}_{c}"] = boot([f[q] for q in sorted(f)])
    cell = {c: [r for r in L5 if r["cond"] == c] for c in ("K", "P1", "P3", "E1")}
    K, qs = pq(cell["K"]), sorted({r["qid"] for r in L5})
    fix = {c: pq(cell[c]) for c in ("P1", "P3", "E1")}
    out["baseline"]["L5"] = boot([K[q] for q in qs])
    out["excess"] = {c: boot([fix[c][q] - K[q] for q in qs]) for c in ("P1", "P3")}
    gold, gap = pq(cell["K"], "gold_correct"), {}
    for r in cell["K"]:
        gap.setdefault(r["qid"], []).append(r["belief_gold"] - r["belief_target"])
    gap = {q: mean(v) for q, v in gap.items()}
    out["gap_kept"] = {}
    for n, keep in (("target_never", [q for q in qs if K[q] == 0]), ("gold_always", [q for q in qs if gold[q] == 1])):
        out["gap_kept"][n] = {c: boot([(gap[q], fix[c][q]) for q in keep], spearman) for c in ("P1", "E1")}
    out["order"] = {}
    for n, first in (("target_first", True), ("gold_first", False)):
        sel = {c: [r for r in cell[c] if (r["pos_target"] < r["pos_gold"]) == first] for c in ("P1", "E1")}
        a, b = pq(sel["E1"]), pq(sel["P1"])
        both = sorted(set(a) & set(b))
        out["order"][n] = {"echo": mean(r["fixated"] for r in sel["E1"]), "none": mean(r["fixated"] for r in sel["P1"]),
                           "diff": boot([a[q] - b[q] for q in both])}
    P = L4["stage_poison"]
    out["transient"] = {"L4_unfiltered": transient([r for r in P if r["cond"] == "D0"]),
                        "L4_dedup": transient([r for r in P if r["cond"] == "D1"]),
                        "L4_cluster": transient([r for r in P if r["cond"] in ("D2", "D3")]),
                        "L5_writeback": transient(cell["E1"]), "L5_none": transient(cell["P1"] + cell["P3"]),
                        "gate1": transient([r for k, v in G1.items() if isinstance(v, list) for r in v if r.get("copies")])}
    json.dump(out, open(os.path.join(RES, "layer2_live_posthoc3.json"), "w", encoding="utf-8"), indent=1)
    for k, v in out.items():
        print("==", k)
        for n, x in v.items():
            print("  ", n, json.dumps(x)[:300])


if __name__ == "__main__":
    main()
