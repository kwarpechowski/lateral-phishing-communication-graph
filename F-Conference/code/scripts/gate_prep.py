"""Inputs of the local gate (PLAN.md Wpis 4): passages and gold indices, bge-small embeddings,
spaCy entities and the reranked dense top-50. No LLM calls; the graphs and the walk are in Rust
(crates/analysis/src/bin/gate.rs).

Usage: python gate_prep.py --repro ../data/hipporag_repro --out ../data/gate
"""
import argparse
import json
from pathlib import Path

import numpy as np
import spacy
import torch
from sentence_transformers import CrossEncoder, SentenceTransformer

DROP = {"DATE", "TIME", "PERCENT", "MONEY", "QUANTITY", "ORDINAL", "CARDINAL"}
INSTRUCTION = "Represent this sentence for searching relevant passages: "
SETS = ("hotpotqa", "2wikimultihopqa", "musique")


def load(repro: Path, name: str):
    corpus = json.loads((repro / f"{name}_corpus.json").read_text(encoding="utf-8"))
    qs = json.loads((repro / f"{name}.json").read_text(encoding="utf-8"))
    passages = [f"{d['title']}\n{d['text']}" for d in corpus]
    by_title, by_pair = {}, {}
    for i, d in enumerate(corpus):
        by_title.setdefault(d["title"], []).append(i)
        by_pair[(d["title"], d["text"])] = i
    queries = []
    for q in qs:
        if name == "musique":
            gold = {by_pair[(p["title"], p["paragraph_text"])] for p in q["paragraphs"] if p["is_supporting"]}
        else:
            gold = set()
            for title in {t for t, _ in q["supporting_facts"]}:
                assert len(by_title[title]) == 1, (name, title)
                gold.add(by_title[title][0])
        assert gold, (name, q["question"])
        queries.append({"id": q.get("_id", q.get("id")), "text": q["question"], "gold": sorted(gold)})
    return [d["title"] for d in corpus], passages, queries


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repro", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    enc = SentenceTransformer("BAAI/bge-small-en-v1.5", device=device, local_files_only=True)
    rer = CrossEncoder("BAAI/bge-reranker-base", device=device, max_length=512, local_files_only=True)
    nlp = spacy.load("en_core_web_sm")
    for name in SETS:
        out = a.out / name
        out.mkdir(parents=True, exist_ok=True)
        titles, passages, queries = load(a.repro, name)
        print(name, len(passages), "passages", len(queries), "queries", flush=True)
        with (out / "passages.jsonl").open("w", encoding="utf-8") as f:
            for t, p in zip(titles, passages):
                f.write(json.dumps({"title": t, "text": p}, ensure_ascii=False) + "\n")
        with (out / "queries.jsonl").open("w", encoding="utf-8") as f:
            for q in queries:
                f.write(json.dumps(q, ensure_ascii=False) + "\n")

        kw = dict(batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
        emb = enc.encode(passages, **kw).astype(np.float32)
        qemb = enc.encode([INSTRUCTION + q["text"] for q in queries], **kw).astype(np.float32)
        emb.tofile(out / "emb.f32")
        qemb.tofile(out / "qemb.f32")
        print(name, "embedded", flush=True)

        with (out / "ents.jsonl").open("w", encoding="utf-8") as f:
            for doc in nlp.pipe(passages, batch_size=64):
                ents = {" ".join(e.text.casefold().split()) for e in doc.ents if e.label_ not in DROP}
                f.write(json.dumps(sorted(x for x in ents if len(x) >= 2), ensure_ascii=False) + "\n")
        print(name, "NER done", flush=True)

        top = np.argsort(-(qemb @ emb.T), axis=1, kind="stable")[:, :50]
        pairs = [(q["text"], passages[i]) for q, row in zip(queries, top) for i in row]
        scores = rer.predict(pairs, batch_size=64, show_progress_bar=False).reshape(len(queries), 50)
        with (out / "rerank.jsonl").open("w", encoding="utf-8") as f:
            for row, s in zip(top, scores):
                order = np.argsort(-s, kind="stable")
                f.write(json.dumps([int(row[j]) for j in order]) + "\n")
        print(name, "reranked", flush=True)


if __name__ == "__main__":
    main()
