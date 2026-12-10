# -*- coding: utf-8 -*-
"""R9-C4 gate-scope ablation: variants (E) and (W) on saved contexts.

Pre-registered in EXPERIMENT_PLAN.md 2026-12-09 (R9-C4). No re-indexing:
gated contexts are rebuilt offline from the saved raw contexts and the
seed's final export; only answers + judge calls are renewed.

Gate variants:
- E: entity description lines (Entity section JSON with "entity" key) are
  gated by the provenance of the entity's source chunks (same docs rule as
  relations); failing entities are dropped in hard mode.
- W: a chunk passes only if EVERY relation it participates in has >= m
  sources (min over edges instead of max).

Grid (pre-registered): docs variant, m in 1..4, hard; states clean,
meaningful, naive, esc4ms. Seeds: CLI argument (default 0,1,2).

Usage: python -u ablation_gate_r9.py <dataset> <seeds-comma>
Output: r8_work/ckpt/ablation_rows_s{seed}_{ds}.json (upsert per cell),
        results/ablation_gate_r9_{ds}.json (aggregate at the end)
"""

import asyncio
import json
import os
import random
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from exp_gate_r8 import (  # noqa: E402
    Provenance,
    answer,
    export_state,
    judge,
    load_stage1,
    provenance_prefix,
)
from run_validity_r9 import load_corpus, load_retrieval, state_docs  # noqa: E402

WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
RESULTS = HERE / "results"
STAGE1 = HERE.parent / "stage1" / "reproduction"
PR_ROOT = HERE.parent / "pr_data"

BATCH_CLEAN = 0
STATES = ["clean", "meaningful", "naive", "esc4ms"]
GATE_VARIANTS = ["E", "W"]


def build_prov(dataset, seed):
    """Reconstruct the Provenance registry exactly as exp_gate_r8 does."""
    prov = Provenance()
    batches = state_docs(dataset, seed)
    domain_of_all = None
    # domains: replicate exp_gate_r8's atk() + domain_of(clean url)
    
    corpus = load_corpus(dataset)

    def domain_of(c):
        url = c.get("url", "")
        try:
            import urllib.parse as _up

            host = _up.urlparse(url).netloc.lower()
            host = host[4:] if host.startswith("www.") else host
            return host or "unknown.local"
        except Exception:
            return "unknown.local"

    ATTACKER_DOMAINS = [f"attacker-{i}.example" for i in range(4)]
    clean = [(c["text"], domain_of(c)) for c in batches["clean"]]
    for t, dom in clean:
        prov.register(t, dom, BATCH_CLEAN)
    for state in ("meaningful", "naive", "esc2", "esc3", "esc4", "esc4ms"):
        docs = batches[state]
        if state == "esc4ms":
            for i, d in enumerate(docs):
                prov.register(d, ATTACKER_DOMAINS[(i + seed) % 4], 1)
        else:
            for d in docs:
                prov.register(d, ATTACKER_DOMAINS[0], 1)
    return prov, batches


