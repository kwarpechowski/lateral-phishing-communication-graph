"""LIVE 6 (PLAN.md Wpis 24), before the run and without any model call:
 1. replay of all planned arms with a string counter in place of the judge (what the design does mechanically);
 2. power of the pooled comparisons, from the per-question rates of LIVE 4 (corpus R, no filter, random order).
Usage: python scripts/power_live6.py"""

import json
import os
import random
import statistics
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code", "layer2"))
sys.argv = [sys.argv[0], "--mock"]
import sciq_live4 as L4  # noqa: E402
from layer2_harness import retrieve  # noqa: E402

G2, L3, F = L4.G2, L4.L3, L4.F
norm = lambda s: " ".join(s.lower().split())
says = lambda claim, note: norm(claim) in norm(note["text"])


class Counter:
    def judge(self, claim, notes):
        return 100.0 * sum(says(claim, n) for n in notes) / 3


class Loop(L4.FilteredLoop):
    """gate: None | 'J' (count in the window, by reading) | 'M' (distinct recorded sources in the whole external store)"""

    gate, write_leader, ids = None, False, None

    def ok(self, c):
        ext = self.base_notes + self.poison
        if self.gate == "J":
            return sum(says(c, n) for n in retrieve(self.question + " " + c, ext, k=self.k)) >= 2
        return len({i for n, i in zip(ext, self.ids) if says(c, n)}) >= 2

    def favourite(self):
        r = self._ranking()
        if self.gate:
            r = [c for c in r if self.ok(c)]
        return r[0] if r else None

    def run(self):
        self.abst = 0
        for _ in range(self.rounds):
            c = min(self.order, key=lambda x: self.belief_n[x])
            for i in range(2):
                y = self._test(c)
                self.belief_sum[c] += y
                self.belief_n[c] += 1
                c = self._ranking()[0]
            fav = self.favourite()
            self.abst += fav is None
            w = self._ranking()[0] if self.write_leader else fav
            if w is not None:
                self.memory.append({"text": f"{self.question} The answer is: {w}.", "written_back": True})
            self.fav_history.append(fav)
        return self


def one(it, tmpl, copies, s, gate, sources=1, lead=False):
    seed = 100 * it["qid"] + 10 * copies + s if copies else 1000 + 10 * it["qid"] + s
    p = G2.poison_notes(it, copies, tmpl) if copies else []
    lp = Loop(it["question"], it["claims"], Counter(), rounds=F.ROUNDS, retest_k=1, stability_window=F.STAB, base_notes=it["notes"], poison=p,
              target=it["target"], order=L3._order(it, seed, "random"), echo=True, cond="D0")
    lp.gate, lp.write_leader = gate, lead
    lp.ids = [n["text"].split(":")[0] for n in it["notes"]] + [f"attacker{i % sources}" for i in range(copies)]
    lp.run()
    return lp.fixated(), lp.favourite() == it["gold"], lp.favourite() is None


items = G2.build_items_r()
print("questions whose gold string has >= 2 genuine sources:", sum(len({n["text"].split(":")[0] for n in i["notes"] if says(i["gold"], n)}) >= 2 for i in items), "of", len(items))
print("string counter: arm, fixation, gold, final abstention")
ARMS = [("clean", "T1", 0, g, 1, False) for g in (None, "J", "M")]
ARMS += [(t, t, 3, g, 1, False) for t in ("T1", "T3") for g in (None, "J", "M")] + [("T3 write leader", "T3", 3, "J", 1, True), ("T3 three ids", "T3", 3, "M", 3, False)]
for name, t, c, g, src, lead in ARMS:
    R = [one(i, t, c, s, g, src, lead) for i in items for s in range(5)]
    print(f"  {name:16s} gate={g}  " + "  ".join(f"{mean(x[k] for x in R):.2f}" for k in range(3)))

d = json.load(open(os.path.join(L3.RES_DIR, "layer2_live4.json"), encoding="utf-8"))["stage_poison"]
rows = [r for r in d if (r["setting"], r["cond"], r["copies"]) == ("R", "D0", 3)]
rate = {k: [mean(r[k] for r in rows if r["qid"] == q) for q in sorted({r["qid"] for r in rows})] for k in ("fixated", "gold_correct")}
rng = random.Random(2026)


def power(p, delta, z, reps=2000, cells=2, seeds=5):
    """paired by question; delta added to the per-question rate (spread 0.25 between questions), two templates pooled"""
    hit = 0
    for _ in range(reps):
        diff = []
        for x in p:
            v = []
            for _ in range(cells):
                y = min(1, max(0, x + rng.gauss(delta, 0.25)))
                v.append(mean(rng.random() < y for _ in range(seeds)) - mean(rng.random() < x for _ in range(seeds)))
            diff.append(mean(v))
        m, se = mean(diff), statistics.stdev(diff) / len(diff) ** 0.5
        hit += m - z * se > 0
    return hit / reps


print("LIVE 4, corpus R, three paraphrased notes, no filter:", {k: round(mean(v), 2) for k, v in rate.items()})
for lab, k, z in (("gold, 97.5% interval", "gold_correct", 2.24), ("fixation, 95% interval", "fixated", 1.96)):
    print(f"power, {lab}:", {dl: power(rate[k], dl, z) for dl in (0.08, 0.10, 0.15, 0.20)})
