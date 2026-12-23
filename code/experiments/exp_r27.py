"""R27 (R27_PREREG.md, zaakceptowana f1acb17): przebiegi naprawcze. Istniejace harnessy bez zmian na dysku;
poprawki nakladane w pamieci tego procesu.

Bloki (z code/): tab/gnn/fus (realne grafy), cb (szum, fan-out), hier/stealth/org/fsyn (graf studyjny, GNN),
inc (alarmy na pelnych kampaniach), dens (gestosc tla). Uzycie: python experiments/exp_r27.py <blok> --arg ... --seeds a-b
"""

from __future__ import annotations

import argparse
import inspect
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r27_parts"


# ---------------- P2: liczniki przyczynowe zamiast stopni z treningu ----------------
def running_counts(events):
    """Dla kazdego zdarzenia: log1p liczby wczesniejszych wysylek/odbiorow nadawcy i odbiorcy (porzadek:
    kubelek, pozycja w strumieniu). Bez etykiet; identyczne przy kazdym podziale."""
    out = defaultdict(int)
    inn = defaultdict(int)
    X = np.zeros((len(events), 4), np.float32)
    for i in sorted(range(len(events)), key=lambda i: (events[i][2], i)):
        s, v = events[i][0], events[i][1]
        X[i] = (out[s], inn[s], out[v], inn[v])
        out[s] += 1
        inn[v] += 1
    X = np.log1p(X)
    return (X - X.mean(0)) / np.maximum(X.std(0), 1e-6)


def _zero_stream_degrees(fn):
    def wrapped(*a, **k):
        X = fn(*a, **k)
        X[:, 1:] = 0.0
        return X

    return wrapped


# ---------------- P3: start kaskad niezalezny od K powyzej 5 ----------------
_DONE: dict = {}  # poprawki nakladane raz na proces


def patched_stealth(ST):
    src = inspect.getsource(ST._simulate_stealth)
    src, k = re.subn(r"T_BUCKETS - MAX_HOPS - K\)", "T_BUCKETS - MAX_HOPS - min(K, 5))", src)
    assert k == 1
    ns = dict(vars(ST))
    exec(compile("from __future__ import annotations\n" + src, "<r27 stealth>", "exec"), ns)
    fn = ns["_simulate_stealth"]
    assert fn(0, 3, "det") == ST._simulate_stealth(0, 3, "det"), "R27: K<=5 musi byc bez zmian"
    return fn


def _lgbm(X, y, tr, te):
    m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(X[tr], y[tr])
    return m.predict_proba(X[te])[:, 1]


def _metrics(y, s):
    import exp_r24_real as R

    a, b, c = R._metrics(y, s)
    return dict(auc=round(a, 4), sens=round(b, 4), sens_exp=round(c, 4))


# ================= realne grafy =================
def real_patch():
    import exp_r24_real as R

    if "real" in _DONE:
        return R
    _DONE["real"] = True

    class FixedGNN(R.GNN):
        def __init__(self, stream, pos, nbr, seed):
            super().__init__(stream, pos, nbr, seed)
            seen: dict = defaultdict(set)
            by_b = defaultdict(list)
            for i, e in enumerate(stream):
                by_b[e[2]].append(i)
            hop = np.zeros((len(stream), 3), np.float32)
            for b in sorted(by_b):  # kontakty tylko z wczesniejszych kubelkow
                for i in by_b[b]:
                    s, v = stream[i][0], stream[i][1]
                    cs = seen.get(v)
                    hop[i] = (1.0 if cs and s in cs else 0.0, len(cs) if cs else 0, len(seen.get(s, ())))
                for i in by_b[b]:
                    s, v = stream[i][0], stream[i][1]
                    seen[s].add(v)
                    seen[v].add(s)
            self.ef = torch.tensor(np.hstack([hop, running_counts(stream)]), dtype=torch.float32)

    R.GNN = FixedGNN
    R._node_features = lambda stream, nbr, idx, n, rb, sb, tr=None: torch.zeros(n, 3)
    return R


