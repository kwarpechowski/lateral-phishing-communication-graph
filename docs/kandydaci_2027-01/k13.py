# Run from F-Conference/code with data/venv_gate/bin/python.
from pathlib import Path
import sys, csv, collections
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
rec = lambda top, g, k: len(set(top[:k]) & set(g)) / len(g)
for s in SETS:
    ps, qs, rr, *_ = load(s)
    idx, mw = title_index([p["title"] for p in ps])
    cache = {}
    def nb(r, i):
        if i not in cache:
            cache[i] = {j: 1.0 for j in mentioned(ps[i]["text"].split("\n", 1)[1], idx, mw) if j != i}
        return cache[i]
    res = np.array([[rec(t, q["gold"], 5), rec(t, q["gold"], 10)] for q, o in zip(qs, rr) for t in [expand(o[:5], nb, o)]])
    base = np.array([[rec(o, q["gold"], 5), rec(o, q["gold"], 10)] for q, o in zip(qs, rr)])
    print(s, "rerank %.1f/%.1f  title-match %.1f/%.1f  mean links %.1f" % (*(100 * base.mean(0)), *(100 * res.mean(0)), np.mean([len(v) for v in cache.values()])))
print("--- K3")
rows = collections.defaultdict(dict)
for x in csv.DictReader(open(D.parent / "gate_out/per_question.csv")):
    rows[x["set"]].setdefault(x["system"], []).append(float(x["r5"]))
rng = np.random.default_rng(2027)
for s in SETS:
    base = np.array(rows[s]["rerank"])
    names = [n for n in rows[s] if n not in ("rerank", "dense", "bm25") and "_shuf" not in n]
    M = np.array([rows[s][n] for n in names]) - base
    for n in (100, 300):
        infl, app, true = [], [], []
        for _ in range(1000):
            p = rng.permutation(len(base))
            best = M[:, p[:n]].mean(1).argmax()
            app.append(M[best, p[:n]].mean()); true.append(M[best, p[n:]].mean())
        d = np.array(app) - np.array(true)
        print(s, f"n={n} variants={len(names)} apparent %.2f heldout %.2f inflation median %.2f; apparent>0 but heldout<=0: %.0f%%" % (100*np.median(app), 100*np.median(true), 100*np.median(d), 100*np.mean((np.array(app)>0)&(np.array(true)<=0))))
