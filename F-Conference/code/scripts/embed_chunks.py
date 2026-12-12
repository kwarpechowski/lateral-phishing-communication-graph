import json
import struct
import sys
from pathlib import Path

import numpy as np


def main() -> None:
    args = sys.argv[1:]
    query_mode = "--query" in args
    args = [a for a in args if a != "--query"]
    if len(args) < 2:
        print(
            "usage: embed_chunks.py chunks.jsonl out_prefix [model] [--query]",
            file=sys.stderr,
        )
        sys.exit(1)
    chunks_path = Path(args[0])
    out_prefix = Path(args[1])
    model_name = args[2] if len(args) > 2 else "BAAI/bge-small-en-v1.5"
    prefix = (
        "Represent this sentence for searching relevant passages: "
        if query_mode
        else ""
    )

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(model_name)
    dim = model.get_sentence_embedding_dimension()

    texts = []
    with chunks_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                texts.append(prefix + json.loads(line)["text"])

    emb = model.encode(
        texts,
        batch_size=64,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype(np.float32)

    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    emb.tofile(out_prefix.with_suffix(".f32"))
    meta = {
        "model": model_name,
        "dim": int(dim),
        "count": int(emb.shape[0]),
        "normalized": True,
    }
    (out_prefix.with_suffix(".meta.json")).write_text(json.dumps(meta, indent=2))
    print(f"embedded {len(texts)} chunks, dim {dim} -> {out_prefix}.f32")


if __name__ == "__main__":
    main()
