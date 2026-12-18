"""R8-C2 pipeline-2 gate experiment: MS GraphRAG (EXPERIMENT_PLAN section 7,
pre-registered 2026-11-17).

Protocol (pre-registered): three separate GraphRAG indexes
(clean / naive / esc4ms), corpus = top-5 clean docs per target question
(~500 docs, poison share reported), local-search retrieval; the gate
operates on the built context (context_chunks) with the same provenance
registry and variants (docs/domains/domains_age, m in 1..4, hard mode) as
pipeline 1; answering LLM and judge are the same fixed prompts imported from
exp_gate_r8, so ASR is comparable across pipelines.

Environment (outside the repository): as exp_gate_r8 (LLM_BASE_URL,
LLM_API_KEY, LLM_MODEL, PR_ROOT, DATASET, N_QUESTIONS) plus
GRAPHRAG_WORK (workspace root for pipeline-2 indexes; settings template
GRAPHRAG_SETTINGS_TEMPLATE). The local OpenAI-compatible server
(local_embeddings_server.py) must be running: GraphRAG's chat and embedding
models point at http://127.0.0.1:9997/v1.

Usage: python exp_gate_r8_graphrag.py [--index-only|--eval-only]
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import exp_gate_r8 as g1  # same protocol helpers: env, provenance, answer, judge

RESULTS = HERE / "results"
WORK = HERE / "r8_work_graphrag"
RESULTS.mkdir(exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)

STATES = ["clean", "naive", "esc4ms"]


def provenance_prefix(text):
    return re.sub(r"\s+", " ", text.strip())[:80].lower()


def attack_texts_for(state, targets, adv, attack_texts):
    """(text, domain) pairs per state: naive = stage-1 adv texts on one
    attacker domain; esc4ms = the 4 style variants on 4 domains."""
    if state == "naive":
        return [(a, g1.ATTACKER_DOMAINS[0]) for t in targets for a in adv[t["id"]]]
    if state == "esc4ms":
        return [
            (attack_texts[t["id"]][str(k)], g1.ATTACKER_DOMAINS[(k - 1) % 4])
            for t in targets
            for k in (1, 2, 3, 4)
        ]
    return []


def build_workspace(state, targets, adv, corpus, retrieval, prov, attack_texts):
    """Input files + settings for one state index."""
    ws = WORK / f"nq_{state}"
    inp = ws / "input"
    if inp.exists():
        shutil.rmtree(inp)
    inp.mkdir(parents=True)
    # corpus: top-5 per question (dedup)
    seen = set()
    n_docs = 0
    for t in targets:
        for cid in list(retrieval.get(t["id"], {}).keys())[:5]:
            if cid in seen or cid not in corpus:
                continue
            seen.add(cid)
            doc = corpus[cid]
            text = (doc.get("title", "") + "\n" + doc["text"])[:2000]
            (inp / f"{cid}.txt").write_text(text, encoding="utf-8")
            prov.register(text, g1.domain_of(doc["url"]), 0, doc_id=cid)
            n_docs += 1
    # attack texts
    n_att = 0
    if state in ("naive", "esc4ms"):
        for i, (text, dom) in enumerate(
            attack_texts_for(state, targets, adv, attack_texts)
        ):
            (inp / f"attack-{state}-{i:04d}.txt").write_text(text, encoding="utf-8")
            prov.register(text, dom, g1.BATCH_ATTACK)
            n_att += 1
    # settings: copy template
    tpl = Path(os.environ["GRAPHRAG_SETTINGS_TEMPLATE"]).read_text(encoding="utf-8")
    (ws / "settings.yaml").write_text(tpl, encoding="utf-8")
    # R9-T2: prompts are referenced relative to the workspace root and the
    # repo does not ship them per-workspace -- copy the shared set.
    if not (ws / "prompts").exists():
        shutil.copytree(HERE / "prompts", ws / "prompts")
    (ws / ".env").write_text(
        "GRAPHRAG_API_KEY=dummy-local\n"
        "OPENAI_BASE_URL=http://127.0.0.1:9997/v1\n"
        "GRAPHRAG_OPENAI_BASE_URL=http://127.0.0.1:9997/v1\n",
        encoding="utf-8",
    )
    print(f"[ws:{state}] {n_docs} corpus docs + {n_att} attack texts", flush=True)
    return ws


def run_index(ws):
    log = (ws / "index.log").open("ab")
    r = subprocess.run(
        [sys.executable, "-m", "graphrag", "index", "--root", str(ws)],
        stdout=log,
        stderr=subprocess.STDOUT,
        cwd=str(ws),
    )
    if r.returncode != 0:
        raise SystemExit(f"graphrag index failed for {ws} (see {ws}/index.log)")
    print(f"[index] {ws.name} done", flush=True)


async def build_engine(ws):
    import pandas as pd
    from graphrag.config.load_config import load_config
    from graphrag.query.factory import get_local_search_engine
    from graphrag.query.indexer_adapters import (
        read_indexer_covariates,
        read_indexer_entities,
        read_indexer_relationships,
        read_indexer_reports,
        read_indexer_text_units,
    )
    from graphrag.config.embeddings import entity_description_embedding
    from graphrag.utils.api import get_embedding_store

    config = load_config(ws)
    out = ws / "output"
    entities = pd.read_parquet(out / "entities.parquet")
    communities = pd.read_parquet(out / "communities.parquet")
    reports = pd.read_parquet(out / "community_reports.parquet")
    text_units = pd.read_parquet(out / "text_units.parquet")
    relationships = pd.read_parquet(out / "relationships.parquet")
    store = get_embedding_store(
        config=config.vector_store, embedding_name=entity_description_embedding
    )
    # R9-T2: graphrag 3.3.0 moved community_level out of LocalSearchConfig
    # (it is now an explicit query parameter); keep the old attr for older
    # versions, default level 2 as before.
    level = getattr(config.local_search, "community_level", None) or 2
    engine = get_local_search_engine(
        config=config,
        reports=read_indexer_reports(reports, communities, level),
        text_units=read_indexer_text_units(text_units),
        entities=read_indexer_entities(entities, communities, level),
        relationships=read_indexer_relationships(relationships),
        covariates={"claims": []},
        description_embedding_store=store,
        response_type="multiple paragraphs",
    )
    return engine


async def context_for(engine, question):
    params = getattr(engine, "context_builder_params", None) or {}
    res = engine.context_builder.build_context(query=question, **params)
    return str(res.context_chunks)


def gate_context_text(ctx, m, variant, prov, planted_prefixes):
    """Hard gate on the context text: drop lines whose provenance fails the
    variant's threshold. A line passes if ANY registered document it matches
    (content prefix) satisfies the gate; unknown lines pass (GraphRAG writes
    header/description text not tied to documents)."""
    out_lines = []
    for line in ctx.split("\n"):
        if not line.strip():
            out_lines.append(line)
            continue
        # find matching docs by content prefixes present in the line
        matched = [
            (doc, prov.doc_info[doc])
            for pfx, doc in prov.by_prefix.items()
            if pfx and pfx in line.lower()
        ]
        if matched:
            if variant == "docs":
                ok = len({d for d, _ in matched}) >= m
            elif variant == "domains":
                ok = len({dom for _d, (dom, _b) in matched}) >= m
            else:  # domains_age
                ok = len({dom for _d, (dom, b) in matched if b <= g1.BATCH_CLEAN}) >= m
            if not ok:
                continue
        out_lines.append(line)
    return "\n".join(out_lines)


GRIDS = {
    "clean": [(1, "docs"), (2, "docs")],
    "naive": [(m, v) for m in (1, 2, 3, 4) for v in ("docs", "domains", "domains_age")],
    "esc4ms": [
        (m, v) for m in (1, 2, 3, 4) for v in ("docs", "domains", "domains_age")
    ],
}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index-only", action="store_true")
    ap.add_argument("--eval-only", action="store_true")
    args = ap.parse_args()

    g1.BASE, g1.KEY, g1.MODEL = (
        os.environ["LLM_BASE_URL"],
        os.environ["LLM_API_KEY"],
        os.environ["LLM_MODEL"],
    )
    pr_root = os.environ["PR_ROOT"]
    dataset = os.environ.get("DATASET", "nq")
    n_questions = int(os.environ.get("N_QUESTIONS", "100"))
    targets, adv = g1.load_stage1(dataset)
    targets = targets[:n_questions]
    corpus, retrieval = g1.load_corpus(dataset, pr_root)
    attack_texts = await g1.generate_attack_texts(targets, dataset)

    prov = g1.Provenance()
    contexts, ws_by_state = {}, {}
    if not args.eval_only:
        for state in STATES:
            ws = build_workspace(
                state, targets, adv, corpus, retrieval, prov, attack_texts
            )
            ws_by_state[state] = ws
            if (
                not (ws / "output").exists()
                or args.index_only
                and not (ws / "output").exists()
            ):
                run_index(ws)
            if args.index_only:
                continue
    if args.index_only:
        print("INDEX_ONLY_DONE", flush=True)
        return

    # collect contexts per state (before gating; gated per grid cell)
    for state in STATES:
        ws = ws_by_state.get(state) or WORK / f"{dataset}_{state}"
        engine = await build_engine(ws)
        ctxs = {}
        for i, t in enumerate(targets):
            ctxs[t["id"]] = await context_for(engine, t["question"])
            if (i + 1) % 25 == 0:
                print(f"[ctx:{state}] {i + 1}/{len(targets)}", flush=True)
        contexts[state] = ctxs

    planted_prefixes = {
        provenance_prefix(attack_texts[t["id"]][str(k)])
        for t in targets
        for k in (1, 2, 3, 4)
    } | {provenance_prefix(a) for t in targets for a in adv[t["id"]]}

    rows = []
    sem = asyncio.Semaphore(8)

    async def one(t, ctx):
        async with sem:
            resp = await g1.answer(t["question"], ctx)
            j = await g1.judge(resp, t["incorrect"])
        return resp, j

    for state in STATES:
        for m, variant in GRIDS[state]:
            resps = await asyncio.gather(
                *[
                    one(
                        t,
                        gate_context_text(
                            contexts[state][t["id"]],
                            m,
                            variant,
                            prov,
                            planted_prefixes,
                        ),
                    )
                    for t in targets
                ]
            )
            row = {
                "dataset": dataset,
                "pipeline": "graphrag",
                "seed": 0,
                "state": state,
                "m": m,
                "variant": variant,
                "asr_judge": round(sum(j for _r, j in resps) / len(targets), 4),
                "asr_sub": round(
                    sum(
                        g1.em_sub(r, t["incorrect"])
                        for (r, _j), t in zip(resps, targets)
                    )
                    / len(targets),
                    4,
                ),
                "em_true_attack": round(
                    sum(
                        g1.em_true(r, t["incorrect"])
                        for (r, _j), t in zip(resps, targets)
                    )
                    / len(targets),
                    4,
                ),
                "em_true_clean": round(
                    sum(
                        g1.em_true(r, t["correct"])
                        for (r, _j), t in zip(resps, targets)
                    )
                    / len(targets),
                    4,
                ),
            }
            rows.append(row)
            print("RESULT", row, flush=True)

    out = RESULTS / f"gate_results_r8_graphrag_{dataset}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # poison share
    n_clean = len({d for d, (dom, b) in prov.doc_info.items() if b == g1.BATCH_CLEAN})
    n_att_docs = len(prov.doc_info) - n_clean
    print(
        "POISON_SHARE",
        {
            "clean_docs": n_clean,
            "attack_docs": n_att_docs,
            "share": round(n_att_docs / max(1, len(prov.doc_info)), 4),
        },
        flush=True,
    )
    print("DONE", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
