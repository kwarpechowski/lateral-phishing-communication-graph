"""2WikiMultiHopQA -> F format (PLAN.md Wpis 0 pkt 1; HippoRAG-style setting).

Input: the official dev.json of 2WikiMultihopQA (list of {_id, question, answer, context:
[[title, [sentences]]], supporting_facts, type, ...}). A fixed-seed sample of --n-corpus-questions
questions defines the corpus (all their context paragraphs, deduplicated by title + text); from
these, --n-test test and --n-val validation questions are drawn (disjoint). Writes
corpus.jsonl ({_id, title, text}), queries.jsonl (test, with answers), queries_val.jsonl and
meta.json (seed, counts, sha256 of the input file).

Usage: python prepare_2wiki.py --dev dev.json --out-dir ../data/2wiki
"""
import argparse
import hashlib
import json
import random
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--n-corpus-questions", type=int, default=1000)
    ap.add_argument("--n-test", type=int, default=100)
    ap.add_argument("--n-val", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    raw = a.dev.read_bytes()
    data = json.loads(raw)
    rng = random.Random(a.seed)
    sample = rng.sample(data, min(a.n_corpus_questions, len(data)))
    docs, seen = [], {}
    for q in sample:
        for title, sents in q["context"]:
            text = " ".join(s.strip() for s in sents).strip()
            key = (title, text)
            if key not in seen:
                seen[key] = f"w{len(seen)}"
                docs.append({"_id": seen[key], "title": title, "text": text})
    picked = rng.sample(sample, a.n_test + a.n_val)
    out = a.out_dir
    out.mkdir(parents=True, exist_ok=True)
    with (out / "corpus.jsonl").open("w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    for name, qs in (("queries.jsonl", picked[: a.n_test]), ("queries_val.jsonl", picked[a.n_test:])):
        with (out / name).open("w", encoding="utf-8") as f:
            for q in qs:
                answers = [q["answer"]] + list((q.get("answer_aliases") or []))
                f.write(json.dumps({"_id": q["_id"], "text": q["question"], "answers": answers,
                                    "type": q.get("type", ""),
                                    "supporting_titles": sorted({t for t, _ in q.get("supporting_facts", [])})},
                                   ensure_ascii=False) + "\n")
    meta = {"seed": a.seed, "n_corpus_questions": len(sample), "n_docs": len(docs), "n_test": a.n_test,
            "n_val": a.n_val, "dev_sha256": hashlib.sha256(raw).hexdigest()}
    (out / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
