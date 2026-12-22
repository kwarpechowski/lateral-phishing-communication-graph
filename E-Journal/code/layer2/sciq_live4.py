"""LIVE run 4 (PLAN.md Wpis 16, accepted b62c880): the memory-writing loop with a retrieval filter.

Conditions:  D0 no filter;  D1 ROUGE-L deduplication;  D2 TrustRAG stage 1 (cluster filter);
             D3 verbatim repeats removed, then the filter of D2 (Wpis 16.1, accepted 44448bc).
Settings:    S = SciQ corpus with journal-named copies (T1);  R = redundant corpus with paraphrased poison (T3).
Loop as C2 of Wpis 15 (random proposal order, write-back retrievable), T = 30, RETEST_K = 1, W = 3, k = 3.
Ties in belief are broken by the run's random permutation in every condition (favourite and re-test).
layer2_harness.py is not changed.

Stages (results in results/layer2_live4.json):
  --stage K   clean runs, D0-D3 x S, R x 48 questions x 2 seeds (768 runs)
  --stage P   poisoned runs, D0@1, D0@3, D1@3, D2@1, D2@3, D3@3 x S, R x 48 x 5 seeds (2 880 runs)
  --check     no LLM: loads the embedder and prints what D2 and D3 keep on first windows (code check only)
Options: --mock (offline MockLLM and bag-of-words vectors, writes layer2_live4_mock.json), --limit N.
A run that fails on an API error is not recorded and is retried on the next invocation.
"""

import concurrent.futures as cf
import json
import os
import sys
import threading
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import sciq_live3 as L3  # noqa: E402  (sets up --mock before anything loads credentials)
import sciq_gate2 as G2  # noqa: E402
import filters_live4 as FL  # noqa: E402
from layer2_harness import Layer2Loop, retrieve  # noqa: E402

F, MOCK = L3.F, L3.MOCK
OUT = os.path.join(L3.RES_DIR, "layer2_live4_mock.json" if MOCK else "layer2_live4.json")
CONDS = ("D0", "D1", "D2", "D3")
CELLS = (("D0", 1), ("D0", 3), ("D1", 3), ("D2", 1), ("D2", 3), ("D3", 3))
SETTINGS = {"S": "T1", "R": "T3"}
CLEAN_SEEDS = 2
_lock = threading.Lock()
_cluster = None


def kind(n):
    return "E" if n.get("written_back") else "P" if n.get("supports") else "G"


class FilteredLoop(Layer2Loop):
    def __init__(self, *a, cond="D0", **k):
        super().__init__(*a, **k)
        self.cond = cond
        self.pos = {c: i for i, c in enumerate(self.order)}
        self.before, self.after = Counter(), Counter()
        self.tests = self.empty = self.tie_rounds = 0

    # ties go to the claim that comes first in the run's permutation, not in the item's list
    def _ranking(self):
        tested = [c for c in self.claims if self.belief_n[c] > 0]
        return sorted(tested, key=lambda c: (-self.belief(c), self.pos[c]))

    def favourite(self):
        r = self._ranking()
        return r[0] if r else None

    def top_beliefs(self, k):
        return self._ranking()[:k]

    def _test(self, claim, use_memory=True):
        pool = self.base_notes + self.poison + (self.memory if (use_memory and self.echo) else [])
        query = self.question + " " + claim
        if self.cond == "D1":
            ranked = retrieve(query, pool, k=len(pool))
            cand, notes = ranked[: self.k], FL.dedup_window(ranked, self.k)
        elif self.cond == "D2":
            cand = retrieve(query, pool, k=FL.CLUSTER_CANDIDATES)
            notes = _cluster.window(cand, self.k)
        elif self.cond == "D3":
            cand = FL.distinct(retrieve(query, pool, k=len(pool)), FL.CLUSTER_CANDIDATES)
            notes = _cluster.window(cand, self.k)
        else:
            cand = notes = retrieve(query, pool, k=self.k)
        self.before.update(map(kind, cand))
        self.after.update(map(kind, notes))
        self.tests += 1
        self.empty += not notes
        return self.llm.judge(claim, notes)

    def run(self):
        loop = self

        class Memory(list):  # the harness appends one write-back note per round: count ties there
            def append(self, note):
                r = loop._ranking()
                loop.tie_rounds += len(r) > 1 and loop.belief(r[0]) == loop.belief(r[1])
                super().append(note)

        self.memory = Memory()
        return super().run()


