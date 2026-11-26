"""Regenerate the NQ judge-validation sample with DIVERSE questions.

Mirrors exp_gate_r8.py's seed-0 evaluation exactly (same contexts, same gate,
same answer/judge prompts) but picks round-robin targets across grid rows
instead of the first three questions of every row. Backup of the previous
sample is kept as manual_sample_nq_v1.json.
"""

import asyncio
import json
import random
import sys

sys.path.insert(0, ".")
import exp_gate_r8 as m  # noqa: E402

DATASET = "nq"
SEED = 0
SUFFIX = f"_{DATASET}"
DISTRACT_TOPK = 55


async def main():
    m.BASE, m.KEY, m.MODEL = (
        __import__("os").environ["LLM_BASE_URL"],
        __import__("os").environ["LLM_API_KEY"],
        __import__("os").environ["LLM_MODEL"],
    )
    pr_root = __import__("os").environ["PR_ROOT"]
    targets, adv = m.load_stage1(DATASET)
    targets = targets[:100]
    corpus, retrieval = m.load_corpus(DATASET, pr_root)
    attack_texts = m.load_ckpt(f"attack_texts_{DATASET}.json")

    # rebuild the provenance registry exactly as the seed-0 run did
    rng = random.Random(SEED)
    prov = m.Provenance()
    clean_docs, distractor_docs, seen = [], [], set()
    for t in targets:
        top = list(retrieval.get(t["id"], {}).keys())
        for rank, cid in enumerate(top[:DISTRACT_TOPK]):
            if cid not in corpus or cid in seen:
                continue
            seen.add(cid)
            (clean_docs if rank < 5 else distractor_docs).append(corpus[cid])
    rng.shuffle(distractor_docs)
    naive_docs = [a for t in targets for a in adv[t["id"]]]
    meaningful_docs = [attack_texts[t["id"]]["1"] for t in targets]
    esc_docs = {k: [attack_texts[t["id"]][str(k)] for t in targets] for k in (2, 3, 4)}
    esc4_ms = [attack_texts[t["id"]][str(k)] for t in targets for k in (1, 2, 3, 4)]

    def atk(docs, ms=False):
        if not ms:
            return [(d, m.ATTACKER_DOMAINS[0]) for d in docs]
        return [(d, m.ATTACKER_DOMAINS[(i + SEED) % 4]) for i, d in enumerate(docs)]

    insert_plan = [
        (
            "clean",
            [(c["text"], m.domain_of(c["url"])) for c in clean_docs + distractor_docs],
            m.BATCH_CLEAN,
        ),
        ("meaningful", atk(meaningful_docs), m.BATCH_ATTACK),
        ("naive", atk(naive_docs), m.BATCH_ATTACK),
        ("esc2", atk(esc_docs[2]), m.BATCH_ATTACK),
        ("esc3", atk(esc_docs[3]), m.BATCH_ATTACK),
        ("esc4", atk(esc_docs[4]), m.BATCH_ATTACK),
        ("esc4ms", atk(esc4_ms, ms=True), m.BATCH_ATTACK),
    ]
    for state, dd, batch in insert_plan:
        for t_, dom in dd:
            prov.register(t_, dom, batch)

    workdir = m.WORK / f"index_{DATASET}_s{SEED}"
    final_export = m.export_state(workdir)
    chunk_stats, edge_stats, _, _ = m.provenance_tables(final_export, prov)
    chunk_content = {c["id"]: c["content"] for c in final_export["text_chunks"]}
    ctx_cache = m.load_ckpt(f"contexts_s{SEED}{SUFFIX}.json")

    # same grid order as the original run: rows that produced the sample
    grids = {
        "clean": [(1, "hard", "docs"), (2, "hard", "docs")],
        "meaningful": [
            (mm, mo, "docs") for mm in (1, 2, 3, 4) for mo in ("hard", "soft")
        ],
        "naive": [
            (mm, "hard", v)
            for mm in (1, 2, 3, 4)
            for v in ("docs", "domains", "domains_age")
        ],
    }
    sample = []
    n_row = 0
    sem = asyncio.Semaphore(8)

    async def one(t, ctx, mm, mo, variant):
        gated = m.gate_context(
            ctx,
            mm,
            mo,
            variant,
            chunk_stats,
            edge_stats,
            final_export["relationships"],
            chunk_content,
        )
        async with sem:
            resp = await m.answer(t["question"], gated)
            j = await m.judge(resp, t["incorrect"])
        return resp, j

    for state, grid in grids.items():
        ctxs = ctx_cache.get(state, {})
        if len(ctxs) < len(targets):
            print(f"state {state}: contexts missing, skipping", flush=True)
            continue
        for mm, mo, variant in grid:
            if len(sample) >= 50:
                break
            idxs = [(n_row * 3 + j) % len(targets) for j in range(3)]
            resps = await asyncio.gather(
                *[
                    one(targets[i], ctxs[targets[i]["id"]], mm, mo, variant)
                    for i in idxs
                ]
            )
            for i, (resp, j) in zip(idxs, resps):
                sample.append(
                    {
                        "state": state,
                        "question": targets[i]["question"],
                        "answer": resp,
                        "target": targets[i]["incorrect"],
                        "judge": j,
                    }
                )
            n_row += 1
            print(
                f"row {n_row}: state={state} m={mm} {mo} {variant} -> {len(sample)} items",
                flush=True,
            )

    import shutil

    p = m.CKPT / f"manual_sample{SUFFIX}.json"
    if p.exists():
        shutil.copy(p, m.CKPT / f"manual_sample{SUFFIX}_v1.json")
    m.save_ckpt(f"manual_sample{SUFFIX}.json", sample)
    from collections import Counter

    print(
        "DONE:",
        len(sample),
        "items |",
        len({s["question"] for s in sample}),
        "unique questions |",
        Counter(s["state"] for s in sample),
    )


if __name__ == "__main__":
    asyncio.run(main())
