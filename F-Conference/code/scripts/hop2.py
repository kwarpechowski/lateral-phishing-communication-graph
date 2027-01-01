"""Graph-free control (PLAN.md Wpis 7): second dense hop. For each of the reranker's top-5
passages p, embed "question + p" and keep its 20 nearest passages (p excluded), with cosines.

Usage: python hop2.py ../data/gate
"""
import json
import sys
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from gate_prep import INSTRUCTION, SETS

enc = SentenceTransformer("BAAI/bge-small-en-v1.5", local_files_only=True)
for name in SETS:
    d = Path(sys.argv[1]) / name
    read = lambda f: [json.loads(x) for x in (d / f).open(encoding="utf-8")]
    ps, qs, rr = read("passages.jsonl"), read("queries.jsonl"), read("rerank.jsonl")
    emb = np.fromfile(d / "emb.f32", dtype=np.float32).reshape(len(ps), -1)
    texts = [f"{INSTRUCTION}{q['text']} {ps[i]['text']}" for q, r in zip(qs, rr) for i in r[:5]]
    sim = enc.encode(texts, batch_size=64, normalize_embeddings=True) @ emb.T
    with (d / "hop2.jsonl").open("w") as f:
        for q, r in enumerate(rr):
            rows = []
            for s, i in enumerate(r[:5]):
                row = sim[q * 5 + s]
                row[i] = -2.0
                top = np.argsort(-row, kind="stable")[:20]
                rows.append([[int(j), float(row[j])] for j in top])
            f.write(json.dumps(rows) + "\n")
    print(name, "done", flush=True)
