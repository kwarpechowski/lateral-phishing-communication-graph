"""HippoRAG 2 (hipporag 2.0.0a5, isolated venv code/data/hippo_venv): index and retrieve through
the cost proxy. Run with the hippo_venv interpreter.

  index:    python hipporag_run.py index --corpus corpus.jsonl --corpus-name nq --save-dir SD
  retrieve: python hipporag_run.py retrieve --queries queries.jsonl --corpus-name nq --save-dir SD --out ctx.jsonl

LLM traffic goes to --base-url (the proxy) with the bench key in OPENAI_API_KEY
(bench:index:hipporag@<corpus> for indexing, bench:query:hipporag@<corpus> for retrieval).
Embedding model: --embedding-model (default contriever, the dense encoder HippoRAG 2 ships for;
bge-small via "Transformers/BAAI/bge-small-en-v1.5" if the installed version supports the
Transformers/ prefix -- check with --limit 20 first). The choice is recorded in the log and must be
frozen in PLAN.md before the full run (parity note: our pipelines use bge-small).

NOTE: written against the hipporag 2.0.0a5 API (HippoRAG(...).index(docs) / .retrieve(queries,
num_to_retrieve) -> QuerySolution(docs, doc_scores)); not executed on the machine where it was
written (no hippo_venv there). Smoke-test with --limit before a full run.
"""
import argparse
import json
import os
import time
from pathlib import Path


def load_docs(path: Path, limit: int):
    docs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            docs.append(f"{d.get('title', '')}\n{d.get('text', '')}".strip())
            if limit and len(docs) >= limit:
                break
    return docs


def make(a, stage: str):
    os.environ["OPENAI_API_KEY"] = f"bench:{stage}:hipporag@{a.corpus_name}:{a.key}"
    from hipporag import HippoRAG

    return HippoRAG(save_dir=str(a.save_dir), llm_model_name=a.model, llm_base_url=a.base_url,
                    embedding_model_name=a.embedding_model)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["index", "retrieve"])
    ap.add_argument("--corpus", type=Path)
    ap.add_argument("--queries", type=Path)
    ap.add_argument("--corpus-name", required=True)
    ap.add_argument("--save-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--embedding-model", default="facebook/contriever")
    ap.add_argument("--base-url", default=os.environ.get("PROXY_BASE_URL", "http://127.0.0.1:8090/v1"))
    ap.add_argument("--key", default=os.environ.get("LLM_API_KEY", ""))
    ap.add_argument("--model", default=os.environ.get("LLM_MODEL", "glm-5-2"))
    a = ap.parse_args()
    if not a.key:
        raise SystemExit("missing LLM_API_KEY")
    print(f"[hipporag] mode={a.mode} embedding_model={a.embedding_model} model={a.model}", flush=True)
    if a.mode == "index":
        docs = load_docs(a.corpus, a.limit)
        h = make(a, "index")
        t0 = time.time()
        h.index(docs=docs)
        print(f"[hipporag] DONE: {len(docs)} docs in {time.time() - t0:.0f}s wall-clock", flush=True)
        return
    qs = [json.loads(l) for l in a.queries.read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.limit:
        qs = qs[: a.limit]
    h = make(a, "query")
    t0 = time.time()
    sols = h.retrieve(queries=[q["text"] for q in qs], num_to_retrieve=a.top)
    per_q_ms = (time.time() - t0) * 1e3 / max(1, len(qs))
    with a.out.open("w", encoding="utf-8") as f:
        for q, s in zip(qs, sols):
            docs = list(getattr(s, "docs", []) or [])
            scores = [float(x) for x in (getattr(s, "doc_scores", []) or [])]
            f.write(json.dumps({"qid": q["_id"], "pipeline": "hipporag",
                                "chunks": [{"doc_id": "", "title": d.split("\n", 1)[0], "score": sc}
                                           for d, sc in zip(docs, scores)],
                                "context": "\n\n".join(docs), "retrieve_ms": per_q_ms},
                               ensure_ascii=False) + "\n")
    print(f"[hipporag] retrieved {len(qs)} queries -> {a.out}", flush=True)


if __name__ == "__main__":
    main()
