"""R29 (R29_PREREG.md, zaakceptowana 2438e73): kolejnosc emp (emp2), wariant 1-hop, progi alarmow 2x2.

Bloki (z code/):
  a   --arg <det|emp2> --arg <K>              graf studyjny, tlo 60
  dly --arg <d 1|3> --arg <K 2|3>             opoznienie (tablicowe)
  c   --arg <default|1|2|3|999>               wyniki per zdarzenie, wejscia kumulacyjne i okienkowe
Kolejka: python experiments/exp_r29.py all
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r29_parts"
LOGS = CODE / "results" / "r29_logs"
WIN = 28  # kubelkow

import exp_r27 as R27  # noqa: E402
import exp_r28 as R28  # noqa: E402


def variants(Xc):
    """kolumny Xc: 0-3 1-hop, 4 burst, 5 swiezosc, 6 propagacja."""
    return {"hop1": Xc[:, :4], "hop1_fresh": Xc[:, [0, 1, 2, 3, 5]], "tab_ctx": Xc}


def run_a(timing, K, seed):
    E, gen = R28.study_gen()
    from eval_split import history_mask

    twins, nbr, events, cids, diag = gen(seed, K, timing, 60)
    recv_b, sent_b, X1, Xc, y = R27._features(E, events, nbr, seed)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    idx = {t: i for i, t in enumerate(twins)}
    hist = history_mask(events, weeks=E.WEEKS, t_week=E.T_BUCKETS)
    sets = R28._tab_sets(E, events, Xc)
    sets.update(variants(Xc))
    rows = []
    for split, (tr, te) in R27._splits(E, events, casc, seed, ("victim", "joint")).items():
        sc = {d: R27._lgbm(X, y, tr, te) for d, X in sets.items()}
        sc["gnn_temporal"] = E._gnn_scores(seed, X1, None, events, nbr, idx, len(twins), recv_b, sent_b, tr, hist,
                                           epochs=E.ST.EPOCHS)[te]
        for d, s in sc.items():
            rows.append(dict(timing=timing, K=K, seed=seed, split=split, detector=d, **R27._metrics(y[te], s),
                             att_test=int(y[te].sum()), n_attack=diag["n_attack"], n_dropped=diag["n_dropped"],
                             same_bucket_share=round(diag["same_bucket_share"], 4)))
    return pd.DataFrame(rows)


def run_dly(d, K, seed):
    E, gen = R28.study_gen()
    timing = "det" if d == 1 else f"det_d{d}"
    twins, nbr, events, cids, diag = gen(seed, K, timing, 60)
    _rb, _sb, _X1, Xc, y = R27._features(E, events, nbr, seed)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    t = np.array([[e[2]] for e in events], np.float32)
    sets = {"time_only": t, **{f"{k}_t": np.hstack([v, t]) for k, v in variants(Xc).items()}}
    rows = []
    for split, (tr, te) in R27._splits(E, events, casc, seed, ("victim", "joint")).items():
        for name, X in sets.items():
            rows.append(dict(d=d, K=K, seed=seed, split=split, detector=name,
                             **R27._metrics(y[te], R27._lgbm(X, y, tr, te)), att_test=int(y[te].sum()),
                             n_attack=diag["n_attack"]))
    return pd.DataFrame(rows)


# ---------------- liczniki okienkowe ----------------
def _ordered(events):
    return sorted(range(len(events)), key=lambda i: (events[i][2], i))


def compa_windowed(events):
    """Jak _compa_features, ale liczba wiadomosci do odbiorcy i laczna liczba wysylek tylko z kubelkow
    [b-WIN+1, b] (wczesniejsze zdarzenia)."""
    X = np.zeros((len(events), 3), np.float32)
    pair: dict = defaultdict(deque)
    tot: dict = defaultdict(deque)
    same: dict = defaultdict(int)
    for i in _ordered(events):
        s, v, b = events[i][:3]
        for dq in (pair[(s, v)], tot[s]):
            while dq and dq[0] <= b - WIN:
                dq.popleft()
        X[i] = (1.0 / (1.0 + len(pair[(s, v)])), 1.0 / (1.0 + same[(s, b)]), len(tot[s]))
        pair[(s, v)].append(b)
        tot[s].append(b)
        same[(s, b)] += 1
    return X


def counts_windowed(events, hist):
    """Cztery liczniki GNN z okna WIN kubelkow; standaryzacja wylacznie na tygodniach historii."""
    out: dict = defaultdict(deque)
    inn: dict = defaultdict(deque)
    X = np.zeros((len(events), 4), np.float32)
    for i in _ordered(events):
        s, v, b = events[i][:3]
        qs = (out[s], inn[s], out[v], inn[v])
        for dq in qs:
            while dq and dq[0] <= b - WIN:
                dq.popleft()
        X[i] = [len(dq) for dq in qs]
        out[s].append(b)
        inn[v].append(b)
    X = np.log1p(X)
    return (X - X[hist].mean(0)) / np.maximum(X[hist].std(0), 1e-6)


def run_c(regime, i):
    E, gen = R28.study_gen()
    mode = "cascade" if regime == "default" else "stealth"
    epochs = 200 if mode == "cascade" else 100
    packs = []
    for seed in (900 + i, 800 + i):  # trening, test
        if mode == "cascade":
            twins, nbr, events, cids = E._simulate("cascade", "default", seed)
        else:
            twins, nbr, events, cids, _d = gen(seed, int(regime), "emp2", 60)
        recv_b, sent_b, X1, Xc, y = R27._features(E, events, nbr, seed)
        idx = {t: j for j, t in enumerate(twins)}
        wk = np.array([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
        Xn = E.EC._node_features(events, nbr, idx, len(twins), recv_b, sent_b, tr=np.ones(len(events), bool))
        Xn = torch.tensor(np.asarray(Xn, np.float32))
        Xn[:, 1:] = 0.0
        X1a = np.array(X1, np.float32)
        ef = {"cum": np.hstack([X1a, R27.running_counts(events)]), "win": np.hstack([X1a, counts_windowed(events, ~wk)])}
        packs.append(dict(
            events=events, y=y, wk=wk, Xc=Xc, compa_cum=E._compa_features(events), compa_win=compa_windowed(events),
            t=np.array([[e[2]] for e in events], np.float32), Xn=Xn,
            ef={k: torch.tensor(np.nan_to_num(v, nan=0.5), dtype=torch.float32) for k, v in ef.items()},
            pb=E.EC._event_batches_local(events, idx), n=len(twins),
            s=torch.tensor([idx[e[0]] for e in events]), v=torch.tensor([idx[e[1]] for e in events]),
            cid=np.array([c if e[3] == 1 else -1 for c, e in zip(cids, events)])))
    a, b = packs
    tr = a["wk"]
    out = {}
    for name, key in (("compa_cum", "compa_cum"), ("compa_win", "compa_win"), ("ctx", "Xc"), ("time_only", "t")):
        m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(a[key][tr], a["y"][tr])
        out[name] = m.predict_proba(b[key])[:, 1]
    for v in ("cum", "win"):
        torch.manual_seed(800 + i)
        model = E.EC.TemporalGNN(a["Xn"].shape[1], a["ef"][v].shape[1])
        opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
        lf, yt, tr_t = nn.BCEWithLogitsLoss(), torch.tensor(a["y"]), torch.tensor(tr)
        for _ in range(epochs):
            model.train()
            opt.zero_grad()
            lf(model(a["Xn"], a["pb"], a["n"], a["ef"][v], a["s"], a["v"])[tr_t], yt[tr_t]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            out[f"gnn_{v}"] = torch.sigmoid(model(b["Xn"], b["pb"], b["n"], b["ef"][v], b["s"], b["v"])).numpy()
    ev = b["events"]
    return pd.DataFrame({"regime": regime, "run": 800 + i, "label": b["y"], "cascade_id": b["cid"],
                         "bucket": [e[2] for e in ev], "week_attack": b["wk"], **out})


# ---------------- kolejka ----------------
def jobs():
    a = [["a", "--arg", t, "--arg", k, "--seeds", "200-219"] for t in ("det", "emp2") for k in ("1", "2", "3", "5", "999")]
    d = [["dly", "--arg", d, "--arg", k, "--seeds", "200-219"] for d in ("1", "3") for k in ("2", "3")]
    c = [["c", "--arg", r, "--seeds", "0-39"] for r in ("default", "1", "2", "3", "999")]
    return d + a + c


def run_all():
    LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1")

    def one(j):
        name = "_".join(x for x in j if not x.startswith("--"))
        with (LOGS / f"{name}.log").open("a") as f:
            rc = subprocess.call([sys.executable, __file__, *j], cwd=CODE, env=env, stdout=f, stderr=subprocess.STDOUT)
        print(f"[r29] {'FAIL rc=%d' % rc if rc else 'ok'} {name}", flush=True)
        return rc

    with ThreadPoolExecutor(6) as ex:
        failed = sum(1 for rc in ex.map(one, jobs()) if rc)
    print(f"[r29] GOTOWE, nieudanych zadan: {failed}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block", choices=["a", "dly", "c", "all"])
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--seeds", default="200")
    a = ap.parse_args()
    if a.block == "all":
        return run_all()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    torch.set_num_threads(1)
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        tag = "_".join([a.block, *a.arg])
        out = PARTS / f"{tag}_seed{seed}.{'parquet' if a.block == 'c' else 'csv'}"
        if out.exists():
            continue
        t0 = time.time()
        if a.block == "a":
            df = run_a(a.arg[0], int(a.arg[1]), seed)
        elif a.block == "dly":
            df = run_dly(int(a.arg[0]), int(a.arg[1]), seed)
        else:
            df = run_c(a.arg[0], seed)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        df.to_parquet(tmp, index=False) if a.block == "c" else df.to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r29:{tag}] seed={seed} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