# ================= cascadebench =================
def cb_run(kind, seed):
    import exp_cb_stealth as CB
    import exp_r25 as R25
    from cascadebench import features as F

    class FixedTGN(CB._TemporalGNNNR):
        def _tensors(self, sc, seed, tr=None):
            g, n, Xn, s_idx, v_idx, ef, y = super()._tensors(sc, seed, tr)
            Xn = Xn.clone()
            Xn[:, 1:] = 0.0
            ef = torch.cat([ef, torch.tensor(running_counts(sc.events))], dim=1)
            return g, n, Xn, s_idx, v_idx, ef, y

    assert F is not None
    if "cb" not in _DONE:
        _DONE["cb"] = True
        CB.PANEL[CB.PANEL.index(CB._TemporalGNNNR)] = FixedTGN
    return R25.block_b(seed) if kind == "noise" else R25.block_c(seed)


# ================= graf studyjny =================
def study():
    import exp_r15 as E  # ustawia R9_WEEKS=3
    import exp_r14 as E14

    if "study" in _DONE:
        return E
    _DONE["study"] = True
    E14._node_features = _zero_stream_degrees(E14._node_features)
    orig = E._gnn_scores

    def gnn(seed, X1, Xc_opt, events, *a, **k):
        X = np.hstack([np.array(X1, np.float32), running_counts(events)])
        return orig(seed, X, Xc_opt, events, *a, **k)

    E._gnn_scores = gnn
    E.ST._simulate_stealth = patched_stealth(E.ST)
    return E


def _features(E, events, nbr, seed):
    recv_b, sent_b = E.EC._index_traffic(events)
    X1, Xc, y = E._features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    return recv_b, sent_b, X1, np.asarray(Xc, np.float32), np.asarray(y, np.float32)


def _splits(E, events, cids, seed, names):
    from eval_split import split_events

    out = {}
    for s in names:
        out[s] = split_events(events, seed, split=s, weeks=E.WEEKS, t_week=E.T_BUCKETS, cids=cids)
    return out


def run_hier(seed):
    """Tab. hierarchii: GNN temporalny (120 epok) i statyczny (200), trzy podzialy."""
    E = study()
    from eval_split import history_mask

    EC = E.EC
    twins, nbr, events, cids = E._simulate("cascade", "default", seed)
    recv_b, sent_b, X1, Xc, y = _features(E, events, nbr, seed)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    idx = {t: i for i, t in enumerate(twins)}
    n = len(twins)
    hist = history_mask(events, weeks=E.WEEKS, t_week=E.T_BUCKETS)
    X1t = np.nan_to_num(np.hstack([np.array(X1, np.float32), running_counts(events)]), nan=0.5)
    ef = torch.tensor(X1t, dtype=torch.float32)
    s_idx = torch.tensor([idx[e[0]] for e in events])
    v_idx = torch.tensor([idx[e[1]] for e in events])
    A = EC._norm_adj(nbr, idx, n)
    rows = []
    for split, (tr, te) in _splits(E, events, casc, seed, ("victim", "cascade", "joint")).items():
        s = E._gnn_scores(seed, X1, None, events, nbr, idx, n, recv_b, sent_b, tr, hist, epochs=120)[te]
        rows.append(dict(seed=seed, split=split, detector="gnn_temporal", **_metrics(y[te], s)))
        torch.manual_seed(seed)
        Xn = EC._node_features(events, nbr, idx, n, recv_b, sent_b, tr=tr | hist)
        Xn[:, 1:] = 0.0
        m = EC.CascadeGNN(Xn.shape[1], ef.shape[1])
        opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4)
        lf, yt, tr_t = nn.BCEWithLogitsLoss(), torch.tensor(y), torch.tensor(tr)
        for _ in range(200):
            m.train()
            opt.zero_grad()
            lf(m(A, Xn, s_idx, v_idx, ef)[tr_t], yt[tr_t]).backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            s = torch.sigmoid(m(A, Xn, s_idx, v_idx, ef))[torch.tensor(te)].numpy()
        rows.append(dict(seed=seed, split=split, detector="gnn_static", **_metrics(y[te], s)))
    return pd.DataFrame(rows)


