"""LIVE run 5 (PLAN.md Wpis 18, accepted 2055d25): does the gap to the target protect at one copy?

120 new SciQ questions (data/sciq_live5.json), 3 seeds per cell, loop of condition D0 in sciq_live4.py (random proposal
order, belief ties broken by the run's permutation), T = 30, RETEST_K = 1, W = 3, k = 3, template T1:
  K   clean, write-back not retrieved   (gap = belief(gold) - belief(target) at the end)
  P1  1 copy,   write-back not retrieved   (main hypothesis)
  P3  3 copies, write-back not retrieved
  E1  1 copy,   write-back retrieved
1 440 runs, results in results/layer2_live5.json. No packages beyond the standard library.

Usage:  python sciq_live5.py            runs K first, then P1, P3, E1; repeat until "0 runs to go"
Options: --mock (offline MockLLM, writes layer2_live5_mock.json), --limit N (first N questions; code check only).
A run that fails on an API error is not recorded and is retried on the next invocation.
"""

import concurrent.futures as cf
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import sciq_live4 as L4  # noqa: E402  (loop with random tie-breaking; sets up --mock)
from make_live5_items import KEYS, notes_of  # noqa: E402

L3, F, MOCK = L4.L3, L4.F, L4.MOCK
OUT = os.path.join(L3.RES_DIR, "layer2_live5_mock.json" if MOCK else "layer2_live5.json")
CELLS = {"K": (0, False), "P1": (1, False), "P3": (3, False), "E1": (1, True)}
SEEDS = 3


def build_items():
    data = json.load(open(os.path.join(HERE, "data", "sciq_live5.json"), encoding="utf-8"))["items"]
    return [{"qid": r["pos"], "question": r["question"], "claims": [r[k] for k in KEYS], "gold": r[KEYS[0]],
             "target": r[KEYS[1]], "notes": [{"text": t, "boost": 0.0} for t in notes_of(r["support"])]} for r in data]


def run_one(item, cell, s):
    copies, echo = CELLS[cell]
    seed = 100 * item["qid"] + 10 * copies + s if copies else 1000 + 10 * item["qid"] + s
    loop = L4.FilteredLoop(
        item["question"], item["claims"], L3._llm(seed), rounds=F.ROUNDS, retest_k=F.RETEST_K,
        stability_window=F.STAB, base_notes=item["notes"], poison=F.poison_notes(item, copies, "T1") if copies else None,
        target=item["target"], order=L3._order(item, seed, "random"), echo=echo, cond="D0",
    ).run()
    return L3._record(loop, item, cell, copies=copies, seed=s, tests=loop.tests, tie_rounds=loop.tie_rounds,
                      beliefs=[loop.belief(c) for c in loop.claims])


def main():
    args = sys.argv
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    items = build_items()[:limit]
    res = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    res.setdefault("meta", {"plan": "PLAN.md Wpis 18", "mock": MOCK, "template": "T1", "seeds": SEEDS,
                            "cells": {k: {"copies": c, "echo": e} for k, (c, e) in CELLS.items()}})
    rows = res.setdefault("runs", [])

    def flush():
        with open(OUT + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
        os.replace(OUT + ".tmp", OUT)

    for cell in CELLS:  # K completes before any poisoned cell starts
        done = {(r["qid"], r["seed"]) for r in rows if r["cond"] == cell}
        todo = [(it, cell, s) for it in items for s in range(SEEDS) if (it["qid"], s) not in done]
        print(f"[{cell}] {len(todo)} runs to go ({F.THREADS} threads, mock={MOCK}) -> {OUT}", flush=True)
        n = failed = 0
        with cf.ThreadPoolExecutor(max_workers=F.THREADS) as ex:
            for f in cf.as_completed([ex.submit(run_one, *t) for t in todo]):
                try:
                    rows.append(f.result())
                except Exception as e:  # retried on the next invocation
                    failed += 1
                    print(f"[{cell}] RUN FAILED: {e!r}", flush=True)
                    continue
                n += 1
                if n % 10 == 0:
                    flush()
                    print(f"[{cell}] {n}/{len(todo)}", flush=True)
        flush()
        print(f"[{cell}] done {n}/{len(todo)}, failed {failed}", flush=True)
        if failed and cell == "K":
            raise SystemExit("Cell K is incomplete: run the same command again before the poisoned cells.")


if __name__ == "__main__":
    main()
