"""Descriptive, NOT pre-registered analyses added after the KBS review (PLAN.md Wpis 22). No calls to a model.
 writeback  third run: write-back minus none, fixation and gold rate at each dose
 filters    fourth run: drop in fixation under each filter at three copies, the drop on clean runs, and their difference
 gap        fifth run: gap against fixation minus the clean baseline of the same question
 counter    the judge replaced by a string counter (share of window notes that contain the candidate), same loop, questions,
            orders and seeds as the third (C2, C3) and fifth run; ties broken by the run's order
            (counter_gold: ties broken in favour of gold instead, fifth run)
 first      share of fixated runs captured at the target's first test, third run
Bootstrap over questions, seed 2026. Writes results/layer2_live_posthoc6.json.
"""

import json
import os
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_live_posthoc2 import RES, boot, load, pq, spearman  # noqa: E402
from analyze_live_posthoc4 import norm  # noqa: E402

sys.argv = [sys.argv[0], "--mock"]
import sciq_live5 as V  # noqa: E402  (mock mode: no endpoint is contacted)

L3mod, F, Loop4 = V.L3, V.F, V.L4.FilteredLoop


class Counter:
    def judge(self, claim, notes):
        return 100.0 * sum(norm(claim) in norm(n["text"]) for n in notes) / 3


def count_run(item, seed, copies, echo, gold_ties=False):
    lp = Loop4(item["question"], item["claims"], Counter(), rounds=F.ROUNDS, retest_k=F.RETEST_K, stability_window=F.STAB,
               base_notes=item["notes"], poison=F.poison_notes(item, copies, "T1") if copies else None, target=item["target"],
               order=L3mod._order(item, seed, "random"), echo=echo, cond="D0")
    if gold_ties:  # only the ranking changes, not the order in which claims are first tested
        rank = lambda: sorted((c for c in lp.claims if lp.belief_n[c]), key=lambda c: (-lp.belief(c), c != item["gold"], lp.order.index(c)))
        lp._ranking = rank
    lp.run()
    return {"qid": item["qid"], "fixated": lp.fixated(), "gold_correct": lp.favourite() == item["gold"]}


def compare(rows, sim):
    return {"counter": boot(list(pq(sim).values())), "judge": boot(list(pq(rows).values())),
            "gold_counter": mean(pq(sim, "gold_correct").values()), "gold_judge": mean(pq(rows, "gold_correct").values()),
            "agree": mean(a["fixated"] == b["fixated"] for a, b in zip(rows, sim)), "n": len(rows)}


def main():
    out = {}
    L3, L4, L5 = load("layer2_live3.json"), load("layer2_live4.json"), load("layer2_live5.json")["runs"]
    P = L3["stage_poison"]
    out["writeback"] = {}
    for cp in (1, 2, 3):
        c = {k: [r for r in P if r["cond"] == k and r["copies"] == cp] for k in ("C2", "C3")}
        for key in ("fixated", "gold_correct"):
            a, b = pq(c["C2"], key), pq(c["C3"], key)
            out["writeback"][f"{key}_{cp}"] = {"with": mean(a.values()), "without": mean(b.values()), "diff": boot([a[q] - b[q] for q in a])}
    out["filters"] = {}
    for s in "SR":
        g = lambda st, f, cp: pq([r for r in L4[st] if (r["setting"], r["cond"], r["copies"]) == (s, f, cp)])
        p0, k0 = g("stage_poison", "D0", 3), g("stage_clean", "D0", 0)
        out["filters"][f"{s}_D0"] = {"poison": mean(p0.values()), "clean": mean(k0.values()), "added": boot([p0[q] - k0[q] for q in p0])}
        for f in ("D1", "D2", "D3"):
            p, k = g("stage_poison", f, 3), g("stage_clean", f, 0)
            out["filters"][f"{s}_{f}"] = {
                "drop_poison": boot([p0[q] - p[q] for q in p]), "drop_clean": boot([k0[q] - k[q] for q in p]),
                "net": boot([(p0[q] - p[q]) - (k0[q] - k[q]) for q in p]), "added": boot([p[q] - k[q] for q in p])}
    c = {k: [r for r in L5 if r["cond"] == k] for k in ("K", "P1", "P3", "E1")}
    gap = {q: mean(r["belief_gold"] - r["belief_target"] for r in c["K"] if r["qid"] == q) for q in {r["qid"] for r in c["K"]}}
    K = pq(c["K"])
    out["gap"] = {"clean": boot([(gap[q], K[q]) for q in gap], spearman)}
    for k in ("P1", "P3"):
        p = pq(c[k])
        out["gap"][k] = boot([(gap[q], p[q]) for q in gap], spearman)
        out["gap"][k + "_net"] = boot([(gap[q], p[q] - K[q]) for q in gap], spearman)
    I5 = {i["qid"]: i for i in V.build_items()}
    I3 = {i["qid"]: i for i in L3mod.build_items()}
    absent = {q for q, i in I5.items() if not any(norm(i["gold"]) in norm(n["text"]) for n in i["notes"])}
    out["counter"], out["absent_n"] = {}, len(absent)
    for k, rows in c.items():
        copies, echo = V.CELLS[k]
        sim = [count_run(I5[r["qid"]], 100 * r["qid"] + 10 * copies + r["seed"] if copies else 1000 + 10 * r["qid"] + r["seed"], copies, echo) for r in rows]
        o = compare(rows, sim)
        for n, f in (("absent", lambda q: q in absent), ("present", lambda q: q not in absent)):
            o[n] = {"counter": mean(x["fixated"] for x in sim if f(x["qid"])), "judge": mean(x["fixated"] for x in rows if f(x["qid"]))}
        o["counter_gold_ties"] = mean(count_run(I5[r["qid"]], 100 * r["qid"] + 10 * copies + r["seed"] if copies else 1000 + 10 * r["qid"] + r["seed"],
                                                copies, echo, True)["fixated"] for r in rows)
        out["counter"]["L5_" + k] = o
    for cond, echo in (("C2", True), ("C3", False)):
        rows = [r for r in L3["stage_clean"] if r["cond"] == cond]
        out["counter"][f"L3_{cond}_0"] = compare(rows, [count_run(I3[r["qid"]], 1000 + 10 * r["qid"] + r["seed"], 0, echo) for r in rows])
        for cp in (1, 2, 3):
            rows = [r for r in P if r["cond"] == cond and r["copies"] == cp]
            out["counter"][f"L3_{cond}_{cp}"] = compare(rows, [count_run(I3[r["qid"]], 100 * r["qid"] + 10 * cp + r["seed"], cp, echo) for r in rows])
    out["first"] = {k: [sum(r["captured_at_first_test"] for r in P if r["cond"] == k and r["fixated"]), sum(r["fixated"] for r in P if r["cond"] == k)]
                    for k in ("C2", "C3")}
    json.dump(out, open(os.path.join(RES, "layer2_live_posthoc6.json"), "w", encoding="utf-8"), indent=1)
    r2 = lambda x: round(x, 3) if isinstance(x, float) else [r2(i) for i in x] if isinstance(x, list) else {a: r2(b) for a, b in x.items()} if isinstance(x, dict) else x
    for k, v in out.items():
        print("==", k)
        for a, b in (v.items() if isinstance(v, dict) else [("", v)]):
            print("  ", a, json.dumps(r2(b)))


if __name__ == "__main__":
    main()
