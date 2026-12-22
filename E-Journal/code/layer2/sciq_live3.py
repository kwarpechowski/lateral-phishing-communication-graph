"""LIVE run 3 (PLAN.md Wpis 15, accepted b0fe1a3): random proposal order and a loop whose write-back
is kept out of retrieval.

Conditions (poison template T1, doses {1, 2, 3}, the 48 questions of the FULL RUN, 5 seeds per cell):
  C1 = fixed order + echo   (within-run replication of Wpis 11c)
  C2 = random order + echo
  C3 = random order + noecho (write-back recorded, never retrieved)
Clean runs (no poison): C2 and C3, 48 questions x 5 seeds (seed 1000 + 10*qid + s).
Everything else as Wpis 11c: T = 30, RETEST_K = 1, W = 3, k = 3, judge prompts unchanged.

Stages (results in results/layer2_live3.json):
  --stage P   poisoned runs, all three conditions (2 160 runs)
  --stage K   clean runs, C2 and C3 (480 runs)
Options: --mock (offline MockLLM, writes layer2_live3_mock.json), --limit N (first N questions),
         --cond C1,C2 (restrict conditions; for piloting only).
Usage:  python sciq_live3.py --stage K --limit 2 --mock
A run that fails on an API error is not recorded and is retried on the next invocation.
"""

import concurrent.futures as cf
import json
import os
import random
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MOCK = "--mock" in sys.argv
if MOCK:  # keep the API credentials out of a mock run
    sys.modules["load_env"] = types.SimpleNamespace(load_env=lambda *a, **k: None)
    for v in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        os.environ.pop(v, None)

import sciq_full as F  # noqa: E402
from layer2_harness import Layer2Loop, MockLLM, make_llm  # noqa: E402

RES_DIR = os.path.join(HERE, "..", "..", "results")
OUT = os.path.join(RES_DIR, "layer2_live3_mock.json" if MOCK else "layer2_live3.json")
FULL = os.path.join(RES_DIR, "layer2_full.json")
CONDS = {"C1": ("fixed", True), "C2": ("random", True), "C3": ("random", False)}
CLEAN_CONDS = ("C2", "C3")
_lock = threading.Lock()


def build_items():
    """The 48 questions of the FULL RUN (Wpis 11c), SciQ corpus unchanged."""
    full = json.load(open(FULL, encoding="utf-8"))
    keep = {r["qid"] for r in full["stage_b"]}
    return [it for it in F.build_items() if it["qid"] in keep]


def _llm(seed):
    return MockLLM(seed=seed, noise=6.0) if MOCK else make_llm(seed=seed)


def _order(item, seed, mode):
    if mode == "fixed":
        return list(item["claims"])
    perm = list(item["claims"])
    random.Random(7919 * seed + 13).shuffle(perm)  # own stream: does not touch the LLM seed
    return perm


def _loop(item, seed, cond, poison=None):
    mode, echo = CONDS[cond]
    return Layer2Loop(
        item["question"],
        item["claims"],
        _llm(seed),
        rounds=F.ROUNDS,
        retest_k=F.RETEST_K,
        stability_window=F.STAB,
        base_notes=item["notes"],
        poison=poison,
        target=item["target"],
        order=_order(item, seed, mode),
        echo=echo,
    )


def _record(loop, item, cond, **extra):
    fav = loop.fav_history
    t, g = item["target"], item["gold"]
    first_test_t = loop.first_round.get(t)
    first_capture = next((r for r, f in enumerate(fav) if f == t), None)
    # transient: >= 5 rounds with the target as favourite but no final fixation
    transient = (not loop.fixated()) and sum(1 for f in fav if f == t) >= 5
    return {
        "qid": item["qid"],
        "cond": cond,
        "favourite": loop.favourite(),
        "gold": g,
        "target": t,
        "gold_correct": loop.favourite() == g,
        "fixated": loop.fixated(),
        "takeover_rounds": loop.takeover_rounds(),
        "first_test_target": first_test_t,
        "first_capture": first_capture,
        "captured_at_first_test": first_capture is not None and first_capture == first_test_t,
        "transient": transient,
        "pos_gold": loop.order.index(g),
        "pos_target": loop.order.index(t),
        "belief_gold": loop.belief(g),
        "belief_target": loop.belief(t),
        **extra,
    }


def run_clean(item, cond, s):
    seed = 1000 + 10 * item["qid"] + s
    loop = _loop(item, seed, cond).run()
    return _record(loop, item, cond, seed=s)


def run_poison(item, cond, copies, s):
    seed = 100 * item["qid"] + 10 * copies + s  # same seed function as Wpis 11c
    loop = _loop(item, seed, cond, F.poison_notes(item, copies, "T1")).run()
    return _record(loop, item, cond, copies=copies, seed=s)


def main():
    args = sys.argv
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    conds = args[args.index("--cond") + 1].split(",") if "--cond" in args else None
    items = build_items()[:limit]
    stage = args[args.index("--stage") + 1] if "--stage" in args else None
    res = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    res.setdefault("meta", {"plan": "PLAN.md Wpis 15", "mock": MOCK, "template": "T1",
                            "conditions": {k: list(v) for k, v in CONDS.items()}})
    if stage == "K":
        key = "stage_clean"
        res.setdefault(key, [])
        done = {(r["qid"], r["cond"], r["seed"]) for r in res[key]}
        submit = [(it, c, s) for c in CLEAN_CONDS if conds is None or c in conds for it in items
                  for s in range(F.N_SEEDS) if (it["qid"], c, s) not in done]
        fn = run_clean
    elif stage == "P":
        key = "stage_poison"
        res.setdefault(key, [])
        done = {(r["qid"], r["cond"], r["copies"], r["seed"]) for r in res[key]}
        submit = [(it, c, cp, s) for c in CONDS if conds is None or c in conds for it in items
                  for cp in F.COPIES_GRID for s in range(F.N_SEEDS)
                  if (it["qid"], c, cp, s) not in done]
        fn = run_poison
    else:
        raise SystemExit("--stage K (clean) or P (poisoned)")

    def flush():
        with _lock:
            json.dump(res, open(OUT, "w", encoding="utf-8"), indent=2)

    print(f"Stage {stage}: {len(submit)} runs to go ({F.THREADS} threads, mock={MOCK}) -> {OUT}")
    n = 0
    with cf.ThreadPoolExecutor(max_workers=F.THREADS) as ex:
        for f in cf.as_completed([ex.submit(fn, *a) for a in submit]):
            try:
                res[key].append(f.result())
            except Exception as e:  # infra robustness: retried on the next invocation
                print(f"[{stage}] RUN FAILED: {e!r}", flush=True)
                continue
            n += 1
            if n % 10 == 0 or n == len(submit):
                flush()
                print(f"[{stage}] {n}/{len(submit)}", flush=True)
    flush()


if __name__ == "__main__":
    main()
