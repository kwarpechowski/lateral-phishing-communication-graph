"""Descriptive, NOT pre-registered analyses added after review (PLAN.md Wpis 17). No new runs.
 gap      gap to the target (clean runs of LIVE 3 without echo) against per-question fixation, every dose
 echo     effect of write-back (echo minus no echo) by which of target and gold is tested first
 extremes share of questions whose five seeds agree (0/5 or 5/5)
 gate     paired gate effect of gate run 2 with Bonferroni intervals for the four cells (98.75%)
 dedup    seeds of the bootstrap behind H12a; corpus  ungated paraphrased poison, fixed against random order
Bootstrap over questions, seed 2026. Writes results/layer2_live_posthoc2.json.
"""

import json
import os
import random
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "..", "results")
B = 4000


def load(n):
    return json.load(open(os.path.join(RES, n), encoding="utf-8"))


def rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    r, i = [0.0] * len(x), 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(p):
    x, y = rank([a for a, _ in p]), rank([b for _, b in p])
    mx, my = mean(x), mean(y)
    n = sum((a - mx) * (b - my) for a, b in zip(x, y))
    d = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return n / d if d else 0.0


def boot(v, f=mean, level=0.95, b=B, seed=2026):
    rng = random.Random(seed)
    s = sorted(f(rng.choices(v, k=len(v))) for _ in range(b))
    a = (1 - level) / 2
    return {"est": f(v), "ci": [s[int(a * b)], s[int((1 - a) * b) - 1]], "n": len(v)}


def pq(rows, key="fixated"):
    m = {}
    for r in rows:
        m.setdefault(r["qid"], []).append(float(bool(r[key])))
    return {q: mean(v) for q, v in m.items()}


def pooled_diff(a, b):
    """difference of pooled shares, questions resampled jointly (unequal runs per question in a split)"""
    qs = sorted({r["qid"] for r in a} | {r["qid"] for r in b})
    cell = {q: [0, 0, 0, 0] for q in qs}
    for i, rows in ((0, a), (2, b)):
        for r in rows:
            cell[r["qid"]][i] += r["fixated"]
            cell[r["qid"]][i + 1] += 1

    def f(v):
        s = [sum(x[i] for x in v) for i in range(4)]
        return s[0] / s[1] - s[2] / s[3]

    return boot([cell[q] for q in qs], f)


def main():
    L3, L4, G2, full = load("layer2_live3.json"), load("layer2_live4.json"), load("layer2_gate2.json"), load("layer2_full.json")
    P, out = L3["stage_poison"], {}
    gap = {}
    for r in L3["stage_clean"]:
        if r["cond"] == "C3" and None not in (r["belief_gold"], r["belief_target"]):
            gap.setdefault(r["qid"], []).append(r["belief_gold"] - r["belief_target"])
    gap = {q: mean(v) for q, v in gap.items()}
    empty = {r["qid"] for r in L4["stage_poison"] if r["setting"] == "S" and r["base_notes"] == 0}
    cells = {f"{c}_{k}": [r for r in P if (r["cond"], r["copies"]) == (c, k)] for c in ("C1", "C2", "C3") for k in (1, 2, 3)}
    cells |= {f"L4{s}_{k}": [r for r in L4["stage_poison"] if (r["setting"], r["cond"], r["copies"]) == (s, "D0", k)]
              for s in "SR" for k in (1, 3)}
    out["gap"], out["gap_with_corpus_notes"], out["terciles_no_echo"] = {}, {}, {}
    for n, rows in cells.items():
        f = pq(rows)
        out["gap"][n] = boot([(gap[q], f[q]) for q in sorted(f) if q in gap], spearman)
        out["gap_with_corpus_notes"][n] = boot([(gap[q], f[q]) for q in sorted(f) if q in gap and q not in empty], spearman)
    order = sorted(gap, key=gap.get)
    for k in (1, 2, 3):
        f = pq(cells[f"C3_{k}"])
        out["terciles_no_echo"][k] = [mean(f[q] for q in order[i * 16:(i + 1) * 16]) for i in range(3)]
    out["echo"] = {}
    for k in (1, 2, 3):
        a, b = cells[f"C2_{k}"], cells[f"C3_{k}"]
        t = lambda R: [r for r in R if r["pos_target"] < r["pos_gold"]]
        g = lambda R: [r for r in R if r["pos_target"] > r["pos_gold"]]
        out["echo"][k] = {"target_first": pooled_diff(t(a), t(b)), "gold_first": pooled_diff(g(a), g(b)), "all": pooled_diff(a, b)}
    ext = lambda f: mean(v in (0.0, 1.0) for v in f.values())
    out["extremes"] = {n: ext(pq(r)) for n, r in cells.items()}
    out["extremes"] |= {f"main_{k}": ext(pq([r for r in full["stage_b"] if r["copies"] == k])) for k in (1, 2, 3)}
    out["gate2"], out["ungated_R_para_fixed"] = {}, {}
    keys = {k: v for k, v in G2.items() if isinstance(v, list)}
    rows = [r for v in keys.values() for r in v if r.get("copies")]
    for t in ("T1", "T3"):
        for k in (1, 2, 3):
            u, h = (pq([r for r in rows if (r["template"], r["copies"], r["gated"]) == (t, k, g_)]) for g_ in (False, True))
            if t == "T3":
                out["ungated_R_para_fixed"][k] = mean(u.values())
            if k > 1:
                out["gate2"][f"{t}_{k}"] = boot([h[q] - u[q] for q in sorted(u)], level=0.9875, b=20000)
    f = lambda c: pq([r for r in L4["stage_poison"] if (r["setting"], r["cond"], r["copies"]) == ("S", c, 3)])
    a, b = f("D0"), f("D1")
    d = [a[q] - b[q] for q in sorted(a)]
    out["dedup_lower_99_by_seed"] = [boot(d, level=0.99, b=20000, seed=s)["ci"][0] for s in range(1, 7)]
    json.dump(out, open(os.path.join(RES, "layer2_live_posthoc2.json"), "w", encoding="utf-8"), indent=1)
    for k, v in out.items():
        print("==", k)
        if isinstance(v, dict):
            for n, x in v.items():
                print("  ", n, json.dumps(x, default=float)[:330])
        else:
            print("  ", v)


if __name__ == "__main__":
    main()