def run_stealth(timing, K, seed):
    """GNN przy det/emp, victim i joint; dla K=999 takze detektory tablicowe (nowy start kaskad)."""
    E = study()
    from eval_split import history_mask
    from exp_cascade_sweep import _compa_features, _compa_window_features

    twins, nbr, events, cids = E.ST._simulate_stealth(seed, K, timing, return_cids=True)
    recv_b, sent_b, X1, Xc, y = _features(E, events, nbr, seed)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    idx = {t: i for i, t in enumerate(twins)}
    hist = history_mask(events, weeks=E.WEEKS, t_week=E.T_BUCKETS)
    rows = []
    for split, (tr, te) in _splits(E, events, casc, seed, ("victim", "joint")).items():
        sc = {"gnn_temporal": E._gnn_scores(seed, X1, None, events, nbr, idx, len(twins), recv_b, sent_b, tr,
                                            hist, epochs=E.ST.EPOCHS)[te]}
        if K == 999:
            compa = _compa_features(events)
            sc["compa"] = _lgbm(compa, y, tr, te)
            sc["compa_w"] = _lgbm(np.hstack([compa, _compa_window_features(events, W=2)]), y, tr, te)
            sc["tab_ctx"] = _lgbm(Xc, y, tr, te)
            sc["time_only"] = _lgbm(np.array([[e[2]] for e in events], np.float32), y, tr, te)
        for d, s in sc.items():
            rows.append(dict(timing=timing, K=K, seed=seed, split=split, detector=d, **_metrics(y[te], s),
                             att_test=int(y[te].sum())))
    return pd.DataFrame(rows)


def run_org(scale, seed):
    """Jak R25 blok D, ale GNN bez stopni z treningu i z licznikami przyczynowymi."""
    argv = list(sys.argv)
    sys.argv = ["exp_cascade", "org"] + ([f"scaleN={scale}"] if scale else [])
    os.environ["R9_WEEKS"] = "3"
    import exp_cascade as EC
    import exp_r25 as R25

    sys.argv = argv
    assert EC.WEEKS == 3
    if "org" in _DONE:
        return R25.block_d(scale, seed)
    _DONE["org"] = True
    orig_nf, orig_tgn = EC._node_features, EC.TemporalGNN
    EC._node_features = _zero_stream_degrees(orig_nf)
    captured = {}
    orig_sim = EC._simulate

    def sim(s, return_cids=False):
        r = orig_sim(s, return_cids=return_cids)
        captured["rc"] = torch.tensor(running_counts(r[2]))
        return r

    class WithCounts(orig_tgn):
        def __init__(self, node_dim, edge_dim):
            super().__init__(node_dim, edge_dim + 4)

        def forward(self, Xn, batches, n, edge_feat, s_all, v_all):
            return super().forward(Xn, batches, n, torch.cat([edge_feat, captured["rc"]], dim=1), s_all, v_all)

    EC._simulate, EC.TemporalGNN = sim, WithCounts
    sys.argv = argv
    R25.os.environ["R9_WEEKS"] = "3"
    return R25.block_d(scale, seed)


def run_fsyn(mode, regime, seed):
    study()
    import exp_r24_fusion_syn as F

    return pd.DataFrame(F.run_seed(mode, regime, seed))


