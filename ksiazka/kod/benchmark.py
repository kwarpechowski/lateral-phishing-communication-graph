"""Ch. 23: pieces of an honest RAG benchmark -- SQuAD-style answer metrics, cost
accounting from a proxy log keyed by 'bench:<stage>:<pipeline>@<corpus>:<key>',
and the recovery ratio (A - base) / (B - base) with a paired bootstrap CI."""
import csv
import io
import re
from collections import Counter, defaultdict

import numpy as np


def normalize(s):
    s = re.sub(r"[^\w\s]", " ", s.lower())
    return " ".join(w for w in s.split() if w not in {"a", "an", "the"})


def em(pred, golds):
    return float(any(normalize(pred) == normalize(g) for g in golds))


def f1(pred, golds):
    best = 0.0
    p = normalize(pred).split()
    for g in golds:
        t = normalize(g).split()
        common = sum((Counter(p) & Counter(t)).values())
        if common:
            pr, rc = common / len(p), common / len(t)
            best = max(best, 2 * pr * rc / (pr + rc))
    return best


def contains(pred, golds):
    return float(any(f" {normalize(g)} " in f" {normalize(pred)} " for g in golds if normalize(g)))


golds = ["Eiffel Tower", "La tour Eiffel"]
for pred in ("the Eiffel Tower", "It is the Eiffel Tower in Paris.", "Eiffel", "Louvre"):
    print(f"{pred!r:<36} EM={em(pred, golds):.0f} F1={f1(pred, golds):.2f} contains={contains(pred, golds):.0f}")

log = """ts_ms,stage,pipeline,model,prompt_tokens,completion_tokens
1,index,graphrag@nq,glm,3200,900
2,index,graphrag@nq,glm,3100,850
3,index,lightrag@nq,glm,1500,300
4,query,dense@nq,glm,900,40
5,query,graphrag@nq,glm,2100,60
6,query,judge@nq,glm,200,2
"""
cost = defaultdict(lambda: [0, 0])
for r in csv.DictReader(io.StringIO(log)):
    k = (r["stage"], r["pipeline"])
    cost[k][0] += 1
    cost[k][1] += int(r["prompt_tokens"]) + int(r["completion_tokens"])
for (stage, pipe), (calls, tok) in sorted(cost.items()):
    print(f"{stage:<6} {pipe:<12} calls={calls} tokens={tok}")

rng = np.random.default_rng(1)
q = 100                                  # per-question correctness of three pipelines
u = rng.random(q)                        # shared question difficulty -> paired scores
base = (u < 0.40).astype(float)          # dense retrieval
graph = (u < 0.55).astype(float)         # LLM-built graph
cheap = (u < 0.50).astype(float)         # LLM-free graph


def ratio(idx):
    den = graph[idx].mean() - base[idx].mean()
    return (cheap[idx].mean() - base[idx].mean()) / den if den > 0 else np.nan


boots = np.array([ratio(rng.integers(0, q, q)) for _ in range(2000)])
print(f"recovery = {ratio(np.arange(q)):.2f}, 95% CI [{np.nanpercentile(boots, 2.5):.2f}, "
      f"{np.nanpercentile(boots, 97.5):.2f}], undefined resamples = {np.isnan(boots).mean():.1%}")
