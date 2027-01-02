# Run from code/: python ../docs/q1_2027-01/dedup.py
import sys, datetime as dt
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.stats import rankdata

CODE = Path(__file__).resolve().parents[2] / "code"
sys.path[:0] = [str(CODE), str(CODE / "experiments")]
import types
# the parser module imports a classifier library that the parser itself does not use
sys.modules.setdefault("lightgbm", types.SimpleNamespace(LGBMClassifier=None))
import exp_r27_parse as P

def streams():
    paths = sorted(f for f in (CODE / "data/enron/maildir").rglob("*") if f.is_file())
    with Pool(6) as pool:
        res = [r for r in pool.map(P.one, paths, chunksize=256) if r is not None and r[3] >= 0]
    lo, hi = (dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc).timestamp() for y in (1999, 2003))
    raw, seen = [], {}
    for key, frm, rec, b in res:
        t = key[1]
        if lo <= t < hi:
            raw += [(t, frm, x) for x in sorted(set(rec))]
            seen.setdefault(key, set()).update(rec)
    dedup = [(k[1], k[0], x) for k, rec in seen.items() for x in sorted(rec)]
    senders = {s for s, c in Counter(k[0] for k in seen).items() if c >= 20}
    return {n: sorted((e for e in ev if e[1] in senders), key=lambda e: e[0]) for n, ev in (("raw", raw), ("dedup", dedup))}

def auroc(y, s):
    r = rankdata(s)
    return (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())

def evaluate(ev, cut, strict, people):
    pair, last, pop = defaultdict(Counter), defaultdict(dict), Counter()
    rr = {n: [] for n in ("count", "recency", "popularity")}
    rngs = [np.random.default_rng(s) for s in range(10)]
    pos, neg = [], [[] for _ in rngs]
    pending = []
    def push(t, s, r):
        pair[s][r] += 1; last[s][r] = t; pop[r] += 1
    for t, s, r in ev:
        if strict and pending and pending[0][0] < t:
            for e in pending: push(*e)
            pending = []
        if t >= cut:
            seen = pair[s]
            for name, score in (("count", seen), ("recency", last[s]), ("popularity", pop)):
                v = score.get(r)
                if v is None:
                    rr[name].append(0.0)
                else:  # average rank among ties; never-seen recipients count as reciprocal rank 0
                    vals = np.fromiter(score.values(), float, len(score))
                    rr[name].append(1.0 / ((vals > v).sum() + ((vals == v).sum() + 1) / 2))
            pos.append(seen.get(r, 0))
            for k, g in enumerate(rngs):
                if g.random() < 0.01:
                    neg[k].append(seen.get(people[g.integers(len(people))], 0))
        pending.append((t, s, r)) if strict else push(t, s, r)
    out = {f"mrr_{n}": float(np.mean(v)) for n, v in rr.items()}
    p = np.array(pos, float)
    out["auc_injected"] = float(np.mean([auroc(np.r_[np.zeros(len(p), bool), np.ones(len(n), bool)], -np.r_[p, n]) for n in neg]))
    return out

if __name__ == "__main__":
    st = streams()
    cut = st["dedup"][int(0.8 * len(st["dedup"]))][0]
    people = sorted({e[2] for e in st["dedup"]})
    for strict in (True, False):
        res = {n: evaluate(ev, cut, strict, people) for n, ev in st.items()}
        print("strictly earlier" if strict else "stream order", {n: len(ev) for n, ev in st.items()})
        for m in res["raw"]:
            print(f"  {m:16s} raw {res['raw'][m]:.3f}  dedup {res['dedup'][m]:.3f}  diff {res['raw'][m]-res['dedup'][m]:+.3f}")
