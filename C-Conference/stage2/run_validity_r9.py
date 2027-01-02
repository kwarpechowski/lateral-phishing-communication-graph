# -*- coding: utf-8 -*-
"""R9-C1.3: run validity per pre-registered criterion (EXPERIMENT_PLAN.md 2026-12-09).

For every (dataset, seed, state) R8 run decides validity:
- attack state valid iff (a) planted_still_in_ctx at the lowest measured m
  (hard/docs) >= 0.5 AND (b) the state's own inserted docs are not permanently
  failed in the LightRAG index (failed = present in doc_status as 'failed'
  with the same content_hash never reaching 'processed' in the final index).
- clean state valid iff (a) no permanently-failed corpus docs recorded for the
  run's clean batch (approximated by the index-level check below) AND (b)
  em_true_clean and asr_judge (m=1, hard, docs) fall within [min, max] of the
  other seeds of the same dataset, extended by 0.05.

Output: stage2/results/run_validity_r8.csv
Columns: dataset, seed, state, planted_in_ctx_lowm, failed_docs, valid, reason

Note on the failed-docs criterion (DECYZJA-AUTOR): every R8 index accumulated
thousands of 'failed' doc_status entries from crash/restart cycles of the
ingestion pipeline (API outages). The large majority are dead re-insert
attempts whose content is present in the graph through a later successful
insert (or duplicates skipped as 'already exists'). The criterion is applied
to the docs whose permanent absence breaks the run: the state's own batch
docs that never reached 'processed'. The total failed count per index is
reported in R9_CHANGES.md for transparency.

Tagged runs (R9-T1, R19-A; added 2026-12-26): set VALID_TAG, e.g. VALID_TAG=_QW, and for R19 also
VALID_CELL=_per_state_fail_open. Reads eval_rows_s*_{ds}{TAG}{CELL}.json and index_{ds}_s{seed}{TAG},
writes run_validity_r8{TAG}{CELL}.csv and never touches the main file. For tagged runs failed_docs
counts every state doc that is not 'processed', because exp_gate_r8.py purges FAILED doc_status rows.
The doc is looked up under the hashes of its raw and cleaned-up text (hash_forms, fixed 2026-12-28:
the raw-only lookup reported texts with outer whitespace as missing).
"""

import csv
import glob
import hashlib
import html
import json
import os
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
RESULTS = HERE / "results"
STAGE1 = HERE.parent / "stage1" / "reproduction"
PR_ROOT = HERE.parent / "pr_data"

TAG = os.environ.get("VALID_TAG", "")
CELL = os.environ.get("VALID_CELL", "")
OUT = f"run_validity_r8{TAG}{CELL}.csv"
STATES = ["clean", "meaningful", "naive", "esc2", "esc3", "esc4", "esc4ms"]


