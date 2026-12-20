"""MS GraphRAG (PyPI graphrag 3.x, as in work C R8/R9): index and local-search context through the
cost proxy.

  index:   python graphrag_run.py index --corpus corpus.jsonl --corpus-name nq --root WS [--limit N]
  context: python graphrag_run.py context --queries queries.jsonl --root WS --out ctx.jsonl

Before `index`, start the helper server so that GraphRAG's chat calls reach the proxy under the
index bench key:
  python embeddings_server.py --port 9997 --upstream $PROXY_BASE_URL --key "bench:index:graphrag@nq:$LLM_API_KEY"
`context` builds the local-search context only (entity/relationship/report/text-unit tables;
embeddings, no LLM call), like C (exp_gate_r8_graphrag.context_for); answers come from
`harness answer`. Settings and prompts: graphrag_settings/ (copied from C, default extraction
prompt, no tuning).
"""
import argparse
import asyncio
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build_workspace(a) -> None:
    inp = a.root / "input"
    if inp.exists():
        shutil.rmtree(inp)
    inp.mkdir(parents=True)
    n = 0
    for line in a.corpus.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in d["_id"])
        (inp / f"{safe}.txt").write_text(f"{d.get('title', '')}\n{d.get('text', '')}".strip(), encoding="utf-8")
        n += 1
        if a.limit and n >= a.limit:
            break
    tpl = (HERE / "graphrag_settings" / "settings_template.yaml").read_text(encoding="utf-8")
    (a.root / "settings.yaml").write_text(tpl.replace("model: glm-5-2", f"model: {a.model}"), encoding="utf-8")
    if not (a.root / "prompts").exists():
        shutil.copytree(HERE / "graphrag_settings" / "prompts", a.root / "prompts")
    base = f"http://127.0.0.1:{a.helper_port}/v1"
    (a.root / ".env").write_text(f"GRAPHRAG_API_KEY=dummy-local\nOPENAI_BASE_URL={base}\n"
                                 f"GRAPHRAG_OPENAI_BASE_URL={base}\n", encoding="utf-8")
    print(f"[graphrag] workspace {a.root}: {n} documents", flush=True)


def index(a) -> None:
    build_workspace(a)
    t0 = time.time()
    with (a.root / "index.log").open("ab") as log:
        r = subprocess.run([sys.executable, "-m", "graphrag", "index", "--root", str(a.root)],
                           stdout=log, stderr=subprocess.STDOUT, cwd=str(a.root))
    if r.returncode != 0:
        raise SystemExit(f"graphrag index failed (see {a.root / 'index.log'})")
    print(f"[graphrag] DONE in {time.time() - t0:.0f}s wall-clock", flush=True)


def build_engine(ws: Path):
    """Local-search engine from an index (verbatim logic of C exp_gate_r8_graphrag.build_engine)."""
    import pandas as pd
    from graphrag.config.embeddings import entity_description_embedding
    from graphrag.config.load_config import load_config
    from graphrag.query.factory import get_local_search_engine
    from graphrag.query.indexer_adapters import (read_indexer_entities, read_indexer_relationships,
                                                 read_indexer_reports, read_indexer_text_units)
    from graphrag.utils.api import get_embedding_store

    config = load_config(ws)
    out = ws / "output"
    entities = pd.read_parquet(out / "entities.parquet")
    communities = pd.read_parquet(out / "communities.parquet")
    reports = pd.read_parquet(out / "community_reports.parquet")
    text_units = pd.read_parquet(out / "text_units.parquet")
    relationships = pd.read_parquet(out / "relationships.parquet")
    store = get_embedding_store(config=config.vector_store, embedding_name=entity_description_embedding)
    level = getattr(config.local_search, "community_level", None) or 2
    return get_local_search_engine(
        config=config, reports=read_indexer_reports(reports, communities, level),
        text_units=read_indexer_text_units(text_units),
        entities=read_indexer_entities(entities, communities, level),
        relationships=read_indexer_relationships(relationships), covariates={"claims": []},
        description_embedding_store=store, response_type="multiple paragraphs")


async def context(a) -> None:
    engine = build_engine(a.root)
    params = getattr(engine, "context_builder_params", None) or {}
    qs = [json.loads(l) for l in a.queries.read_text(encoding="utf-8").splitlines() if l.strip()]
    with a.out.open("w", encoding="utf-8") as f:
        for i, q in enumerate(qs):
            t0 = time.time()
            res = engine.context_builder.build_context(query=q["text"], **params)
            f.write(json.dumps({"qid": q["_id"], "pipeline": "graphrag", "chunks": [],
                                "context": str(res.context_chunks), "retrieve_ms": (time.time() - t0) * 1e3},
                               ensure_ascii=False) + "\n")
            if (i + 1) % 25 == 0:
                print(f"[graphrag] context {i + 1}/{len(qs)}", flush=True)
    print(f"[graphrag] contexts -> {a.out}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["index", "context"])
    ap.add_argument("--corpus", type=Path)
    ap.add_argument("--corpus-name", default="")
    ap.add_argument("--queries", type=Path)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--helper-port", type=int, default=9997)
    ap.add_argument("--model", default="glm-5-2")
    a = ap.parse_args()
    a.root.mkdir(parents=True, exist_ok=True)
    if a.mode == "index":
        index(a)
    else:
        asyncio.run(context(a))


if __name__ == "__main__":
    main()
