import json, re
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[2] / "F-Conference/code/data/gate"
SETS = ("hotpotqa", "2wikimultihopqa", "musique")

def load(s):
    r = lambda f: [json.loads(x) for x in (D / s / f).open(encoding="utf-8")]
    ps, qs, rr, ents = r("passages.jsonl"), r("queries.jsonl"), r("rerank.jsonl"), r("ents.jsonl")
    emb = np.fromfile(D / s / "emb.f32", dtype=np.float32).reshape(len(ps), -1)
    qemb = np.fromfile(D / s / "qemb.f32", dtype=np.float32).reshape(len(qs), -1)
    return ps, qs, rr, ents, emb, qemb

norm = lambda t: " ".join(t.lower().split())
def forms(title):
    t = norm(title)
    return {t, re.sub(r" \([^()]*\)$", "", t)}

def title_index(titles):
    idx = {}
    for i, t in enumerate(titles):
        for f in forms(t):
            if len(f) >= 4:
                idx.setdefault(f, []).append(i)
    return idx, max(len(f.split()) for f in idx)

def mentioned(text, idx, maxw):
    """passages whose title occurs in text as a whole-word n-gram"""
    w = re.findall(r"[\w'().-]+", norm(text))
    w = [x.strip(".'()-") if not x.startswith("(") else x for x in w]
    out = set()
    for n in range(1, min(maxw, 12) + 1):
        for i in range(len(w) - n + 1):
            out.update(idx.get(" ".join(w[i:i + n]), ()))
    return out

def expand(seeds, neigh, order):
    """0.5*seed weight (1/rank) + 0.5*mass to neigh(i); ties by position in `order`, then dense."""
    h = sum(1 / r for r in range(1, len(seeds) + 1))
    x = {}
    for r, i in enumerate(seeds):
        u = 1 / (r + 1) / h
        x[i] = x.get(i, 0) + 0.5 * u
        nb = neigh(r, i)
        tot = sum(nb.values()) if nb else 0
        if not tot:
            x[i] += 0.5 * u
        for j, w in nb.items():
            x[j] = x.get(j, 0) + 0.5 * u * w / tot
    pos = {p: k for k, p in enumerate(order)}
    ranked = sorted(x, key=lambda p: (-x[p], pos.get(p, 10**6)))
    return ranked + [p for p in order if p not in x]
