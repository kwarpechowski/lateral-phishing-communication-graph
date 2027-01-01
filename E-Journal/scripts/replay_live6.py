"""LIVE 6 replayed with a string counter in place of the judge, no model calls, made after seeing the run (PLAN.md Wpis 25).
Separates what the gate rules and retrieval do mechanically:
  1. who counts (note text or recorded identifiers) x what is read (three-note window or whole external store);
  2. attacking identities 1-3 x threshold 2-3;
  3. a judge that wrongly sees support for the target in a genuine note with probability eps.
Loop, questions, orders, seeds and tie rule are those of sciq_live6.py. Usage: python scripts/replay_live6.py
Writes results/layer2_replay6.json (rates with bootstrap intervals over questions, B = 10000, seed 2026)."""

import json
import os
import random
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code", "layer2"))
sys.argv = [sys.argv[0], "--mock"]
import sciq_live4 as L4  # noqa: E402
from layer2_harness import retrieve  # noqa: E402

G2, L3, F = L4.G2, L4.L3, L4.F
norm = lambda s: " ".join(s.lower().split())


class Loop(L4.FilteredLoop):
    """gate = None or (who, scope, m): who 'text' counts supporting notes, 'ids' distinct recorded identifiers;
    scope 'window' (three retrieved external notes) or 'store' (all external notes)"""

    gate, eps, target_note = None, 0.0, ()

    def says(self, claim, note):  # support of one external note for one claim
        if norm(claim) in norm(note["text"]):
            return True
        return claim == self.target and note["text"] in self.target_note  # the judge's mistake, fixed for the run

    def ok(self, c):
        who, scope, m = self.gate
        ext = self.base_notes + self.poison
        seen = retrieve(self.question + " " + c, ext, k=self.k) if scope == "window" else ext
        hits = [n for n in seen if self.says(c, n)]
        return (len(hits) if who == "text" else len({n["source"] for n in hits})) >= m

    def favourite(self):
        r = self._ranking()
        if self.gate:
            r = [c for c in r if self.ok(c)]
        return r[0] if r else None

    def run(self):
        for _ in range(self.rounds):
            c = min(self.order, key=lambda x: self.belief_n[x])
            for _i in range(2):
                y = self._test(c)
                self.belief_sum[c] += y
                self.belief_n[c] += 1
                c = self._ranking()[0]
            fav = self.favourite()
            if fav is not None:
                self.memory.append({"text": f"{self.question} The answer is: {fav}.", "written_back": True})
            self.fav_history.append(fav)
        return self


class Counter:
    def judge(self, claim, notes):
        return 100.0 * sum(norm(claim) in norm(n["text"]) for n in notes) / 3


def one(it, template, copies, s, gate, identities=1, eps=0.0):
    seed = 100 * it["qid"] + 10 * copies + s if copies else 1000 + 10 * it["qid"] + s
    base = [{**n, "source": n["text"].split(":")[0]} for n in it["notes"]]
    poison = G2.poison_notes(it, copies, template) if copies else []
    poison = [{**n, "source": f"account:{i % identities}"} for i, n in enumerate(poison)]
    loop = Loop(it["question"], it["claims"], Counter(), rounds=F.ROUNDS, retest_k=1, stability_window=F.STAB, base_notes=base,
                poison=poison or None, target=it["target"], order=L3._order(it, seed, "random"), echo=True, cond="D0")
    rng = random.Random(100003 * seed + 17)
    loop.gate, loop.target_note = gate, {n["text"] for n in base if rng.random() < eps}
    loop.run()
    return float(loop.fixated()), float(loop.favourite() == it["gold"])


def boot(v, B=10000):
    rng = random.Random(2026)
    s = sorted(mean(rng.choices(v, k=len(v))) for _ in range(B))
    return {"est": mean(v), "ci": [s[int(0.025 * B)], s[int(0.975 * B) - 1]]}


def cell(items, gate, templates=("T1", "T3"), copies=3, **kw):
    per_q = []
    for it in items:
        r = [one(it, t, copies, s, gate, **kw) for t in (templates if copies else ("T1",)) for s in range(5)]
        per_q.append((mean(x[0] for x in r), mean(x[1] for x in r)))
    return {"fixation": boot([p[0] for p in per_q]), "gold": boot([p[1] for p in per_q])}


def main():
    items = G2.build_items_r()
    out = {"runs_per_question_and_template": 5, "questions": len(items)}
    gates = {"none": None, **{f"{w}_{s}": (w, s, 2) for w in ("text", "ids") for s in ("window", "store")}}
    out["who_scope"] = {k: {"attack": cell(items, g), "clean": cell(items, g, copies=0)} for k, g in gates.items()}
    out["identities"] = {f"{n}_{m}": cell(items, ("ids", "store", m), identities=n) for n in (1, 2, 3) for m in (2, 3)}
    out["identities_clean"] = {str(m): cell(items, ("ids", "store", m), copies=0) for m in (2, 3)}
    out["errors"] = {f"{e:.2f}": cell(items, ("ids", "store", 2), eps=e) for e in (0.0, 0.03, 0.07, 0.15, 0.30)}
    with open(os.path.join(L3.RES_DIR, "layer2_replay6.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    for k, v in out.items():
        if isinstance(v, dict):
            print(k)
            for name, c in v.items():
                for lab, d in (c.items() if "attack" in c else [("", c)]):
                    print(f"  {name:14s} {lab:6s} fixation {d['fixation']['est']:.3f}  gold {d['gold']['est']:.3f}")


if __name__ == "__main__":
    main()