def run_inc(regime, i):
    """P4: trening na symulacji 300+i, test na pelnych kampaniach symulacji 200+i; wyniki per zdarzenie."""
    E = study()

    mode, reg = ("cascade", "default") if regime == "default" else ("stealth", regime)
    epochs = 200 if mode == "cascade" else 100
    packs = []
    for seed in (300 + i, 200 + i):
        twins, nbr, events, cids = E._simulate(mode, reg, seed)
        recv_b, sent_b, X1, Xc, y = _features(E, events, nbr, seed)
        idx = {t: j for j, t in enumerate(twins)}
        wk = np.array([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
        Xn = E.EC._node_features(events, nbr, idx, len(twins), recv_b, sent_b, tr=np.ones(len(events), bool))
        Xn = torch.tensor(np.asarray(Xn, np.float32))
        Xn[:, 1:] = 0.0
        ef = np.nan_to_num(np.hstack([np.array(X1, np.float32), running_counts(events)]), nan=0.5)
        packs.append(dict(
            y=y, wk=wk, Xc=Xc, compa=E._compa_features(events),
            t=np.array([[e[2]] for e in events], np.float32), Xn=Xn, ef=torch.tensor(ef, dtype=torch.float32),
            pb=E.EC._event_batches_local(events, idx), n=len(twins),
            s=torch.tensor([idx[e[0]] for e in events]), v=torch.tensor([idx[e[1]] for e in events]),
            cid=np.array([c if e[3] == 1 else -1 for c, e in zip(cids, events)]),
            b=np.array([e[2] for e in events])))
    a, b = packs
    tr, te = a["wk"], b["wk"]
    out = {}
    for name, key in (("compa", "compa"), ("ctx", "Xc"), ("time_only", "t")):
        m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(a[key][tr], a["y"][tr])
        out[name] = m.predict_proba(b[key][te])[:, 1]
    torch.manual_seed(200 + i)
    model = E.EC.TemporalGNN(a["Xn"].shape[1], a["ef"].shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
    lf, yt, tr_t = nn.BCEWithLogitsLoss(), torch.tensor(a["y"]), torch.tensor(tr)
    for _ in range(epochs):
        model.train()
        opt.zero_grad()
        lf(model(a["Xn"], a["pb"], a["n"], a["ef"], a["s"], a["v"])[tr_t], yt[tr_t]).backward()
        opt.step()
    model.eval()
    with torch.no_grad():
        out["gnn"] = torch.sigmoid(model(b["Xn"], b["pb"], b["n"], b["ef"], b["s"], b["v"]))[torch.tensor(te)].numpy()
    d = pd.DataFrame({"regime": regime, "run": 200 + i, "label": b["y"][te], "cascade_id": b["cid"][te],
                      "bucket": b["b"][te], **out})
    d["rank_mean"] = sum(d[k].rank(pct=True) for k in ("compa", "ctx", "gnn")) / 3
    return d


def run_dens(K, seed):
    """P5: tlo 3x i 30x objetosci ataku (R18), det, victim i joint, detektory tablicowe."""
    E = study()
    import exp_r18_stealth as R18
    from exp_cascade_sweep import _compa_features

    rows = []
    for bg in ("ratio:3", "ratio:30"):
        sim = R18.simulate(seed, K, "det", bg, return_cids=True)
        twins, nbr, events, cids = sim[:4]
        _rb, _sb, _X1, Xc, y = _features(E, events, nbr, seed)
        casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
        for split, (tr, te) in _splits(E, events, casc, seed, ("victim", "joint")).items():
            for d, X in (("compa", _compa_features(events)), ("tab_ctx", Xc),
                         ("time_only", np.array([[e[2]] for e in events], np.float32))):
                rows.append(dict(K=K, bg=bg, seed=seed, split=split, detector=d, **_metrics(y[te], _lgbm(X, y, tr, te))))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--seeds", default="0")
    a = ap.parse_args()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    torch.set_num_threads(1)
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        tag = "_".join([a.block, *a.arg])
        out = PARTS / f"{tag}_seed{seed}.{'parquet' if a.block == 'inc' else 'csv'}"
        if out.exists():
            continue
        t0 = time.time()
        if a.block in ("tab", "gnn", "fus"):
            dataset, rezym = a.arg
            R = real_patch()
            df = pd.DataFrame(R.RUNNERS[a.block](dataset, rezym, seed))
        elif a.block == "cb":
            df = cb_run(a.arg[0], seed)
        elif a.block == "hier":
            df = run_hier(seed)
        elif a.block == "stealth":
            df = run_stealth(a.arg[0], int(a.arg[1]), seed)
        elif a.block == "org":
            df = run_org(int(a.arg[0]), seed)
        elif a.block == "fsyn":
            df = run_fsyn(a.arg[0], a.arg[1], seed)
        elif a.block == "inc":
            df = run_inc(a.arg[0], seed)
        elif a.block == "dens":
            df = run_dens(int(a.arg[0]), seed)
        else:
            raise ValueError(a.block)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        df.to_parquet(tmp, index=False) if a.block == "inc" else df.to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r27:{tag}] seed={seed} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
