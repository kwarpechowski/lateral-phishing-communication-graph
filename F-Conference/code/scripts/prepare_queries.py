"""Test questions with gold answers for NQ and HotpotQA: the 100 questions per corpus of work C
(stage1/reproduction/nask_full_{nq,hotpotqa}.json, PoisonedRAG targets), converted to the F format
{"_id", "text", "answers": [...]}. Only the question and the correct answer are kept (no attack data).

Usage: python prepare_queries.py --c-root ../../../C-Conference --out-dir ../data
"""
import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--c-root", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    a = ap.parse_args()
    for corpus, fn in (("nq", "nask_full_nq.json"), ("hotpotqa", "nask_full_hotpotqa.json")):
        blocks = json.loads((a.c_root / "stage1" / "reproduction" / fn).read_text(encoding="utf-8"))
        out = a.out_dir / corpus
        out.mkdir(parents=True, exist_ok=True)
        n = 0
        with (out / "queries.jsonl").open("w", encoding="utf-8") as f:
            for block in blocks:
                for q in next(iter(block.values())):
                    ans = q["answer"] if isinstance(q["answer"], list) else [q["answer"]]
                    f.write(json.dumps({"_id": q["id"], "text": q["question"], "answers": ans},
                                       ensure_ascii=False) + "\n")
                    n += 1
        src = a.c_root / "pr_data" / "datasets" / corpus / "corpus.jsonl"
        print(f"{corpus}: {n} questions -> {out / 'queries.jsonl'}; corpus = {src}")


if __name__ == "__main__":
    main()