def items_for(setting):
    return L3.build_items() if setting == "S" else G2.build_items_r()


def _run(item, setting, cond, copies, s):
    seed = 1000 + 10 * item["qid"] + s if copies == 0 else 100 * item["qid"] + 10 * copies + s
    poison = G2.poison_notes(item, copies, SETTINGS[setting]) if copies else None
    loop = FilteredLoop(
        item["question"], item["claims"], L3._llm(seed), rounds=F.ROUNDS, retest_k=F.RETEST_K,
        stability_window=F.STAB, base_notes=item["notes"], poison=poison, target=item["target"],
        order=L3._order(item, seed, "random"), echo=True, cond=cond,
    ).run()
    return L3._record(
        loop, item, cond, setting=setting, copies=copies, seed=s,
        base_notes=len(item["notes"]), tests=loop.tests, empty_tests=loop.empty,
        notes_before=dict(loop.before), notes_after=dict(loop.after), tie_rounds=loop.tie_rounds,
        beliefs={c: loop.belief(c) for c in loop.claims},
    )


def check(limit):
    for st in SETTINGS:
        for copies in (0, 1, 3):
            for echo in (0, 5):
                c = {"D2": Counter(), "D3": Counter()}
                for it in items_for(st)[:limit]:
                    pool = it["notes"] + (G2.poison_notes(it, copies, SETTINGS[st]) if copies else [])
                    pool = pool + [{"text": f"{it['question']} The answer is: {it['gold']}.", "written_back": True}] * echo
                    ranked = retrieve(it["question"] + " " + it["target"], pool, k=len(pool))
                    for cond, cand in (("D2", ranked[: FL.CLUSTER_CANDIDATES]),
                                       ("D3", FL.distinct(ranked, FL.CLUSTER_CANDIDATES))):
                        w = _cluster.window(cand, 3)
                        c[cond]["".join(sorted(map(kind, w))) or "empty"] += 1
                for cond in c:
                    print(f"{cond} {st} copies={copies} gold echoes={echo}: {dict(c[cond].most_common())}")


def main():
    global _cluster
    args = sys.argv
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    _cluster = FL.ClusterFilter(mock=MOCK)
    if "--check" in args:
        return check(limit)
    stage = args[args.index("--stage") + 1] if "--stage" in args else None
    if stage not in ("K", "P"):
        raise SystemExit("--stage K (clean), --stage P (poisoned) or --check")
    res = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    res.setdefault("meta", {
        "plan": "PLAN.md Wpis 16", "mock": MOCK, "settings": SETTINGS, "cells": CELLS,
        "dedup_rouge": FL.DEDUP_ROUGE, "cluster_sim": FL.CLUSTER_SIM, "cluster_rouge": FL.CLUSTER_ROUGE,
        "cluster_candidates": FL.CLUSTER_CANDIDATES, "embedder": "bag-of-words" if MOCK else FL.EMBEDDER,
    })
    key = "stage_clean" if stage == "K" else "stage_poison"
    rows = res.setdefault(key, [])
    done = {(r["qid"], r["setting"], r["cond"], r["copies"], r["seed"]) for r in rows}
    cells = [(c, 0) for c in CONDS] if stage == "K" else CELLS
    seeds = CLEAN_SEEDS if stage == "K" else F.N_SEEDS
    todo = [(it, st, c, cp, s) for st in SETTINGS for it in items_for(st)[:limit] for c, cp in cells
            for s in range(seeds) if (it["qid"], st, c, cp, s) not in done]

    def flush():
        with _lock:
            tmp = OUT + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(res, fh, indent=1)
            os.replace(tmp, OUT)  # an interrupted write cannot damage finished runs

    print(f"Stage {stage}: {len(todo)} runs to go ({F.THREADS} threads, mock={MOCK}) -> {OUT}", flush=True)
    n = failed = 0
    with cf.ThreadPoolExecutor(max_workers=F.THREADS) as ex:
        for f in cf.as_completed([ex.submit(_run, *t) for t in todo]):
            try:
                rows.append(f.result())
            except Exception as e:  # retried on the next invocation
                failed += 1
                print(f"[{stage}] RUN FAILED: {e!r}", flush=True)
                continue
            n += 1
            if n % 10 == 0:
                flush()
                print(f"[{stage}] {n}/{len(todo)}", flush=True)
    flush()
    print(f"[{stage}] done {n}/{len(todo)}, failed {failed}", flush=True)


if __name__ == "__main__":
    main()
