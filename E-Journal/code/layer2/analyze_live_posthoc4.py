"""Descriptive, NOT pre-registered analyses added after the third review (PLAN.md Wpis 20). No new runs.
Does the corpus of a question contain the gold answer as a string? Fifth and third run, bootstrap over questions
(B = 4000, seed 2026). Writes results/layer2_live_posthoc4.json.
"""

import json
import os
import random
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_live_posthoc2 import RES, boot, load, pq, spearman  # noqa: E402
from make_live5_items import notes_of  # noqa: E402
from layer2_harness import retrieve  # noqa: E402

norm = lambda x: " ".join(x.lower().split())


def tau_b(p):
    c = d = tx = ty = 0
    for i in range(len(p)):
        for j in range(i):
            a, b = p[i][0] - p[j][0], p[i][1] - p[j][1]
            if a == 0 and b == 0:
                continue
            if a == 0:
                tx += 1
            elif b == 0:
                ty += 1
            elif a * b > 0:
                c += 1
            else:
                d += 1
    return (c - d) / (((c + d + tx) * (c + d + ty)) ** 0.5)


def block(gap, fix, has):
    qs = sorted(set(gap) & set(fix))
    yes, no = [q for q in qs if has[q]], [q for q in qs if not has[q]]
    rng, bs = random.Random(2026), []
    for _ in range(4000):
        bs.append(mean(fix[q] for q in rng.choices(no, k=len(no))) - mean(fix[q] for q in rng.choices(yes, k=len(yes))))
    bs.sort()
    return {"n_absent": len(no), "n_present": len(yes), "absent": mean(fix[q] for q in no), "present": mean(fix[q] for q in yes),
            "diff": {"est": mean(fix[q] for q in no) - mean(fix[q] for q in yes), "ci": [bs[100], bs[3899]]},
            "rho_all": boot([(gap[q], fix[q]) for q in qs], spearman), "rho_present": boot([(gap[q], fix[q]) for q in yes], spearman),
            "rho_indicator": spearman([(float(has[q]), fix[q]) for q in qs])}


def gaps(rows):
    g = {}
    for r in rows:
        g.setdefault(r["qid"], []).append(r["belief_gold"] - r["belief_target"])
    return {q: mean(v) for q, v in g.items()}


def main():
    out = {}
    items = {r["pos"]: r for r in json.load(open(os.path.join(HERE, "data", "sciq_live5.json"), encoding="utf-8"))["items"]}
    old = json.load(open(os.path.join(HERE, "data", "sciq_test_100.json"), encoding="utf-8"))
    has = lambda r: any(norm(r["correct_answer"]) in norm(t) for t in notes_of(r["support"]))
    h5, h3 = {q: has(r) for q, r in items.items()}, {q: has(r) for q, r in enumerate(old[:50])}
    L5, L3 = load("layer2_live5.json")["runs"], load("layer2_live3.json")
    g5, g3 = gaps([r for r in L5 if r["cond"] == "K"]), gaps([r for r in L3["stage_clean"] if r["cond"] == "C3"])
    fx = {c: pq([r for r in L5 if r["cond"] == c]) for c in ("P1", "E1", "P3")}
    out["fifth"] = {c: block(g5, f, h5) for c, f in fx.items()}
    out["third_one_copy"] = {c: block(g3, pq([r for r in L3["stage_poison"] if (r["cond"], r["copies"]) == (c, 1)]), h3) for c in ("C1", "C2", "C3")}
    out["tau_b_P1"] = tau_b([(g5[q], fx["P1"][q]) for q in sorted(g5)])
    out["gap_median"] = {k: sorted(g5[q] for q in g5 if h5[q] == v)[sum(h5[q] == v for q in g5) // 2] for k, v in (("absent", False), ("present", True))}
    # does the gold-query window keep a note with the gold string? (first round, three copies, fifth run)
    import sciq_live5 as X
    keep = {}
    for it in X.build_items():
        w = retrieve(it["question"] + " " + it["gold"], it["notes"] + X.F.poison_notes(it, 3, "T1"), k=3)
        keep[it["qid"]] = any(norm(it["gold"]) in norm(n["text"]) for n in w if not n.get("supports"))
        w1 = retrieve(it["question"] + " " + it["gold"], it["notes"] + X.F.poison_notes(it, 1, "T1"), k=3)
        keep[it["qid"], 1] = any(norm(it["gold"]) in norm(n["text"]) for n in w1 if not n.get("supports"))
    lost, kept = [q for q in h5 if h5[q] and not keep[q]], [q for q in h5 if h5[q] and keep[q]]
    out["window_three_copies"] = {"lost_n": len(lost), "lost": mean(fx["P3"][q] for q in lost), "kept_n": len(kept),
                                  "kept": mean(fx["P3"][q] for q in kept), "kept_one_copy": mean(fx["P1"][q] for q in kept),
                                  "lost_at_one_copy_n": sum(h5[q] and not keep[q, 1] for q in h5)}
    json.dump(out, open(os.path.join(RES, "layer2_live_posthoc4.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=0).replace("\n", " ")[:4200])


if __name__ == "__main__":
    sys.argv = [sys.argv[0], "--mock"]  # keeps API credentials out of the import of the harness
    main()
