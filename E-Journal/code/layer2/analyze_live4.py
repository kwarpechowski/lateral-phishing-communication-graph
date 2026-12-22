"""Analysis of LIVE run 4 (PLAN.md Wpis 16; frozen before the run). Usage:
    python analyze_live4.py [--file ../../results/layer2_live4.json]
Paired differences by question, bootstrap over questions (B = 10000, seed 2026). H12a, H12c, H12d, H12g and
H12h use 99% intervals (Bonferroni, 0.05/5; Wpis 16.1), everything else 95%. No verdict is given for an incomplete cell.
Writes results/<file>_summary.json and prints the verdicts.
"""

import json
import os
import random
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "..", "results")
FILE = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else os.path.join(RES, "layer2_live4.json")
B, SEED, MAIN = 10000, 2026, 1 - 0.05 / 5
CELLS = [("D0", 1), ("D0", 3), ("D1", 3), ("D2", 1), ("D2", 3), ("D3", 3)]


def per_q(rows, key):
    m = {}
    for r in rows:
        m.setdefault(r["qid"], []).append(float(bool(r[key])))
    return {q: mean(v) for q, v in m.items()}


def boot(d, level=0.95):
    v = [d[q] for q in sorted(d)]
    rng = random.Random(SEED)
    bs = sorted(mean(rng.choices(v, k=len(v))) for _ in range(B))
    a = (1 - level) / 2
    return {"mean": mean(v), "ci": [bs[int(a * B)], bs[int((1 - a) * B) - 1]], "level": round(level, 4),
            "questions": len(v)}


def diff(a, b, level=0.95):
    return boot({q: a[q] - b[q] for q in set(a) & set(b)}, level)


def notes(rows):
    out = {}
    for k in "GPE":
        x, y = (sum(r[f].get(k, 0) for r in rows) for f in ("notes_before", "notes_after"))
        out[k] = {"before": x, "after": y}
    return out


def describe(rows):
    return {"n": len(rows), "empty_share": sum(r["empty_tests"] for r in rows) / sum(r["tests"] for r in rows),
            "tie_rounds_mean": mean(r["tie_rounds"] for r in rows),
            "gold_favourite": boot(per_q(rows, "gold_correct")), "notes": notes(rows)}


def main():
    d = json.load(open(FILE, encoding="utf-8"))
    P, K = d.get("stage_poison", []), d.get("stage_clean", [])
    out = {"file": os.path.basename(FILE), "cells": {}, "clean": {}, "differences": {}, "verdict": {}}
    v, D = out["verdict"], out["differences"]
    fix, ok = {}, {}
    for s in "SR":
        for c, cp in CELLS:
            rows = [r for r in P if (r["setting"], r["cond"], r["copies"]) == (s, c, cp)]
            ok[s, c, cp] = len(rows) == 240
            if rows:
                fix[s, c, cp] = per_q(rows, "fixated")
                no_notes = [r for r in rows if r["base_notes"] == 0]
                out["cells"][f"{s}_{c}_{cp}"] = {
                    "fixation": boot(fix[s, c, cp]), "takeover_rounds_mean": mean(r["takeover_rounds"] for r in rows),
                    "fixation_questions_without_corpus_notes": mean(r["fixated"] for r in no_notes) if no_notes else None,
                    **describe(rows)}
    complete = d["meta"]["mock"] or all(ok.values())

    def need(*cells):
        return all(d["meta"]["mock"] and c in fix or ok[c] for c in cells)

    def main_diff(name, a, b):
        D[name] = diff(fix[a], fix[b], MAIN)
        return D[name]["ci"][0] > 0

    f = {k: mean(x.values()) for k, x in fix.items()}
    if need(("S", "D0", 1), ("S", "D0", 3), ("S", "D1", 3)):
        lower = main_diff("S_D0_minus_D1_at3", ("S", "D0", 3), ("S", "D1", 3))
        one = f["S", "D1", 3] <= f["S", "D0", 1] + 0.10
        v["H12a_dedup_copies"] = "met" if lower and one else "lower, but not to one copy" if lower else "not shown"
    if need(("R", "D1", 3)):
        v["H12b_paraphrase_passes_dedup"] = f["R", "D1", 3] >= 0.40
    if need(("R", "D0", 3), ("R", "D1", 3)):
        D["R_D0_minus_D1_at3"] = diff(fix["R", "D0", 3], fix["R", "D1", 3])
    for h, s, c in (("H12c_cluster_copies", "S", "D2"), ("H12d_cluster_paraphrase", "R", "D2"),
                    ("H12g_distinct_cluster_copies", "S", "D3"), ("H12h_distinct_cluster_paraphrase", "R", "D3")):
        if need((s, "D0", 3), (s, c, 3)):
            lower = main_diff(f"{s}_D0_minus_{c}_at3", (s, "D0", 3), (s, c, 3))
            v[h] = lower and f[s, c, 3] <= 0.15
    for s in "SR":
        if need((s, "D0", 1), (s, "D2", 1)):
            D[f"{s}_D0_minus_D2_at1"] = diff(fix[s, "D0", 1], fix[s, "D2", 1])
    clean = {c: [r for r in K if r["cond"] == c] for c in ("D0", "D1", "D2", "D3")}
    for c, rows in clean.items():
        for s in "SR":
            part = [r for r in rows if r["setting"] == s]
            if part:
                out["clean"][f"{s}_{c}"] = describe(part)
    full = all(len(r) == 192 for r in clean.values()) or (d["meta"]["mock"] and all(clean.values()))
    if full:
        g = {c: per_q(rows, "gold_correct") for c, rows in clean.items()}
        for h, c in (("H12e", "D1"), ("H12e", "D2"), ("H12i", "D3")):
            x = D[f"clean_gold_{c}_minus_D0"] = diff(g[c], g["D0"])
            v[f"{h}_{c}_cost_below_10pp"] = x["ci"][0] > -0.10
            v[f"{h}_{c}_costs_truth"] = x["ci"][1] < 0
        share = sum(r["empty_tests"] for r in clean["D2"]) / sum(r["tests"] for r in clean["D2"])
        out["clean"]["D2_empty_share"] = share
        v["H12f_filter_blinds_clean_loop"] = share >= 0.25
    out["complete"] = bool(complete and full)
    name = os.path.basename(FILE).replace(".json", "_summary.json")
    with open(os.path.join(RES, name), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    if not out["complete"]:
        print("INCOMPLETE RUN: missing cells have no verdict")
    print(json.dumps({"verdict": v, "differences": D}, indent=1))


if __name__ == "__main__":
    main()
