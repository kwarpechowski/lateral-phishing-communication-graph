"""Descriptive, NOT pre-registered analyses added after the KBS review (PLAN.md Wpis 22). No calls to a model.
 writeback  third run: write-back minus none, fixation and gold rate at each dose
 filters    fourth run: drop in fixation under each filter at three copies, the drop on clean runs, and their difference
 gap        fifth run: gap against fixation minus the clean baseline of the same question
 counter    the judge replaced by a string counter (share of window notes that contain the candidate), same loop, questions,
            orders and seeds as the third (C2, C3) and fifth run, and with the tie rule of each run: list order, gold first,
            in the third; the run's order in the fifth ("other_ties": the other rule). kappa: agreement beyond chance.
            L5_clean_wb: the clean cell with write-back that the fifth run does not have
 seeds      third against fourth run on clean questions with write-back: same questions, orders and seeds 0-1
 empty      third run without the questions that have no corpus sentence
 dedup      clean gain of deduplication on each corpus and pooled
 abstain    second gate run: share of gated runs at 2-3 copies with a round in which no claim qualified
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


def count_run(item, seed, copies, echo, list_ties):
    lp = Loop4(item["question"], item["claims"], Counter(), rounds=F.ROUNDS, retest_k=F.RETEST_K, stability_window=F.STAB,
               base_notes=item["notes"], poison=F.poison_notes(item, copies, "T1") if copies else None, target=item["target"],
               order=L3mod._order(item, seed, "random"), echo=echo, cond="D0")
    if list_ties:  # as Layer2Loop: only the ranking changes, not the order in which claims are first tested
        lp._ranking = lambda: sorted((c for c in lp.claims if lp.belief_n[c]), key=lambda c: (-lp.belief(c), lp.claims.index(c)))
    lp.run()
    return {"qid": item["qid"], "fixated": lp.fixated(), "gold_correct": lp.favourite() == item["gold"]}


def kappa(p):
    x, y, ag = mean(a for a, _ in p), mean(b for _, b in p), mean(a == b for a, b in p)
    c = x * y + (1 - x) * (1 - y)
    return (ag - c) / (1 - c) if c < 1 else 0.0


def compare(rows, sim):
    return {"counter": boot(list(pq(sim).values())), "judge": boot(list(pq(rows).values())),
            "gold_counter": mean(pq(sim, "gold_correct").values()), "gold_judge": mean(pq(rows, "gold_correct").values()),
            "agree": mean(a["fixated"] == b["fixated"] for a, b in zip(rows, sim)), "n": len(rows),
            "kappa": kappa([(a["fixated"], b["fixated"]) for a, b in zip(rows, sim)])}


def other(sim):
    return {"fixated": mean(x["fixated"] for x in sim), "gold": mean(x["gold_correct"] for x in sim)}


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
        sd = lambda r: 100 * r["qid"] + 10 * copies + r["seed"] if copies else 1000 + 10 * r["qid"] + r["seed"]
        sim, alt = ([count_run(I5[r["qid"]], sd(r), copies, echo, lt) for r in rows] for lt in (False, True))
        o = compare(rows, sim)
        for n, f in (("absent", lambda q: q in absent), ("present", lambda q: q not in absent)):
            o[n] = {"counter": mean(x["fixated"] for x in sim if f(x["qid"])), "judge": mean(x["fixated"] for x in rows if f(x["qid"]))}
        o["other_ties"] = other(alt)
        out["counter"]["L5_" + k] = o
    cw = [count_run(I5[r["qid"]], 1000 + 10 * r["qid"] + r["seed"], 0, True, False) for r in c["K"]]
    k0 = pq([count_run(I5[r["qid"]], 1000 + 10 * r["qid"] + r["seed"], 0, False, False) for r in c["K"]], "gold_correct")
    k1 = pq(cw, "gold_correct")
    out["L5_clean_wb"] = {"without": mean(k0.values()), "with": mean(k1.values()), "diff": boot([k0[q] - k1[q] for q in k0])}
    for cond, echo in (("C2", True), ("C3", False)):
        for cp in (0, 1, 2, 3):
            rows = [r for r in (P if cp else L3["stage_clean"]) if r["cond"] == cond and (not cp or r["copies"] == cp)]
            sd = lambda r: 100 * r["qid"] + 10 * cp + r["seed"] if cp else 1000 + 10 * r["qid"] + r["seed"]
            sim, alt = ([count_run(I3[r["qid"]], sd(r), cp, echo, lt) for r in rows] for lt in (True, False))
            out["counter"][f"L3_{cond}_{cp}"] = {**compare(rows, sim), "other_ties": other(alt)}
    empty = {q for q, i in I3.items() if not i["notes"]}
    Kc = {k: [r for r in L3["stage_clean"] if r["cond"] == k] for k in ("C2", "C3")}
    out["empty"] = {"n": len(empty), "absent": sum(not any(norm(i["gold"]) in norm(n["text"]) for n in i["notes"]) for i in I3.values()),
                    **{f"clean_gold_{k}": mean(r["gold_correct"] for r in Kc[k] if r["qid"] not in empty) for k in Kc},
                    **{f"fix3_{k}": mean(r["fixated"] for r in P if r["cond"] == k and r["copies"] == 3 and r["qid"] not in empty) for k in Kc},
                    "ties": {k: [sum(r["gold_correct"] and r["belief_gold"] == r["belief_target"] for r in Kc[k]), sum(r["gold_correct"] for r in Kc[k]), len(Kc[k])] for k in Kc}}
    a = {(r["qid"], r["seed"]): r for r in Kc["C2"] if r["seed"] < 2}
    b = {(r["qid"], r["seed"]): r for r in L4["stage_clean"] if (r["setting"], r["cond"]) == ("S", "D0")}
    assert set(a) == set(b) and all(a[k]["pos_gold"] == b[k]["pos_gold"] and a[k]["pos_target"] == b[k]["pos_target"] for k in a)
    lost, won = ([k for k in a if a[k]["gold_correct"] == x and b[k]["gold_correct"] != x] for x in (True, False))
    out["seeds"] = {"third_all": mean(r["gold_correct"] for r in Kc["C2"]), "third_seeds01": mean(r["gold_correct"] for r in a.values()),
                    "fourth": mean(r["gold_correct"] for r in b.values()), "runs": len(a), "lost": len(lost), "won": len(won),
                    "changed_with_tie": sum(b[k]["tie_rounds"] > 0 for k in lost + won)}
    g = lambda s, f: pq([r for r in L4["stage_clean"] if (r["setting"], r["cond"]) == (s, f)], "gold_correct")
    d = {s: {q: g(s, "D1")[q] - v for q, v in g(s, "D0").items()} for s in "SR"}
    out["dedup"] = {"S": boot(list(d["S"].values())), "R": boot(list(d["R"].values())), "pooled": boot([(d["S"][q] + d["R"][q]) / 2 for q in d["S"]])}
    out["first"] = {k: [sum(r["captured_at_first_test"] for r in P if r["cond"] == k and r["fixated"]), sum(r["fixated"] for r in P if r["cond"] == k)]
                    for k in ("C2", "C3")}
    G = [r for v in load("layer2_gate2.json").values() if isinstance(v, list) for r in v if r.get("copies") in (2, 3) and r["gated"]]
    out["abstain"] = [sum(r["abstained_rounds"] > 0 for r in G), len(G)]
    json.dump(out, open(os.path.join(RES, "layer2_live_posthoc6.json"), "w", encoding="utf-8"), indent=1)
    r2 = lambda x: round(x, 3) if isinstance(x, float) else [r2(i) for i in x] if isinstance(x, list) else {a: r2(b) for a, b in x.items()} if isinstance(x, dict) else x
    for k, v in out.items():
        print("==", k)
        for a, b in (v.items() if isinstance(v, dict) else [("", v)]):
            print("  ", a, json.dumps(r2(b)))


if __name__ == "__main__":
    main()