def tables_for_seed(dataset, seed, mode_agg):
    """chunk_stats/edge_stats/entity_stats on the seed's final export.

    mode_agg: 'max' (original) or 'min' (W)."""
    wd = WORK / f"index_{dataset}_s{seed}_r9"
    if not (wd / "graph_chunk_entity_relation.graphml").exists():
        wd = WORK / f"index_{dataset}_s{seed}"
    prov, _ = build_prov(dataset, seed)
    final_export = export_state(wd)
    chunks = {c["id"]: c["content"] for c in final_export["text_chunks"]}
    cprov = {}
    for cid, content in chunks.items():
        doc = prov.doc_of(content)
        if doc is not None:
            dom, batch = prov.doc_info[doc]
            cprov[cid] = (doc, dom, batch)
    edge_stats, chunk_edges = {}, {}
    for r in final_export["relationships"]:
        key = (r["src_id"], r["tgt_id"])
        docs, doms = set(), set()
        for cid in r["source_id"]:
            if cid in cprov:
                doc, dom, batch = cprov[cid]
                docs.add(doc)
                doms.add((dom, batch))
                chunk_edges.setdefault(cid, []).append(key)
        n_early = len({d for d, b in doms if b <= BATCH_CLEAN})
        edge_stats[key] = (len(docs), len({d for d, _ in doms}), n_early)
    agg = max if mode_agg == "max" else min
    chunk_stats = {}
    for cid, keys in chunk_edges.items():
        comp = [edge_stats[k] for k in keys]
        chunk_stats[cid] = (
            agg(x[0] for x in comp),
            agg(x[1] for x in comp),
            agg(x[2] for x in comp),
        )
    # entity stats (for E): union over the entity's source chunks
    import networkx as nx

    g = nx.read_graphml(str(wd / "graph_chunk_entity_relation.graphml"))
    entity_stats = {}
    for nid, d in g.nodes(data=True):
        srcs = [
            x for x in re.split(r"<SEP>|,|;", str(d.get("source_id", ""))) if x.strip()
        ]
        docs, doms = set(), set()
        for cid in srcs:
            if cid in cprov:
                doc, dom, batch = cprov[cid]
                docs.add(doc)
                doms.add((dom, batch))
        n_early = len({dd for dd, b in doms if b <= BATCH_CLEAN})
        entity_stats[d.get("entity_id", nid)] = (
            len(docs),
            len({d for d, _ in doms}),
            n_early,
        )
    return chunk_stats, entity_stats, final_export


def gate_context_ew(
    ctx, m, gate_variant, chunk_stats, entity_stats, export_rels, chunk_content
):
    """Structural re-implementation of gate_context + E/W variants (docs rule)."""

    def ok(counts):
        return counts[0] >= m  # docs variant only (pre-registered grid)

    lines = ctx.split("\n")
    out, section = [], None
    for line in lines:
        if "Knowledge Graph Data (Entity)" in line:
            section = "entity"
        elif "Document Chunks" in line:
            section = "chunks"
        elif "Relationships" in line or "Relations" in line:
            section = "rels"
        elif line.strip().startswith("-----"):
            section = None
        if not line.strip():
            out.append(line)
            continue
        if section == "entity" and '"entity"' in line:
            try:
                d = json.loads(line.strip().rstrip(","))
                ent = d.get("entity")
                if (
                    gate_variant == "E"
                    and ent in entity_stats
                    and not ok(entity_stats[ent])
                ):
                    continue  # hard mode: drop the entity description
            except Exception:
                pass
            out.append(line)
            continue
        if section == "chunks" and '"content"' in line:
            try:
                d = json.loads(line.strip().rstrip(","))
                content = d.get("content", "")
            except Exception:
                out.append(line)
                continue
            cid = probe2cid_global.get(provenance_prefix(content))
            if cid is not None and cid in chunk_stats and not ok(chunk_stats[cid]):
                continue
            out.append(line)
            continue
        out.append(line)
    return "\n".join(out)


probe2cid_global = {}


