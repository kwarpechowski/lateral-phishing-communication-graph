"""LightRAG retrieval -> contexts.jsonl (same format as `harness retrieve`).

Uses QueryParam(only_need_context=True): LightRAG builds its retrieval context (keyword
extraction by the LLM + graph and vector lookup) but does not answer; the answer stage
(`harness answer`) then answers every pipeline with the same prompt and context budget.
The keyword-extraction calls are query-stage cost and go through the proxy as
bench:query:lightrag@<corpus>.

Usage: python query_lightrag.py --workdir WD --queries queries.jsonl --corpus-name nq --out ctx.jsonl
"""
import argparse
import asyncio
import json
import os
import time
from pathlib import Path


async def run(a) -> None:
    from lightrag import LightRAG, QueryParam
    from lightrag.llm.openai import openai_complete
    from lightrag.utils import EmbeddingFunc
    from sentence_transformers import SentenceTransformer

    em = SentenceTransformer("BAAI/bge-small-en-v1.5")

    async def embed(texts):
        return em.encode(list(texts), normalize_embeddings=True)

    rag = LightRAG(
        working_dir=str(a.workdir),
        llm_model_func=openai_complete,
        llm_model_name=a.model,
        llm_model_kwargs={"base_url": a.base_url, "temperature": 0.1,
                          "api_key": f"bench:query:lightrag@{a.corpus_name}:{a.key}"},
        embedding_func=EmbeddingFunc(embedding_dim=384, max_token_size=512, func=embed),
        llm_model_max_async=4,
    )
    if hasattr(rag, "initialize_storages"):
        await rag.initialize_storages()
    done = set()
    if a.out.exists():
        done = {json.loads(l)["qid"] for l in a.out.read_text(encoding="utf-8").splitlines() if l.strip()}
    qs = [json.loads(l) for l in a.queries.read_text(encoding="utf-8").splitlines() if l.strip()]
    with a.out.open("a", encoding="utf-8") as f:
        for i, q in enumerate(qs):
            if q["_id"] in done:
                continue
            t0 = time.time()
            ctx = await rag.aquery(q["text"], param=QueryParam(mode=a.mode, only_need_context=True,
                                                              top_k=a.top_k))
            f.write(json.dumps({"qid": q["_id"], "pipeline": "lightrag", "chunks": [],
                                "context": str(ctx), "retrieve_ms": (time.time() - t0) * 1e3},
                               ensure_ascii=False) + "\n")
            f.flush()
            print(f"[query_lightrag] {i + 1}/{len(qs)}", flush=True)
    if hasattr(rag, "finalize_storages"):
        await rag.finalize_storages()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", type=Path, required=True)
    ap.add_argument("--queries", type=Path, required=True)
    ap.add_argument("--corpus-name", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mode", default="hybrid")
    ap.add_argument("--top-k", type=int, default=60)
    ap.add_argument("--base-url", default=os.environ.get("PROXY_BASE_URL", "http://127.0.0.1:8090/v1"))
    ap.add_argument("--key", default=os.environ.get("LLM_API_KEY", ""))
    ap.add_argument("--model", default=os.environ.get("LLM_MODEL", "glm-5-2"))
    a = ap.parse_args()
    if not a.key:
        raise SystemExit("missing LLM_API_KEY")
    asyncio.run(run(a))


if __name__ == "__main__":
    main()
