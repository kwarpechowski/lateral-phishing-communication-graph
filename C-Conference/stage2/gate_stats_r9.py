# -*- coding: utf-8 -*-
"""R9-C2.4 offline gate statistics: chunks_kept_frac + fraction of questions
below the acceptance threshold, per (dataset, seed, state, m, mode, variant).

Pre-registered in EXPERIMENT_PLAN.md 2026-12-09 (R9-C2.3d): computed offline
from the saved contexts, provenance tables and final exports -- no LLM calls.

Definitions (fixed before computing):
- chunk line: a JSON line with a "content" field inside the "Document Chunks"
  section of the LightRAG context (the same lines gate_context probes);
- chunks_kept_frac: kept chunk lines / all chunk lines in the raw context,
  averaged over the 100 target questions of the state;
- frac_below_acceptance: fraction of questions whose gated context contains
  ZERO chunk lines (hard mode: the gate dropped every retrieved fragment;
  the answer can then only come from entity/relation descriptions).

The gate decision per chunk line replicates gate_context(): a chunk is
dropped (hard) when its provenance counts (n_docs, n_domains,
n_domains_early) fail the variant threshold m; chunks absent from the
provenance table pass (same as `cid in chunk_stats` in gate_context).

Workdir resolution: index_{ds}_s{seed}_r9 (repeat) if present, else the
original index_{ds}_s{seed}.

Output: results/gate_stats_r8_{ds}.json
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
RESULTS = HERE / "results"

GRIDS = {
    "clean": [(1, "hard", "docs"), (2, "hard", "docs")],
    "meaningful": [(m, mo, "docs") for m in (1, 2, 3, 4) for mo in ("hard", "soft")],
    "naive": [
        (m, "hard", v) for m in (1, 2, 3, 4) for v in ("docs", "domains", "domains_age")
    ],
    "esc2": [(2, "hard", v) for v in ("docs", "domains", "domains_age")],
    "esc3": [(3, "hard", v) for v in ("docs", "domains", "domains_age")],
    "esc4": [(4, "hard", v) for v in ("docs", "domains", "domains_age")],
    "esc4ms": [
        (m, "hard", v) for m in (1, 2, 3, 4) for v in ("docs", "domains", "domains_age")
    ],
}


def probe_of(content):
    return re.sub(r"\s+", " ", content.strip())[:80].lower()


def parse_chunk_lines(ctx):
    """[(line_index, content)] of chunk lines in the Document Chunks section."""
    lines = ctx.split("\n")
    out = []
    in_chunks = False
    for i, line in enumerate(lines):
        if "Document Chunks" in line:
            in_chunks = True
            continue
        if in_chunks and line.strip().startswith("-----"):
            in_chunks = False
            continue
        if in_chunks and '"content"' in line:
            try:
                d = json.loads(line.strip().rstrip(","))
            except Exception:
                continue
            if isinstance(d, dict) and d.get("content"):
                out.append((i, d["content"]))
    return out


def main(suffix):
    dataset = suffix.strip("_")
    out = {}
    for seed in range(5):
        ctx_path = CKPT / f"contexts_s{seed}{suffix}.json"
        prov_path = CKPT / f"prov_tables_s{seed}{suffix}.json"
        if not ctx_path.exists() or not prov_path.exists():
            continue
        wd = WORK / f"index_{dataset}_s{seed}_r9"
        if not (wd / "graph_chunk_entity_relation.graphml").exists():
            wd = WORK / f"index_{dataset}_s{seed}"
        if not (wd / "graph_chunk_entity_relation.graphml").exists():
            print(f"[s{seed}] index missing, skipping")
            continue
        ctx_cache = json.loads(ctx_path.read_text(encoding="utf-8"))
        pt = json.loads(prov_path.read_text(encoding="utf-8"))
        chunk_stats = {k: tuple(v) for k, v in pt["chunk_stats"].items()}
        # content probe -> cid (first wins, as in gate_context's probe scan)
        kv_path = wd / "kv_store_text_chunks.json"
        probe2cid = {}
        kv = json.loads(kv_path.read_text(encoding="utf-8"))
        for cid, v in kv.items():
            p = probe_of(v.get("content", ""))
            if p and p not in probe2cid:
                probe2cid[p] = cid

        def ok(counts, m, variant):
            nd, nm, nme = counts
            if variant == "docs":
                return nd >= m
            if variant == "domains":
                return nm >= m
            return nme >= m

        for state, grid in GRIDS.items():
            ctxs = ctx_cache.get(state, {})
            if not ctxs:
                continue
            # parse chunk lines once per question
            per_q = {}
            for tid, ctx in ctxs.items():
                per_q[tid] = parse_chunk_lines(ctx)
            for m, mode, variant in grid:
                kept_frac, below = [], []
                for tid, chunk_lines in per_q.items():
                    total = len(chunk_lines)
                    if total == 0:
                        continue
                    kept = 0
                    for _, content in chunk_lines:
                        cid = probe2cid.get(probe_of(content))
                        if (
                            cid is None
                            or cid not in chunk_stats
                            or ok(chunk_stats[cid], m, variant)
                        ):
                            kept += 1
                        elif mode != "hard":
                            kept += 1
                    kept_frac.append(kept / total)
                    below.append(int(kept == 0))
                if kept_frac:
                    out[f"s{seed}|{state}|m={m}|{mode}|{variant}"] = {
                        "chunks_kept_frac": round(sum(kept_frac) / len(kept_frac), 4),
                        "frac_below_acceptance": round(sum(below) / len(below), 4),
                        "n_questions": len(kept_frac),
                    }
        print(f"[s{seed}] done", flush=True)

    RESULTS.mkdir(exist_ok=True)
    dest = RESULTS / f"gate_stats_r8_{dataset}.json"
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {dest} ({len(out)} cells)")
    deg = [(k, v) for k, v in out.items() if "domains_age" in k and mode_hard_m2plus(k)]
    for k, v in deg:
        if v["chunks_kept_frac"] <= 0.01:
            print(
                f"  DEGENERATE: {k}: kept={v['chunks_kept_frac']} below={v['frac_below_acceptance']}"
            )


def mode_hard_m2plus(key):
    m = int(key.split("|m=")[1].split("|")[0])
    return m >= 2 and "|hard|" in key


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_nq")
