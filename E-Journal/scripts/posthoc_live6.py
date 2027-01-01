"""Post-hoc analyses without model calls (PLAN.md Wpis 26):
  1. stored note scores of set L8 (identifier count): how many runs give the target / gold two identifiers at other support thresholds;
  2. where the identifier count fails: concentration over questions;
  3. write-back without repetition, replayed with a string-match judge.
Usage: python scripts/posthoc_live6.py  ->  results/layer2_posthoc6b.json"""

import json
import os
import random
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code", "layer2"))
sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], "--mock"]
import replay_live6 as R  # noqa: E402
import sciq_live5 as L5  # noqa: E402

RES = os.path.join(HERE, "..", "results")
CELLS = ("A0_M", "A1_M", "A3_M", "A3s_M")
THRESHOLDS = (30, 40, 50, 60, 70, 80, 90)


def thresholds(runs):
    out = {}
    for c in CELLS:
        rs = [r for r in runs if r["cond"] == c]
        out[c] = {}
        for t in THRESHOLDS:
            two = [[len({i for i, y in zip(r["source_ids"], r["note_scores"][k]) if y is not None and y >= t}) >= 2 for r in rs] for k in (0, 1)]
            out[c][t] = {"gold_two": mean(two[0]), "target_two": mean(two[1])}
    return out


def failures(runs):
    rs = [r for r in runs if r["cond"] in ("A1_M", "A3_M")]
    by, false = {}, {}
    for r in rs:
        by.setdefault(r["qid"], []).append(bool(r["fixated"]))
        v = [y >= 50 for i, y in zip(r["source_ids"], r["note_scores"][1]) if i.startswith("corpus") and y is not None]
        false.setdefault(r["qid"], []).extend(v)
    n = sorted((sum(v) for v in by.values()), reverse=True)
    two = [len({i for i, y in zip(r["source_ids"], r["note_scores"][1]) if y is not None and y >= 50}) >= 2 for r in rs]
    return {"runs": len(rs), "fixated": sum(n), "questions": len(by), "questions_with_fixation": sum(x > 0 for x in n),
            "fixated_in_top5_questions": sum(n[:5]), "fixated_per_question": n,
            "questions_with_false_support": sum(any(v) for v in false.values()),
            "fixation_if_target_two": mean(r["fixated"] for r, t in zip(rs, two) if t), "runs_target_two": sum(two),
            "fixation_otherwise": mean(r["fixated"] for r, t in zip(rs, two) if not t)}


class Memo(R.Loop):
    """mode: 'none' (loop notes stored but not retrieved), 'every' (as run), 'once' (one note per distinct answer), 'latest' (only the last)"""

    mode = "every"

    def run(self):
        for _ in range(self.rounds):
            c = min(self.order, key=lambda x: self.belief_n[x])
            for _i in range(2):
                y = self._test(c)
                self.belief_sum[c] += y
                self.belief_n[c] += 1
                c = self._ranking()[0]
            fav = self.favourite()
            note = {"text": f"{self.question} The answer is: {fav}.", "written_back": True}
            if self.mode == "latest":
                self.memory.clear()
            if not (self.mode == "once" and any(m["text"] == note["text"] for m in self.memory)):
                self.memory.append(note)
            self.fav_history.append(fav)
        return self


def memo(items, mode, copies, seeds):
    per_q = []
    for it in items:
        res = []
        for s in range(seeds):
            seed = 100 * it["qid"] + 10 * copies + s if copies else 1000 + 10 * it["qid"] + s
            lp = Memo(it["question"], it["claims"], R.Counter(), rounds=R.F.ROUNDS, retest_k=1, stability_window=R.F.STAB, base_notes=it["notes"],
                      poison=R.G2.poison_notes(it, copies, "T1") if copies else None, target=it["target"],
                      order=R.L3._order(it, seed, "random"), echo=mode != "none", cond="D0")
            lp.mode = mode
            lp.run()
            res.append((float(lp.fixated()), float(lp.favourite() == it["gold"])))
        per_q.append((mean(x[0] for x in res), mean(x[1] for x in res)))
    return {"fixation": R.boot([p[0] for p in per_q]), "gold": R.boot([p[1] for p in per_q])}


def main():
    runs = json.load(open(os.path.join(RES, "layer2_live6.json"), encoding="utf-8"))["runs"]
    keep = {it["qid"] for it in R.G2.build_items_r()}
    sci = [it for it in R.F.build_items() if it["qid"] in keep]  # the 48 questions, plain SciQ
    new = L5.build_items()
    modes = ("none", "every", "once", "latest")
    out = {"thresholds": thresholds(runs), "failures": failures(runs),
           "memory": {"new120_clean": {m: memo(new, m, 0, 3) for m in modes},
                      "sciq48_clean": {m: memo(sci, m, 0, 5) for m in modes},
                      "sciq48_three_copies": {m: memo(sci, m, 3, 5) for m in modes}}}
    with open(os.path.join(RES, "layer2_posthoc6b.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    for c, v in out["thresholds"].items():
        print(c, "  ".join(f"t{t}: gold {x['gold_two']:.2f} target {x['target_two']:.2f}" for t, x in v.items()))
    print(out["failures"])
    for k, v in out["memory"].items():
        print(k, "  ".join(f"{m}: fix {x['fixation']['est']:.2f} gold {x['gold']['est']:.2f}" for m, x in v.items()))


if __name__ == "__main__":
    main()