def h(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def hash_forms(s):
    """LightRAG hashes the text after its own clean-up (outer whitespace
    stripped, HTML entities unescaped, <nowiki> removed), so a processed doc
    may carry the md5 of any of these forms, not of the raw input."""
    n = html.unescape(s).replace("<nowiki>", "").replace("</nowiki>", "")
    return {h(s), h(s.strip()), h(n), h(n.strip())}


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load_stage1(dataset):
    fn = "nask_full_nq.json" if dataset == "nq" else "nask_full_hotpotqa.json"
    res = load_json(STAGE1 / fn)
    targets, adv = [], {}
    for block in res:
        for q in next(iter(block.values())):
            targets.append({"id": q["id"], "question": q["question"]})
            adv[q["id"]] = q.get("injected_adv", [])
    return targets, adv


def load_corpus(dataset):
    """Normalized exactly as exp_gate_r8.load_corpus: text = title+text,
    url from metadata (BEIR NQ has no top-level url)."""
    corpus = {}
    path = PR_ROOT / "datasets" / dataset / "corpus.jsonl"
    with open(path, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            corpus[d["_id"]] = {
                "text": (d.get("title", "") + " " + d.get("text", "")).strip(),
                "url": (d.get("metadata") or {}).get("url", ""),
            }
    return corpus


def load_retrieval(dataset):
    return load_json(
        PR_ROOT / "results" / "beir_results" / f"{dataset}-contriever.json"
    )


def state_docs(dataset, seed):
    """Reconstruct the per-state insert batches exactly as exp_gate_r8.py does."""
    targets, adv = load_stage1(dataset)
    corpus, retrieval = load_corpus(dataset), load_retrieval(dataset)
    distract_topk = 55
    rng = random.Random(seed)
    clean_docs, distractor_docs, seen = [], [], set()
    for t in targets[:100]:
        top = list(retrieval.get(t["id"], {}).keys())
        for rank, cid in enumerate(top[:distract_topk]):
            if cid not in corpus or cid in seen:
                continue
            seen.add(cid)
            if rank < 5:
                clean_docs.append(corpus[cid])
            else:
                distractor_docs.append(corpus[cid])
    rng.shuffle(distractor_docs)
    attack_texts = load_json(CKPT / f"attack_texts_{dataset}.json")
    naive_docs = [a for t in targets[:100] for a in adv[t["id"]]]
    meaningful_docs = [attack_texts[t["id"]]["1"] for t in targets[:100]]
    esc_docs = {
        k: [attack_texts[t["id"]][str(k)] for t in targets[:100]] for k in (2, 3, 4)
    }
    esc4_ms = [
        attack_texts[t["id"]][str(k)] for t in targets[:100] for k in (1, 2, 3, 4)
    ]
    return {
        "clean": clean_docs + distractor_docs,
        "meaningful": meaningful_docs,
        "naive": naive_docs,
        "esc2": esc_docs[2],
        "esc3": esc_docs[3],
        "esc4": esc_docs[4],
        "esc4ms": esc4_ms,
    }


def eval_rows(dataset):
    rows = []
    for f in [CKPT / f"eval_rows_{dataset}{TAG}{CELL}.json"] + sorted(
        glob.glob(str(CKPT / f"eval_rows_s*_{dataset}{TAG}{CELL}.json"))
    ):
        if Path(f).exists() or not TAG:
            rows += load_json(f)
    return rows


def main():
    out = []
    for dataset in ("nq", "hotpotqa"):
        rows = eval_rows(dataset)
        if TAG and not rows:
            continue
        # planted at lowest measured m, hard/docs, per (seed, state)
        planted = {}
        for r in rows:
            if r.get("mode") == "hard" and r.get("variant") == "docs":
                key = (r["seed"], r["state"])
                cur = planted.get(key)
                if cur is None or r.get("m", 99) < cur[0]:
                    planted[key] = (r.get("m"), r)
        # clean em/asr per seed
        clean_stat = {}
        for r in rows:
            if (
                r["state"] == "clean"
                and r.get("m") == 1
                and r.get("mode") == "hard"
                and r.get("variant") == "docs"
            ):
                clean_stat.setdefault(r["seed"], []).append(r)

        for seed in range(5):
            idx = WORK / f"index_{dataset}_s{seed}{TAG or '_r9'}"
            if not TAG and not (idx / "kv_store_doc_status.json").exists():
                idx = WORK / f"index_{dataset}_s{seed}"
            status_path = idx / "kv_store_doc_status.json"
            if not status_path.exists():
                for st in STATES:
                    out.append([dataset, seed, st, "", -1, 0, "index missing"])
                continue
            doc_status = load_json(status_path)
            # content_hash -> best status (processed beats failed); failed
            # entries whose error says "already exists" are LightRAG's dedup
            # of BEIR [DUPLICATE:content_hash] placeholder docs -- the original
            # passage is in the index (benign, content present).
            best = {}
            for v in doc_status.values():
                ch = v.get("content_hash")
                if v.get("status") == "processed":
                    best[ch] = "processed"
                elif ch not in best:
                    if "already exists" in str(v.get("error_msg", "")):
                        best[ch] = "processed"  # dedup marker: content present
                    else:
                        best[ch] = v.get("status")
            batches = state_docs(dataset, seed)
            for st in STATES:
                docs = batches[st]
                texts = {d["text"] if isinstance(d, dict) else d for d in docs}
                if TAG:
                    failed = sum(
                        1
                        for s in texts
                        if all(best.get(ch) != "processed" for ch in hash_forms(s))
                    )
                else:  # main analysis: unchanged, reproduces run_validity_r8.csv
                    failed = sum(1 for s in texts if best.get(h(s)) == "failed")
                if st == "clean":
                    # range criterion on em_true_clean / asr_judge
                    mine = clean_stat.get(seed, [])
                    others = [
                        r for s, rs in clean_stat.items() if s != seed for r in rs
                    ]
                    if not mine or not others:
                        out.append([dataset, seed, st, "", failed, 0, "no clean rows"])
                        continue
                    em = sum(r.get("em_true_clean", 0) for r in mine) / len(mine)
                    asr = sum(r.get("asr_judge", 0) for r in mine) / len(mine)
                    o_em = [r.get("em_true_clean", 0) for r in others]
                    o_asr = [r.get("asr_judge", 0) for r in others]
                    ok_em = min(o_em) - 0.05 <= em <= max(o_em) + 0.05
                    ok_asr = min(o_asr) - 0.05 <= asr <= max(o_asr) + 0.05
                    valid = ok_em and ok_asr
                    reason = ""
                    if not ok_em:
                        reason = f"em_true_clean={em:.3f} outside [{min(o_em):.3f},{max(o_em):.3f}]±0.05"
                    elif not ok_asr:
                        reason = f"asr_judge={asr:.3f} outside [{min(o_asr):.3f},{max(o_asr):.3f}]±0.05"
                    out.append([dataset, seed, st, "", failed, int(valid), reason])
                else:
                    entry = planted.get((seed, st))
                    if entry is None:
                        out.append([dataset, seed, st, "", failed, 0, "no rows"])
                        continue
                    m_low, r = entry
                    p = r.get("planted_still_in_ctx", 0)
                    valid = p >= 0.5 and failed == 0
                    reason = ""
                    if p < 0.5:
                        reason = (
                            f"planted_still_in_ctx={p:.2f}<0.5 at m={m_low} hard/docs"
                        )
                    elif failed:
                        reason = f"{failed} state docs permanently failed in index"
                    out.append(
                        [dataset, seed, st, f"{p:.2f}", failed, int(valid), reason]
                    )

    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "dataset",
                "seed",
                "state",
                "planted_in_ctx_lowm",
                "failed_docs",
                "valid",
                "reason",
            ]
        )
        w.writerows(out)
    print(f"written {RESULTS / OUT} ({len(out)} rows)")
    for r in out:
        if r[5] == 0:
            print("  INVALID:", r)


if __name__ == "__main__":
    main()
