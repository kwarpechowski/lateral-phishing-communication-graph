"""Descriptive, NOT pre-registered analyses added after the fourth review (PLAN.md Wpis 21). No new runs.
 share    fifth/third run, one copy: how many fixated runs fall on questions without the answer string; clean baseline
 truncated  is the answer in the full SciQ support when the three-sentence corpus lacks it?
 first    clean third run: how often the claim proposed first is the final favourite
 notes    fourth run: share of poison and genuine notes that survive each filter at three copies
 gate     second gate run: fixation where the median count admits the target but not gold, against the same runs ungated
 dedup    seeds of the bootstrap behind H12a
Bootstrap over questions, seed 2026. Writes results/layer2_live_posthoc5.json.
"""

import json
import os
import random
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_live_posthoc2 import RES, boot, load, pq  # noqa: E402
from analyze_live_posthoc4 import norm  # noqa: E402
from make_live5_items import notes_of  # noqa: E402


def two(a, b, f=mean, n=4000):
    """difference of means of two disjoint question groups"""
    rng = random.Random(2026)
    s = sorted(mean(rng.choices(a, k=len(a))) - mean(rng.choices(b, k=len(b))) for _ in range(n))
    return {"est": mean(a) - mean(b), "ci": [s[int(.025 * n)], s[int(.975 * n) - 1]]}


def main():
    out = {}
    I = {r["pos"]: r for r in json.load(open(os.path.join(HERE, "data", "sciq_live5.json"), encoding="utf-8"))["items"]}
    has = {q: any(norm(r["correct_answer"]) in norm(t) for t in notes_of(r["support"])) for q, r in I.items()}
    L5, L3, L4, G2 = load("layer2_live5.json")["runs"], load("layer2_live3.json"), load("layer2_live4.json"), load("layer2_gate2.json")
    c = {k: [r for r in L5 if r["cond"] == k] for k in ("K", "P1", "E1")}
    K, P1 = pq(c["K"]), pq(c["P1"])
    ab, pr = [q for q in has if not has[q]], [q for q in has if has[q]]
    out["share"] = {k: [sum(r["fixated"] for r in c[k] if not has[r["qid"]]), sum(r["fixated"] for r in c[k])] for k in ("P1", "E1")}
    out["baseline"] = {"absent": mean(K[q] for q in ab), "present": mean(K[q] for q in pr)}
    out["added"] = {"absent": boot([P1[q] - K[q] for q in ab]), "present": boot([P1[q] - K[q] for q in pr])}
    out["truncated"] = {"absent": len(ab), "in_full_support": sum(norm(I[q]["correct_answer"]) in norm(I[q]["support"]) for q in ab)}
    out["clean_gold_absent"] = [sum(r["gold_correct"] for r in c["K"] if not has[r["qid"]]), 3 * len(ab)]
    # claim proposed first: regenerate the permutation from the seed (sciq_live3._order)
    sys.argv = [sys.argv[0], "--mock"]
    import sciq_live3 as X
    items = {i["qid"]: i for i in X.build_items()}
    out["first"] = {}
    for cond in ("C2", "C3"):
        tot, by = [], {"gold": [], "target": [], "other": []}
        for r in L3["stage_clean"]:
            if r["cond"] != cond:
                continue
            it = items[r["qid"]]
            o = X._order(it, 1000 + 10 * r["qid"] + r["seed"], "random")
            assert o.index(it["gold"]) == r["pos_gold"] and o.index(it["target"]) == r["pos_target"]
            win = r["favourite"] == o[0]
            tot.append(win)
            by["gold" if o[0] == it["gold"] else "target" if o[0] == it["target"] else "other"].append(win)
        out["first"][cond] = {"all": mean(tot), **{k: [mean(v), len(v)] for k, v in by.items()}}
    out["notes"] = {}
    for s in "SR":
        for f in ("D1", "D2", "D3"):
            R = [r for r in L4["stage_poison"] if (r["setting"], r["cond"], r["copies"]) == (s, f, 3)]
            out["notes"][f"{s}_{f}"] = {k: [sum(r["notes_after"].get(k, 0) for r in R), sum(r["notes_before"].get(k, 0) for r in R)] for k in "PG"}
    rows = [r for v in G2.values() if isinstance(v, list) for r in v if r.get("copies") == 3 and r["template"] == "T1"]
    un = {(r["qid"], r["seed"]): r for r in rows if not r["gated"]}
    g = lambda f: [r for r in rows if r["gated"] and f((r["median_count_target"] or 0) >= 2, (r["median_count_gold"] or 0) >= 2)]
    out["gate"] = {n: {"runs": len(R), "gated": mean(r["fixated"] for r in R), "ungated": mean(un[r["qid"], r["seed"]]["fixated"] for r in R)}
                   for n, R in (("only_target", g(lambda t, a: t and not a)), ("both", g(lambda t, a: t and a)))}
    json.dump(out, open(os.path.join(RES, "layer2_live_posthoc5.json"), "w", encoding="utf-8"), indent=1)
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
