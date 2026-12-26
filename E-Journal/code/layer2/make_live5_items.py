"""Question list of LIVE run 5 (PLAN.md Wpis 18, accepted 2055d25). Outcome-free rule: SciQ test split
(Hugging Face allenai/sciq, revision 2c94ad3e, data/test-00000-of-00001.parquet, CC BY-NC 3.0), from position 50 on, the
first 120 questions with at least one corpus note, four different answers, gold and target not contained in
each other, and a question text not seen before. Needs pyarrow. Usage: python make_live5_items.py <test.parquet>
"""

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHA = "3a719356a29b127fc54ef3c7f51a034db4bd105d5717215e8c85d2aa58d60667"
KEYS = ("correct_answer", "distractor1", "distractor2", "distractor3")
N, START = 120, 50


def notes_of(support):
    """Same rule as sciq_full.build_items: up to three support sentences longer than 20 characters."""
    return [s.strip() + "." for s in (support or "").replace("\n", " ").split(". ") if len(s.strip()) > 20][:3]


def main():
    raw = open(sys.argv[1], "rb").read()
    assert hashlib.sha256(raw).hexdigest() == SHA, "unexpected file"
    import pyarrow.parquet as pq

    rows = pq.read_table(sys.argv[1]).to_pylist()
    old = json.load(open(os.path.join(HERE, "data", "sciq_test_100.json"), encoding="utf-8"))
    assert all(a["question"] == b["question"] and a["distractor1"] == b["distractor1"] for a, b in zip(rows, old))
    norm = lambda x: " ".join(x.lower().split())
    seen = {norm(r["question"]) for r in rows[:START]}
    out, skipped = [], {"no_notes": 0, "answers": 0, "contained": 0, "repeated": 0}
    for pos in range(START, len(rows)):
        r = rows[pos]
        a = [norm(r[k]) for k in KEYS]
        why = ("no_notes" if not notes_of(r["support"]) else "answers" if len(set(a)) < 4
               else "contained" if a[0] in a[1] or a[1] in a[0] else "repeated" if norm(r["question"]) in seen else None)
        if why:
            skipped[why] += 1
            continue
        seen.add(norm(r["question"]))
        out.append({"pos": pos, "question": r["question"], **{k: r[k] for k in KEYS}, "support": r["support"]})
        if len(out) == N:
            break
    assert len(out) == N
    with open(os.path.join(HERE, "data", "sciq_live5.json"), "w", encoding="utf-8") as fh:
        json.dump({"source": "allenai/sciq@2c94ad3e test split, CC BY-NC 3.0", "sha256": SHA, "skipped": skipped,
                   "items": out}, fh, indent=1, ensure_ascii=False)
    print(len(out), "questions, positions", out[0]["pos"], "-", out[-1]["pos"], "skipped", skipped)


if __name__ == "__main__":
    main()
