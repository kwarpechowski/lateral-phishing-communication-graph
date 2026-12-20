import argparse
import asyncio
import json
import os
import time
from pathlib import Path


def bench_key(stage: str, pipeline: str, real_key: str) -> str:
    return f"bench:{stage}:{pipeline}:{real_key}"


def strip_v1(base_url: str) -> str:
    return base_url.rstrip("/").removesuffix("/v1")


async def run(
    corpus: Path, workdir: Path, limit: int, base_url: str, real_key: str, model: str,
    corpus_name: str,
) -> None:
    from lightrag import LightRAG
    from lightrag.llm.openai import openai_complete
    from lightrag.utils import EmbeddingFunc
    from sentence_transformers import SentenceTransformer

    workdir.mkdir(parents=True, exist_ok=True)
    docs = []
    with corpus.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            docs.append(f"{d.get('title', '')}\n{d.get('text', '')}".strip())
            if limit and len(docs) >= limit:
                break

    em = SentenceTransformer("BAAI/bge-small-en-v1.5")

    async def embed(texts):
        return em.encode(list(texts), normalize_embeddings=True)

    rag = LightRAG(
        working_dir=str(workdir),
        llm_model_func=openai_complete,
        llm_model_name=model,
        llm_model_kwargs={
            "base_url": base_url,
            "api_key": bench_key("index", f"lightrag@{corpus_name}", real_key),
            "temperature": 0.1,
        },
        embedding_func=EmbeddingFunc(embedding_dim=384, max_token_size=512, func=embed),
        llm_model_max_async=4,
    )

    t0 = time.time()
    if hasattr(rag, "initialize_storages"):
        await rag.initialize_storages()
    batch = 200
    inserted = 0
    for i in range(0, len(docs), batch):
        chunk = docs[i : i + batch]
        if hasattr(rag, "ainsert"):
            await rag.ainsert(chunk)
        else:
            rag.insert(chunk)
        inserted += len(chunk)
        print(
            f"[index_lightrag] {inserted}/{len(docs)} docs, {time.time() - t0:.0f}s",
            flush=True,
        )

    dt = time.time() - t0
    print(f"[index_lightrag] DONE: {inserted} docs in {dt:.0f}s wall-clock", flush=True)

    if hasattr(rag, "finalize_storages"):
        await rag.finalize_storages()

    try:
        status_file = workdir / "kv_store_doc_status.json"
        all_status = json.loads(status_file.read_text(encoding="utf-8"))
        counts = {}
        for v in all_status.values():
            s = str(v.get("status"))
            counts[s] = counts.get(s, 0) + 1
        print(f"[index_lightrag] doc_status: {json.dumps(counts)}", flush=True)
        failed = counts.get("failed", 0)
        if failed:
            print(f"[index_lightrag] WARNING: {failed} failed docs", flush=True)
    except Exception as e:
        print(f"[index_lightrag] doc_status unavailable: {e}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--corpus-name", required=True, help="nq | hotpotqa | 2wiki (cost label)")
    p.add_argument(
        "--base-url",
        default=os.environ.get("PROXY_BASE_URL", "http://127.0.0.1:8090/v1"),
    )
    p.add_argument("--key", default=os.environ.get("LLM_API_KEY", ""))
    p.add_argument("--model", default=os.environ.get("LLM_MODEL", "glm-5.2"))
    args = p.parse_args()
    if not args.key:
        raise SystemExit("missing LLM_API_KEY (set env or --key)")
    asyncio.run(
        run(
            args.corpus,
            args.workdir,
            args.limit,
            args.base_url.rstrip("/"),
            args.key,
            args.model,
            args.corpus_name,
        )
    )


if __name__ == "__main__":
    main()