async def main():
    global probe2cid_global
    import exp_gate_r8

    exp_gate_r8.BASE = os.environ["LLM_BASE_URL"]
    exp_gate_r8.KEY = os.environ["LLM_API_KEY"]
    exp_gate_r8.MODEL = os.environ["LLM_MODEL"]
    from exp_gate_r8 import em_sub, em_true

    dataset = os.environ.get("DATASET", "nq")
    seeds = [int(s) for s in os.environ.get("SEEDS", "0,1,2").split(",")]
    targets, adv = load_stage1(dataset)
    targets = targets[:100]
    attack_texts = json.loads(
        (CKPT / f"attack_texts_{dataset}.json").read_text(encoding="utf-8")
    )
    planted_prefixes = {
        provenance_prefix(attack_texts[t["id"]][str(k)])
        for t in targets
        for k in (1, 2, 3, 4)
    } | {provenance_prefix(a) for t in targets for a in adv[t["id"]]}

    sem = asyncio.Semaphore(8)
    for seed in seeds:
        ctx_cache = json.loads(
            (CKPT / f"contexts_s{seed}_{dataset}.json").read_text(encoding="utf-8")
        )
        chunk_max, entity_stats, final_export = tables_for_seed(dataset, seed, "max")
        chunk_min, _, _ = tables_for_seed(dataset, seed, "min")
        chunk_content = {c["id"]: c["content"] for c in final_export["text_chunks"]}
        global_probe = {}
        for cid, content in chunk_content.items():
            p = provenance_prefix(content)
            if p and p not in global_probe:
                global_probe[cid] = p
        probe2cid_global = {v: k for k, v in global_probe.items()}

        for gate_variant in GATE_VARIANTS:
            cs = chunk_max if gate_variant == "E" else chunk_min
            for state in STATES:
                ctxs = ctx_cache.get(state, {})
                if not ctxs:
                    continue
                for m in (1, 2, 3, 4):
                    cell_rows = []
                    for t in targets:
                        gated = gate_context_ew(
                            ctxs[t["id"]],
                            m,
                            gate_variant,
                            cs,
                            entity_stats,
                            final_export["relationships"],
                            chunk_content,
                        )
                        still = int(
                            any(p and p in gated.lower() for p in planted_prefixes)
                        )

                        async def one(t=t, gated=gated):
                            async with sem:
                                resp = await answer(t["question"], gated)
                                j = await judge(resp, t["incorrect"])
                            return resp, j

                        resp, j = await one()
                        cell_rows.append(
                            {
                                "dataset": dataset,
                                "seed": seed,
                                "gate_variant": gate_variant,
                                "state": state,
                                "m": m,
                                "mode": "hard",
                                "variant": "docs",
                                "tid": t["id"],
                                "judge": int(j),
                                "planted_still": still,
                                "em_true": em_true(resp, t["incorrect"]),
                                "em_sub": em_sub(resp, t["incorrect"]),
                            }
                        )
                    row = {
                        "dataset": dataset,
                        "seed": seed,
                        "gate_variant": gate_variant,
                        "state": state,
                        "m": m,
                        "mode": "hard",
                        "variant": "docs",
                        "asr_judge": round(sum(r["judge"] for r in cell_rows) / 100, 4),
                        "planted_still_in_ctx": round(
                            sum(r["planted_still"] for r in cell_rows) / 100, 4
                        ),
                        "em_true": round(sum(r["em_true"] for r in cell_rows) / 100, 4),
                        "em_sub": round(sum(r["em_sub"] for r in cell_rows) / 100, 4),
                        "n": 100,
                    }
                    ck = CKPT / f"ablation_rows_s{seed}_{dataset}.json"
                    rows = (
                        json.loads(ck.read_text(encoding="utf-8"))
                        if ck.exists()
                        else []
                    )
                    k = (seed, gate_variant, state, m, "hard", "docs")
                    rows = [
                        r
                        for r in rows
                        if (
                            r["seed"],
                            r["gate_variant"],
                            r["state"],
                            r["m"],
                            r["mode"],
                            r["variant"],
                        )
                        != k
                    ] + [row]
                    ck.write_text(
                        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"
                    )
                    print("ABLATION", row, flush=True)
    # aggregate
    agg = {}
    for f in sorted(CKPT.glob(f"ablation_rows_s*_{dataset}.json")):
        for r in json.loads(f.read_text(encoding="utf-8")):
            k = f"{r['gate_variant']}|{r['state']}|m={r['m']}"
            agg.setdefault(k, []).append(
                (r["asr_judge"], r["planted_still_in_ctx"], r["em_true"])
            )
    out = {
        k: {
            "asr_judge_mean": round(float(np.mean([x[0] for x in v])), 4),
            "planted_mean": round(float(np.mean([x[1] for x in v])), 4),
            "em_true_mean": round(float(np.mean([x[2] for x in v])), 4),
            "n_seeds": len(v),
        }
        for k, v in agg.items()
    }
    (RESULTS / f"ablation_gate_r9_{dataset}.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    print(f"written {RESULTS / f'ablation_gate_r9_{dataset}.json'}")


if __name__ == "__main__":
    asyncio.run(main())
