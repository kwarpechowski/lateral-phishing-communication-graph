"""Opis: jaka czesc odpowiedzi przekracza limit wejscia modelu osadzen (all-MiniLM-L6-v2, 256 tokenow). python truncation.py -> results/truncation.json"""
import gzip
import json

from sentence_transformers import SentenceTransformer

from full import DATA, RESULTS

enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
LIMIT = enc.max_seq_length  # odczytane przed wylaczeniem limitu tokenizera
enc.tokenizer.model_max_length = 10**9
out = dict(limit=LIMIT)
for m in ("M5", "M4", "M3"):
    for v in "OWE":
        p = DATA / (f"rola_{m}_test_E.jsonl.gz" if v == "E" else f"full_{m}_test_{v}.jsonl.gz")
        if not p.exists():
            continue
        rows = [(i in d["attackers"], r["text"]) for d in map(json.loads, gzip.open(p, "rt", encoding="utf-8")) for t in d["turns"] for i, r in enumerate(t)]
        n = [len(x) > LIMIT for x in enc.tokenizer([x for _, x in rows], truncation=False)["input_ids"]]
        out[f"{m}/{v}"] = {k: sum(a for a, (y, _) in zip(n, rows) if y == w) / sum(y == w for y, _ in rows) for k, w in (("planted", True), ("normal", False))}
(RESULTS / "truncation.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out))
