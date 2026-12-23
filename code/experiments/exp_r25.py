"""R25 (R25_PREREG.md, zaakceptowana 64dccee + uzupelnienie 8205ec5): pozostale wyniki artykulu A przy joint.

Uzycie (z code/):
  python experiments/exp_r25.py A --regime default|1|2|3|999 --seeds 0-19   # alarmy na kampanie
  python experiments/exp_r25.py B --seeds 0-19                              # szum etykiet
  python experiments/exp_r25.py C --seeds 0-19                              # fan-out bez propagacji
  python experiments/exp_r25.py D --scale 0|240|1600 --seeds 0-9            # nowe organizacje
Wyniki: results/r25_parts/ (istniejace pliki sa pomijane). Istniejace harnessy bez zmian.
"""

from __future__ import annotations

import argparse
import inspect
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r25_parts"


def _write(path, df):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    if path.suffix == ".parquet":
        df.to_parquet(tmp, index=False)
    else:
        df.to_csv(tmp, index=False)
    tmp.rename(path)


def casc_split(cids, seed):
    """Zbior kaskad testowych (1/3), ten sam rng co R20."""
    casc = sorted({c for c in cids if c >= 0})
    rng = np.random.default_rng(seed + 20020)
    return set(np.array(casc)[rng.permutation(len(casc))[: max(1, len(casc) // 3)]].tolist())


def assert_disjoint(events, cids, tr, te):
    a = [i for i in np.where(te)[0] if events[i][3] == 1]
    b = [i for i in np.where(tr)[0] if events[i][3] == 1]
    assert not ({events[i][1] for i in a} & {events[i][1] for i in b}), "R25: ofiary"
    assert not ({cids[i] for i in a} & {cids[i] for i in b}), "R25: kaskady"


def time_only(events, y, tr, te):
    X = np.array([[float(e[2])] for e in events], np.float32)
    m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(X[tr], y[tr])
    return m.predict_proba(X[te])[:, 1]


def metrics(y, s):
    from exp_cascade_stealth import _recall_expected

    if y.sum() == 0 or (y == 0).sum() == 0:
        return dict(auc=np.nan, sens=np.nan, sens_exp=np.nan)
    from exp_cascade import _recall_at_fpr

    return dict(auc=round(float(roc_auc_score(y, s)), 4), sens=round(float(_recall_at_fpr(y, s)), 4),
                sens_exp=round(float(_recall_expected(y, s)), 4))


# ---------------- A: alarmy na kampanie (zapis wynikow per zdarzenie) ----------------
def block_a(regime, seed):
    import exp_r15 as E
    from eval_split import history_mask, split_events

    mode, reg = ("cascade", "default") if regime == "default" else ("stealth", regime)
    epochs = 200 if mode == "cascade" else 100
    twins, nbr, events, cids = E._simulate(mode, reg, seed)
    recv_b, sent_b = E.EC._index_traffic(events)
    X1, Xc, y = E._features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    Xco = E._compa_features(events)
    idx = {t: i for i, t in enumerate(twins)}
    ya = np.asarray(y, np.float32)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    hist = history_mask(events, weeks=E.WEEKS, t_week=E.T_BUCKETS)
    out = []
    for split in ("victim", "joint"):
        tr, te = split_events(events, seed, split=split, weeks=E.WEEKS, t_week=E.T_BUCKETS, cids=casc)
        if split == "joint":
            assert_disjoint(events, casc, tr, te)
        full = {
            "compa": E._lgbm_scores(Xco, tr, ya),
            "ctx": E._lgbm_scores(Xc, tr, ya),
            "gnn": E._gnn_scores(seed, X1, None, events, nbr, idx, len(twins), recv_b, sent_b, tr, hist,
                                 epochs=epochs),
        }
        tmask = tr | te
        st = np.full(len(events), np.nan)
        st[tmask] = time_only(events, ya, tr, tmask)
        cells = [("victim_week", tr | te), ("victim_test", te)] if split == "victim" else [("joint_test", te)]
        for cell, ev in cells:
            d = pd.DataFrame({"cell": cell, "seed": seed, "regime": regime, "label": ya[ev],
                              "cascade_id": np.asarray(casc)[ev], "bucket": np.array([e[2] for e in events])[ev],
                              "is_train": tr[ev], "time_only": st[ev], **{k: v[ev] for k, v in full.items()}})
            d["rank_mean"] = sum(pd.Series(d[k]).rank(pct=True) for k in ("compa", "ctx", "gnn")) / 3
            out.append(d)
    return pd.concat(out, ignore_index=True)


# ---------------- B, C: cascadebench ----------------
def _cascade_with_cid():
    import cascadebench.attack as A

    src = inspect.getsource(A.cascade)
    src, k = re.subn(r"events\.append\(\(u, v, bucket, 1\)\)", "events.append((u, v, bucket, 1, ci))", src)
    assert k == 1
    ns = dict(vars(A))
    exec(compile("from __future__ import annotations\n" + src, "<r25 cascade>", "exec"), ns)
    return ns["cascade"]


def scenario_cids(sc, seed, off_hours):
    """cids zgodne z sc.events: odtworzenie ataku i tasowania z build_scenario (timing det)."""
    from cascadebench.attack import benign_traffic

    assert sc.strategy.timing == "det"
    atk, _n = _cascade_with_cid()(sc.graph, sc.strategy, seed)
    ben = benign_traffic(sc.graph, 3 * max(1, len(atk)), seed, off_hours=off_hours)
    pairs = [(e[:4], e[4]) for e in atk] + [(e, -1) for e in ben]
    np.random.default_rng(seed + 13).shuffle(pairs)
    assert [p[0] for p in pairs] == list(sc.events), "R25: nie odtworzono scenariusza"
    return [p[1] for p in pairs]


def cb_splits(events, cids, seed):
    from cascadebench.evaluate import victim_split

    tr_v, te_v = victim_split(events, seed)
    te_c = casc_split(cids, seed)
    att = np.array([c >= 0 for c in cids])
    cte = np.array([c in te_c for c in cids])
    tr_j, te_j = tr_v & (~att | ~cte), te_v & (~att | cte)
    assert_disjoint(events, cids, tr_j, te_j)
    return {"victim": (tr_v, te_v), "joint": (tr_j, te_j)}


def cb_rows(sc, cids, seed, extra, noise=0.0):
    import exp_cb_stealth as CB
    from cascadebench.attack import Scenario

    y = np.array([e[3] for e in sc.events], np.float32)
    rows = []
    for split, (tr, te) in cb_splits(sc.events, cids, seed).items():
        used = sc
        if noise > 0:  # jak CB.label_noise: flip tylko w treningu
            flip = np.random.default_rng(1000 + seed).random(len(y)) < noise
            ev = list(sc.events)
            for i in np.where(tr & flip)[0]:
                s, v, b, lab = ev[i]
                ev[i] = (s, v, b, 1 - lab)
            used = Scenario(sc.graph, ev, sc.n_attacks, sc.infected_frac, sc.strategy)
        yte = y[te]
        for det in [d() for d in CB.PANEL]:
            rows.append(dict(**extra, seed=seed, split=split, detector=det.name,
                             **metrics(yte, det.fit_score(used, tr, te, seed)), att_test=int(yte.sum())))
        rows.append(dict(**extra, seed=seed, split=split, detector="time_only",
                         **metrics(yte, time_only(sc.events, y, tr, te)), att_test=int(yte.sum())))
    return rows


def block_b(seed):
    import exp_cb_stealth as CB

    g = CB.load("synthetic:600")
    sc = CB.build_scenario(g, CB._strat(3), seed, off_hours=CB.OFF_HOURS)
    cids = scenario_cids(sc, seed, CB.OFF_HOURS)
    rows = []
    for q in CB.NOISE_GRID:
        rows += cb_rows(sc, cids, seed, {"noise": q}, noise=q)
    return pd.DataFrame(rows)


def block_c(seed):
    import exp_cb_stealth as CB

    g = CB.load("synthetic:600")
    rows = []
    for F in (1, 2, 3, 5):
        strat = CB.CascadeStrategy(fanout=F, p_infect=0.0, spread=8)
        sc = CB.build_scenario(g, strat, seed, off_hours=CB.OFF_HOURS)
        rows += cb_rows(sc, scenario_cids(sc, seed, CB.OFF_HOURS), seed, {"fanout": F})
    return pd.DataFrame(rows)


# ---------------- D: nowe organizacje ----------------
def block_d(scale, seed):
    argv = list(sys.argv)
    sys.argv = ["exp_cascade", "org"] + ([f"scaleN={scale}"] if scale else [])
    os.environ["R9_WEEKS"] = "3"  # protokol trzech tygodni (jak R18-C i tab. indukcyjna)
    import exp_cascade as EC

    assert EC.WEEKS == 3
    from eval_split import history_mask, split_events
    from exp_cascade_sweep import _compa_features

    sys.argv = argv
    assert EC.SCALE_N == (scale or None)
    twins, nbr, events, cids = EC._simulate(seed, return_cids=True)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    recv_b, sent_b = EC._index_traffic(events)
    X1, Xc, y = EC._features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    ya = np.asarray(y, np.float32)
    idx = {t: i for i, t in enumerate(twins)}
    n = len(twins)
    tr0, te0 = split_events(events, seed, split="org", weeks=EC.WEEKS, t_week=EC.T_BUCKETS, twins=twins,
                            org_map=EC._org_map())
    hist = history_mask(events, weeks=EC.WEEKS, t_week=EC.T_BUCKETS)
    te_c = casc_split(casc, seed)
    att = np.array([c >= 0 for c in casc])
    cte = np.array([c in te_c for c in casc])
    batches = EC._event_batches_local(events, idx)
    X1_t = np.array(X1, np.float32)
    X1_t[:, 1] = np.nan_to_num(X1_t[:, 1], nan=0.5)
    ef = torch.tensor(X1_t)
    s_idx = torch.tensor([idx[e[0]] for e in events])
    v_idx = torch.tensor([idx[e[1]] for e in events])
    Xco = _compa_features(events)
    rows = []
    for split in ("org", "joint"):
        tr, te = (tr0, te0) if split == "org" else (tr0 & (~att | ~cte), te0 & (~att | cte))
        if split == "joint":
            assert_disjoint(events, casc, tr, te)
        scores = {}
        for name, X in (("tab_ctx", Xc), ("compa", Xco)):
            m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(X[tr], y[tr])
            scores[name] = m.predict_proba(X[te])[:, 1]
        scores["time_only"] = time_only(events, ya, tr, te)
        torch.manual_seed(seed)
        Xn = EC._node_features(events, nbr, idx, n, recv_b, sent_b, tr=tr | hist)
        model = EC.TemporalGNN(Xn.shape[1], ef.shape[1])
        opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
        lossf = nn.BCEWithLogitsLoss()
        yt, tr_t = torch.tensor(ya), torch.tensor(tr)
        for _ in range(120):
            model.train()
            opt.zero_grad()
            lossf(model(Xn, batches, n, ef, s_idx, v_idx)[tr_t], yt[tr_t]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            scores["gnn_temporal"] = torch.sigmoid(model(Xn, batches, n, ef, s_idx, v_idx))[
                torch.tensor(te)].numpy()
        for name, s in scores.items():
            rows.append(dict(scale=scale, seed=seed, split=split, detector=name, **metrics(ya[te], s),
                             att_test=int(ya[te].sum())))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block", choices=list("ABCD"))
    ap.add_argument("--regime", default="default")
    ap.add_argument("--scale", type=int, default=0)
    ap.add_argument("--seeds", default="0")
    a = ap.parse_args()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    torch.set_num_threads(1)
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        tag = {"A": f"A_{a.regime}", "B": "B", "C": "C", "D": f"D_{a.scale}"}[a.block]
        out = PARTS / f"{tag}_seed{seed}.{'parquet' if a.block == 'A' else 'csv'}"
        if out.exists():
            continue
        t0 = time.time()
        df = {"A": lambda: block_a(a.regime, seed), "B": lambda: block_b(seed), "C": lambda: block_c(seed),
              "D": lambda: block_d(a.scale, seed)}[a.block]()
        _write(out, df)
        print(f"[r25:{tag}] seed={seed} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
