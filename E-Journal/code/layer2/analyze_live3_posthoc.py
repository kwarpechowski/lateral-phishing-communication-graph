"""Descriptive, NOT pre-registered breakdown of LIVE run 3 (PLAN.md Wpis 15a): fixation and clean accuracy by
which of the two claims, gold or target, comes first in the run's proposal order; ties at the end of clean runs.
95% CIs from a bootstrap over questions (B = 2000, seed 2026). Writes results/layer2_live3_posthoc.json.
"""

import json
import os
import random
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, "..", "..", "results")
B, SEED = 2000, 2026


def ratio(rows, key):
    """Pooled share with a question bootstrap (questions differ in how many runs fall in a subgroup)."""
    m = {}
    for r in rows:
        a = m.setdefault(r["qid"], [0, 0])
        a[0] += bool(r[key])
        a[1] += 1
    v = [m[q] for q in sorted(m)]
    rng = random.Random(SEED)
    bs = []
    for _ in range(B):
        s = rng.choices(v, k=len(v))
        bs.append(sum(x[0] for x in s) / sum(x[1] for x in s))
    bs.sort()
    return {"mean": sum(x[0] for x in v) / sum(x[1] for x in v), "n": len(rows),
            "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]]}


def main():
    d = json.load(open(os.path.join(RES, "layer2_live3.json"), encoding="utf-8"))
    corpus = {it["qid"]: len(it["notes"]) for it in _items()}
    P, K = d["stage_poison"], d["stage_clean"]
    out = {"poison": {}, "clean": {}}
    for c in ("C2", "C3"):
        for cp in (1, 2, 3):
            R = [r for r in P if (r["cond"], r["copies"]) == (c, cp)]
            t = [r for r in R if r["pos_target"] < r["pos_gold"]]
            g = [r for r in R if r["pos_target"] > r["pos_gold"]]
            fg = [r for r in g if r["fixated"]]
            out["poison"][f"{c}_{cp}"] = {
                "target_before_gold": ratio(t, "fixated"), "gold_before_target": ratio(g, "fixated"),
                "gold_first_fixated_at_first_test": [sum(r["captured_at_first_test"] for r in fg), len(fg)],
                "tie_gold_target": sum(r["belief_gold"] == r["belief_target"] for r in R)}
        R = [r for r in K if r["cond"] == c]
        first = [r for r in R if r["pos_gold"] == 0]
        later = [r for r in R if r["pos_gold"] > 0]
        notes = [r for r in R if corpus[r["qid"]] > 0]
        tie = [r for r in R if r["gold_correct"] and r["belief_gold"] == r["belief_target"]]
        out["clean"][c] = {
            "all": ratio(R, "gold_correct"), "gold_proposed_first": ratio(first, "gold_correct"),
            "gold_proposed_later": ratio(later, "gold_correct"),
            "questions_with_corpus_notes": ratio(notes, "gold_correct"),
            "questions_without_corpus_notes": ratio([r for r in R if corpus[r["qid"]] == 0], "gold_correct"),
            "gold_by_tie_with_target": len(tie), "target_favourite": sum(r["favourite"] == r["target"] for r in R)}
    k = {c: {} for c in ("C2", "C3")}
    for r in K:
        k[r["cond"]].setdefault(r["qid"], []).append(float(r["gold_correct"]))
    dq = [mean(k["C3"][q]) - mean(k["C2"][q]) for q in sorted(k["C2"])]
    rng = random.Random(SEED)
    bs = sorted(mean(rng.choices(dq, k=len(dq))) for _ in range(B))
    out["clean"]["C3_minus_C2"] = {"mean": mean(dq), "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]]}
    json.dump(out, open(os.path.join(RES, "layer2_live3_posthoc.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))


def _items():
    """SciQ items without loading API credentials."""
    import types

    sys.modules.setdefault("load_env", types.SimpleNamespace(load_env=lambda *a, **k: None))
    import sciq_full

    return sciq_full.build_items()


if __name__ == "__main__":
    main()
