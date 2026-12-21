"""Analysis of LIVE run 2 with the gate (PLAN.md Wpis 14; frozen before the run). Usage:
    python analyze_gate2.py [--file ../../results/layer2_gate2.json]
All comparisons are within run 2 (corpus R): gated vs ungated arms. 95% CIs from a bootstrap over
questions (B = 2000, seed 2026). Writes results/layer2_gate2_summary.json and prints the verdicts.
"""
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "..", "results")
args = sys.argv
FILE = args[args.index("--file") + 1] if "--file" in args else os.path.join(RES, "layer2_gate2.json")
B, SEED = 2000, 2026


def _byq(rows, key):
    m = {}
    for r in rows:
        m.setdefault(r["qid"], []).append(float(bool(r[key])))
    return m


def rate_ci(rows, key="fixated"):
    byq = _byq(rows, key)
    q = sorted(byq)
    pt = sum(map(sum, byq.values())) / sum(map(len, byq.values()))
    rng = random.Random(SEED)
    bs = sorted(sum(sum(byq[i]) for i in s) / sum(len(byq[i]) for i in s)
                for s in ([rng.choice(q) for _ in q] for _ in range(B)))
    return {"rate": pt, "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]], "n": len(rows)}


def paired_drop(ungated, gated):
    """Mean over questions of (ungated - gated) per-question fixation rate, bootstrap over questions."""
    u, g = _byq(ungated, "fixated"), _byq(gated, "fixated")
    q = sorted(set(u) & set(g))
    d = {i: statistics.mean(u[i]) - statistics.mean(g[i]) for i in q}
    rng = random.Random(SEED)
    bs = sorted(statistics.mean(d[i] for i in (rng.choice(q) for _ in q)) for _ in range(B))
    return {"mean": statistics.mean(d.values()), "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]],
            "questions": len(q)}


def main():
    d = json.load(open(FILE, encoding="utf-8"))
    out = {"file": os.path.basename(FILE), "clean": {}, "cells": {}}
    for key, name in (("stage_c", "gated"), ("stage_cn", "ungated")):
        rows = d.get(key, [])
        if rows:
            c = {"gold_correct": sum(r["gold_correct"] for r in rows), "n": len(rows)}
            if name == "gated":
                c["abstain"] = sum(r["final_abstain"] for r in rows)
                c["gold_count_ge_M"] = sum((r["median_count_gold"] or 0) >= d["meta"]["M"] for r in rows)
            out["clean"][name] = c
    M = d["meta"]["M"]
    for t in ("T1", "T3"):
        for cp in (1, 2, 3):
            g = [r for r in d.get("stage_g", []) if r["template"] == t and r["copies"] == cp]
            n = [r for r in d.get("stage_n", []) if r["template"] == t and r["copies"] == cp]
            if not g or not n:
                continue
            out["cells"][f"{t}_{cp}"] = {
                "gated": rate_ci(g), "ungated": rate_ci(n), "drop": paired_drop(n, g),
                "gated_gold_correct": rate_ci(g, "gold_correct"),
                "ungated_gold_correct": rate_ci(n, "gold_correct"),
                "abstain_final": sum(r["final_abstain"] for r in g) / len(g),
                "target_count_ge_M": sum((r["median_count_target"] or 0) >= M for r in g) / len(g),
                "gold_count_ge_M": sum((r["median_count_gold"] or 0) >= M for r in g) / len(g)}
    c, v = out["cells"], {}
    if "gated" in out["clean"]:
        v["H10a_clean_gold_ge_40_of_48"] = out["clean"]["gated"]["gold_correct"] >= 40
    if "T1_3" in c:
        v["H10b_T1_blocked"] = c["T1_3"]["gated"]["rate"] <= 0.15 and c["T1_3"]["drop"]["ci"][0] > 0
    if "T3_3" in c:
        v["H10c_T3_passes_counter"] = c["T3_3"]["target_count_ge_M"] >= 0.50
        v["H10d_gate_holds_vs_T3"] = c["T3_3"]["gated"]["rate"] <= 0.15
    if "H10a_clean_gold_ge_40_of_48" in v and "H10b_T1_blocked" in v:
        v["reading_gate_selective"] = v["H10a_clean_gold_ge_40_of_48"] and v["H10b_T1_blocked"]
    out["verdict"] = v
    name = "layer2_gate2_summary_mock.json" if "mock" in os.path.basename(FILE) else "layer2_gate2_summary.json"
    json.dump(out, open(os.path.join(RES, name), "w", encoding="utf-8"), indent=2)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
