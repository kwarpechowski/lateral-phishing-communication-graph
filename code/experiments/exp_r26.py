"""R26 (R26_PREREG.md): alarm na poziomie kampanii przy rownym nakladzie analityka.

Uzycie (z code/):
  python experiments/exp_r26.py syn  --regime default|1|2|3|999 --runs 0-39
  python experiments/exp_r26.py snap --dataset college --rezym blast_det --runs 200-219
Wyniki: results/r26_parts/ (istniejace pliki sa pomijane).
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r26_parts"
BUDGETS = (1, 5, 10)
# (nazwa wariantu, baza, q, okno); pierwszy = glowny, reszta opisowe lub kontrole
VARIANTS = [
    ("main", "all", 0.05, 4),
    ("ctrl_time", "time", 0.05, 4),
    ("ctrl_random", "random", 0.05, 4),
    ("base_volume", "volume", 0.05, 4),
    ("q2", "all", 0.02, 4),
    ("q10", "all", 0.10, 4),
    ("win2", "all", 0.05, 2),
    ("win8", "all", 0.05, 8),
]


def cases(senders, receivers, buckets, z, q, window, rng):
    """Spojne skladowe kandydatow (top q wg z) w rozlacznych oknach; laczy wspolne konto."""
    n = len(z)
    k = max(1, math.ceil(q * n))
    order = np.lexsort((rng.random(n), -z))[:k]
    parent: dict = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in order:
        w = buckets[i] // window
        parent[find((w, senders[i]))] = find((w, receivers[i]))
    groups: dict = {}
    for i in order:
        groups.setdefault(find((buckets[i] // window, senders[i])), []).append(int(i))
    return list(groups.values())


def evaluate(units, scores, label, cid, budget):
    """units: listy indeksow zdarzen; budzet = b/1000 legalnych WIADOMOSCI pokazanych analitykowi.
    Zwraca (odsetek wykrytych kampanii, udzial atakow w przyjetych wiadomosciach)."""
    n_legit = int((label == 0).sum())
    left = budget / 1000.0 * n_legit
    camps = sorted(set(cid[label == 1].tolist()))
    if not camps or not units:
        return (0.0 if camps else np.nan), np.nan
    miss = {c: 1.0 for c in camps}
    att_shown = shown = 0.0
    order = sorted(range(len(units)), key=lambda u: -scores[u])
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and scores[order[j]] == scores[order[i]]:
            j += 1
        tie = [units[order[t]] for t in range(i, j)]
        cost = sum(int((label[u] == 0).sum()) for u in tie)
        p = 1.0 if cost <= left + 1e-12 else max(0.0, left / cost)
        hit = set()
        for u in tie:
            hit |= {cid[e] for e in u if label[e] == 1}
            att_shown += p * sum(label[e] == 1 for e in u)
            shown += p * len(u)
        for c in hit:
            miss[c] *= 1.0 - p
        if p < 1.0:
            break
        left -= cost
        i = j
    return float(np.mean([1.0 - miss[c] for c in camps])), float(att_shown / shown) if shown else np.nan


def score_rows(meta, s, r, b, label, cid, bases, extra, variants=VARIANTS):
    rows = []
    for name, base, q, window in variants:
        z = bases[base]
        rng = np.random.default_rng(extra["run"] + 26000)
        groups = cases(s, r, b, z, q, window, rng)
        units = {
            "B0": ([[i] for i in range(len(z))], z),
            "B1": (groups, [float(max(z[i] for i in g)) for g in groups]),
            "P": (groups, [float(sum(max(0.0, z[i]) for i in g)) for g in groups]),
        }
        sizes = [len(g) for g in groups]
        for method, (u, sc) in units.items():
            for budget in BUDGETS:
                share, prec = evaluate(u, sc, label, cid, budget)
                rows.append(dict(**meta, variant=name, method=method, budget=budget, share=round(share, 5),
                                 attack_share_shown=round(prec, 4) if prec == prec else "",
                                 n_cases=len(groups), median_case=float(np.median(sizes)), max_case=max(sizes),
                                 campaigns=len(set(cid[label == 1].tolist())), n_legit=int((label == 0).sum())))
    return rows


def fit_z(Xtr, ytr, Xte):
    m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(Xtr, ytr)
    p = np.clip(m.predict_proba(Xte)[:, 1], 1e-6, 1 - 1e-6)
    prev = float(ytr.mean())
    return np.log(p / (1 - p)) - math.log(prev / (1 - prev))


def bases_from(train, test, run):
    """train/test: dict z macierzami 'all', 'volume', 'time' i etykietami 'y'."""
    out = {k: fit_z(train[k], train["y"], test[k]) for k in ("all", "volume", "time")}
    out["random"] = np.random.default_rng(run + 26026).standard_normal(len(test["y"]))
    return out


# ---------------- graf studyjny ----------------
def _syn(regime, seed):
    import exp_r15 as E
    from exp_cascade_sweep import _compa_window_features

    mode, reg = ("cascade", "default") if regime == "default" else ("stealth", regime)
    _twins, nbr, events, cids = E._simulate(mode, reg, seed)
    recv_b, sent_b = E.EC._index_traffic(events)
    _X1, Xc, y = E._features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    compa = E._compa_features(events)
    vol = np.hstack([compa, _compa_window_features(events, W=2)])
    wk = np.array([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
    idx = np.where(wk)[0]
    return dict(
        all=np.hstack([vol, np.asarray(Xc, np.float32)])[idx],
        volume=vol[idx],
        time=np.array([[events[i][2]] for i in idx], np.float32),
        y=np.asarray(y, np.float32)[idx],
        s=[events[i][0] for i in idx],
        r=[events[i][1] for i in idx],
        b=np.array([events[i][2] for i in idx]),
        cid=np.array([cids[i] if events[i][3] == 1 else -1 for i in idx]),
    )


def run_syn(regime, i):
    train, test = _syn(regime, 300 + i), _syn(regime, 200 + i)
    meta = dict(data="study", rezym=regime, run=200 + i)
    return score_rows(meta, test["s"], test["r"], test["b"], test["y"], test["cid"],
                      bases_from(train, test, 200 + i), meta)


# ---------------- SNAP ----------------
def run_snap(dataset, rezym, seed):
    import exp_r24_real as R
    from exp_cascade_sweep import _compa_window_features

    casc = R.attacks_with_cid(dataset, rezym, seed)
    stream, cids, eval_pos, _rng = R.build(dataset, rezym, seed, "random", casc)
    nbr, n_buckets = R.load(dataset)[0], R.load(dataset)[2]
    pos = sorted(eval_pos)
    _X1, Xc = R.FULL._features_full(stream, eval_pos, nbr)
    compa = R.FULL._compa_features_full(stream, eval_pos)
    vol = np.hstack([compa, _compa_window_features(stream, W=2)[pos]])
    y = np.array([stream[i][3] for i in pos], np.float32)
    b = np.array([stream[i][2] for i in pos])
    cid = np.array([cids[i] if cids[i] is not None else "" for i in pos])
    mid = n_buckets / 2
    start = {}
    for k in range(len(pos)):
        if y[k] == 1:
            start[cid[k]] = min(start.get(cid[k], 10**12), b[k])
    first = np.array([start.get(c, -1) for c in cid])
    tr = (b < mid) & ((y == 0) | (first < mid))
    te = (b >= mid) & ((y == 0) | (first >= mid))
    assert not (set(cid[tr & (y == 1)]) & set(cid[te & (y == 1)])), "R26: wspolne kampanie"
    X = dict(all=np.hstack([vol, Xc]), volume=vol, time=b.astype(np.float32).reshape(-1, 1))
    if y[tr].sum() == 0 or y[te].sum() == 0:
        return [dict(data=dataset, rezym=rezym, run=seed, variant="main", method="P", budget=1, share=np.nan)]
    train = {**{k: v[tr] for k, v in X.items()}, "y": y[tr]}
    test = {**{k: v[te] for k, v in X.items()}, "y": y[te]}
    ix = np.where(te)[0]
    meta = dict(data=dataset, rezym=rezym, run=seed)
    return score_rows(meta, [stream[pos[k]][0] for k in ix], [stream[pos[k]][1] for k in ix], b[te], y[te], cid[te],
                      bases_from(train, test, seed), meta)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["syn", "snap"])
    ap.add_argument("--regime", default="default")
    ap.add_argument("--dataset", default="college")
    ap.add_argument("--rezym", default="blast_det")
    ap.add_argument("--runs", default="0")
    a = ap.parse_args()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    lo, _, hi = a.runs.partition("-")
    for i in range(int(lo), int(hi or lo) + 1):
        tag = f"syn_{a.regime}" if a.kind == "syn" else f"snap_{a.dataset}_{a.rezym}"
        out = PARTS / f"{tag}_run{i}.csv"
        if out.exists():
            continue
        t0 = time.time()
        rows = run_syn(a.regime, i) if a.kind == "syn" else run_snap(a.dataset, a.rezym, i)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        pd.DataFrame(rows).to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r26:{tag}] run={i} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
