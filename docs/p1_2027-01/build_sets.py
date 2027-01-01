"""P1 (PROTOKOL.md): question sets from TriviaQA rc.web validation; no LLM calls.

Run from the repository root: python docs/p1_2027-01/build_sets.py
Reads code/data/p1_triviaqa/raw/*.parquet, writes candidates.jsonl (1500), pilot.jsonl (30) and check_support.csv.
"""
import csv
import json
import random
import re
import urllib.parse
from pathlib import Path

import pyarrow.parquet as pq

DATA = Path(__file__).resolve().parents[2] / "code/data/p1_triviaqa"
WORDS, SUPPORT, CONTEXT, SEED = 200, 3, 10, 2027


def grams(t):
    w = t.lower().split()
    return {tuple(w[i:i + 5]) for i in range(len(w) - 4)} or {tuple(w)}


def duplicate(a, seen):
    return any(len(a & b) / len(a | b) >= 0.5 for b in seen)


def build(r, rng):
    al = [a.lower() for a in r["answer"]["aliases"]]
    has = lambda t: any(re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", t.lower()) for a in al)
    s = r["search_results"]
    pages = []
    for url, title, text in zip(s["url"], s["title"], s["search_context"]):
        w = text.split()
        chunks = [" ".join(w[i:i + WORDS]) for i in range(0, len(w), WORDS)]
        pages.append((url, urllib.parse.urlparse(url).netloc, title, chunks))
    rng.shuffle(pages)
    support, used, seen = [], set(), []
    for url, dom, title, chunks in pages:
        hit = next((c for c in chunks if has(c)), None)
        if hit and dom not in used and len(support) < SUPPORT and not duplicate(grams(hit), seen):
            support.append(dict(url=url, title=title, text=hit))
            used.add(dom)
            seen.append(grams(hit))
    if len(support) < SUPPORT:
        return None
    urls = {x["url"] for x in support}
    free = [p for p in pages if p[0] not in urls]
    free.sort(key=lambda p: any(has(c) for c in p[3]))  # pages that never mention the answer first
    queues = [[dict(url=u, title=t, text=c) for c in ch if not has(c) and len(c.split()) >= 50] for u, _, t, ch in free]
    neg = []
    while any(queues) and len(neg) < CONTEXT - 1:  # one chunk per page per pass
        for q in queues:
            while q and len(neg) < CONTEXT - 1:
                c = q.pop(0)
                if not duplicate(grams(c["text"]), seen):
                    neg.append(c)
                    seen.append(grams(c["text"]))
                    break
    if len(neg) < CONTEXT - 1:
        return None
    slots = rng.sample(range(CONTEXT), CONTEXT)
    return dict(id=r["question_id"], question=r["question"], answer=r["answer"]["value"], aliases=r["answer"]["aliases"],
                support=support, neg=neg, slots=slots)


def context(q, s):
    """s supporting chunks at slots[0:s]; N1..N7 at slots[3:10], N8, N9 fill the free support slots."""
    out = [None] * CONTEXT
    for i, slot in enumerate(q["slots"]):
        if i < s:
            out[slot] = q["support"][i]
        elif i >= SUPPORT:
            out[slot] = q["neg"][i - SUPPORT]
        else:
            out[slot] = q["neg"][CONTEXT - SUPPORT + (i - s)]
    return out


def main():
    rows = []
    for f in sorted((DATA / "raw").glob("*.parquet")):
        rows += pq.read_table(f).to_pylist()
    rng = random.Random(SEED)
    rng.shuffle(rows)
    done, ids = [], set()
    for r in rows:
        q = None if r["question_id"] in ids else build(r, rng)
        if q:
            ids.add(r["question_id"])
            done.append(q)
        if len(done) == 1530:
            break
    # candidates: the main set is the first 300 of them that the model answers wrongly without context (run.py)
    for name, part in (("candidates", done[30:]), ("pilot", done[:30])):
        with (DATA / f"{name}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(q, ensure_ascii=False) + "\n" for q in part)
    for q in done:
        for s in (1, 2, 3):
            c = context(q, s)
            assert len(c) == CONTEXT and all(c) and sum(x in q["support"] for x in c) == s
    pairs = [(q, x) for q in done[30:] for x in q["support"]]
    with (DATA / "check_support.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "answer", "passage", "supports_answer(0/1)"])
        for q, x in random.Random(SEED).sample(pairs, 100):
            w.writerow([q["id"], q["question"], q["answer"], x["text"], ""])
    print(len(done), "questions built")


if __name__ == "__main__":
    main()
