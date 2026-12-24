"""R28 (R28_PREREG.md, zaakceptowana f63db0a): stale tlo, kolejnosc przyczynowa, prog z przeszlego ruchu.
Istniejace harnessy bez zmian na dysku; poprawki nakladane w pamieci procesu.

Bloki (z code/):
  a   --arg <tlo 60|20> --arg <det|emp> --arg <K>        graf studyjny, stale tlo
  dly --arg <d 1|3|6> --arg <K 2|3>                      opoznienie przekazania (tablicowe, tlo 60)
  tab --arg <dataset> --arg <rezym>                      grafy realne, kolejnosc przyczynowa
  gnn --arg <dataset> --arg <rezym>
  c   --arg <default|1|2|3|999>                          wyniki per zdarzenie dla progu z historii
"""

from __future__ import annotations

import argparse
import inspect
import os
import re
import sys
import time
import types
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r28_parts"

import exp_r27 as R27  # noqa: E402

_STATE: dict = {}


def _lgbm(X, y, tr, te):
    return R27._lgbm(X, y, tr, te)


# ---------------- graf studyjny: generator ze stalym tlem ----------------
def study_gen():
    """exp_r18_stealth.simulate z (1) tlem o stalej liczbie wiadomosci na kubelek, jak w kaskadzie domyslnej,
    (2) startem kaskad jak w R27 (min(K, 5)). Harmonogramy bez zawijania: det -> det_nowrap, emp -> emp_g0."""
    E = R27.study()
    if "gen" in _STATE:
        return E, _STATE["gen"]
    import exp_r18_stealth as R18
    from exp_cascade import OFF_RHYTHM_FRAC, T_ABS, T_BUCKETS
    from graph.build_temporal_overlay import weekly_active

    level = {"pb": 60}

    def benign(rng, twins, nbr, n_bg, seed):  # n_bg ignorowane
        actives = {b: [] for b in range(T_BUCKETS)}
        inactive = {b: [] for b in range(T_BUCKETS)}
        for t in twins:
            act = weekly_active(t, T_BUCKETS, seed)
            for slot in range(T_BUCKETS):
                (actives if slot in act else inactive)[slot].append(t)
        out = []
        for bucket in range(T_ABS):
            slot = bucket % T_BUCKETS
            for _ in range(level["pb"]):
                pool = actives[slot] if rng.random() >= OFF_RHYTHM_FRAC else inactive[slot]
                if not pool:
                    continue
                s = pool[int(rng.integers(len(pool)))]
                cs = sorted(nbr.get(s, ()))
                if not cs:
                    continue
                out.append((s, cs[int(rng.integers(len(cs)))], bucket, 0))
        return out

    src = inspect.getsource(R18.simulate)
    src, k = re.subn(r"T_BUCKETS - _span - K\)", "T_BUCKETS - _span - min(K, 5))", src)
    assert k == 1
    ns = dict(vars(R18))
    ns["_benign"] = benign
    exec(compile("from __future__ import annotations\n" + src, "<r28 simulate>", "exec"), ns)
    sim = ns["simulate"]

    def gen(seed, K, timing, per_bucket=60):
        level["pb"] = per_bucket
        name = {"det": "det_nowrap", "emp": "emp_g0"}.get(timing, timing)
        twins, nbr, events, cids = sim(seed, K, name, "ratio:3", return_cids=True)
        diag = dict(ns["DIAG"])
        assert diag["wrap_share"] == 0
        return twins, nbr, events, cids, diag

    _STATE["gen"] = gen
    return E, gen


def _tab_sets(E, events, Xc):
    from exp_cascade_sweep import _compa_features, _compa_window_features

    compa = _compa_features(events)
    return {
        "compa": compa,
        "compa_w": np.hstack([compa, _compa_window_features(events, W=2)]),
        "tab_ctx": Xc,
        "time_only": np.array([[e[2]] for e in events], np.float32),
    }


def run_a(level, timing, K, seed):
    E, gen = study_gen()
    from eval_split import history_mask

    twins, nbr, events, cids, diag = gen(seed, K, timing, level)
    recv_b, sent_b, X1, Xc, y = R27._features(E, events, nbr, seed)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    idx = {t: i for i, t in enumerate(twins)}
    hist = history_mask(events, weeks=E.WEEKS, t_week=E.T_BUCKETS)
    sets = _tab_sets(E, events, Xc)
    if level == 60 and timing == "det" and K <= 3:  # ablacja
        sets.update(ctx_nofresh=np.delete(Xc, [5], axis=1), ctx_nowave=np.delete(Xc, [4, 6], axis=1),
                    fresh_bit=Xc[:, [5]])
    rows = []
    for split, (tr, te) in R27._splits(E, events, casc, seed, ("victim", "joint")).items():
        sc = {d: _lgbm(X, y, tr, te) for d, X in sets.items()}
        sc["gnn_temporal"] = E._gnn_scores(seed, X1, None, events, nbr, idx, len(twins), recv_b, sent_b, tr, hist,
                                           epochs=E.ST.EPOCHS)[te]
        for d, s in sc.items():
            rows.append(dict(level=level, timing=timing, K=K, seed=seed, split=split, detector=d,
                             **R27._metrics(y[te], s), att_test=int(y[te].sum()), n_attack=diag["n_attack"],
                             n_dropped=diag["n_dropped"], n_benign=diag["n_benign"],
                             same_bucket_share=round(diag["same_bucket_share"], 4)))
    return pd.DataFrame(rows)


def run_dly(d, K, seed):
    E, gen = study_gen()
    timing = "det" if d == 1 else f"det_d{d}"
    rows = []
    for W in (2, 8):
        os.environ["R21_WINDOW"] = str(W)
        twins, nbr, events, cids, diag = gen(seed, K, timing, 60)
        _rb, _sb, _X1, Xc, y = R27._features(E, events, nbr, seed)
        casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
        sets = _tab_sets(E, events, Xc)
        t = sets["time_only"]
        inc = {"time_only": t, "tab_ctx_t": np.hstack([Xc, t]), "fresh_t": np.hstack([Xc[:, [5]], t]),
               "compa_w_t": np.hstack([sets["compa_w"], t])}
        for split, (tr, te) in R27._splits(E, events, casc, seed, ("victim", "joint")).items():
            for name, X in inc.items():
                rows.append(dict(d=d, W=W, K=K, seed=seed, split=split, detector=name,
                                 **R27._metrics(y[te], _lgbm(X, y, tr, te)), att_test=int(y[te].sum()),
                                 n_attack=diag["n_attack"], n_dropped=diag["n_dropped"]))
    os.environ.pop("R21_WINDOW", None)
    return pd.DataFrame(rows)


# ---------------- grafy realne: nosiciel skryty wysyla dopiero po otrzymaniu ----------------
def _causal_source(fn):
    src = inspect.getsource(fn)
    src, a = re.subn(r"gaps = \[0\] \+ \[1\] \* stealth_k", "gaps = [1] * stealth_k", src)
    src, b = re.subn(
        r"gaps = \[0\] \+ \[\n(\s+)pool\[int\(rng\.integers\(len\(pool\)\)\)\] for _ in range\(stealth_k\)\n(\s+)\]",
        r"gaps = [\n\1max(1, int(pool[int(rng.integers(len(pool)))])) for _ in range(stealth_k)\n\2]", src)
    assert a == 1 and b == 1, (fn.__name__, a, b)
    return src


def real_causal():
    R = R27.real_patch()
    if "real" in _STATE:
        return R
    _STATE["real"] = True
    patched: dict = {}
    for module, name in ((R.EN, "_events"), (R.SN, "_attacks")):
        src = _causal_source(getattr(module, name))
        ns = dict(vars(module))
        exec(compile("from __future__ import annotations\n" + src, f"<r28 {name}>", "exec"), ns)
        setattr(module, name, ns[name])
        patched[ns[name]] = src
    # R24._derive czyta zrodlo funkcji przez inspect -- funkcje z exec nie maja pliku
    R.inspect = types.SimpleNamespace(getsource=lambda f: patched.get(f) or inspect.getsource(f))
    return R


def check_causal(R, dataset, rezym, seed):
    """Zaden nosiciel inny niz pierwotny nie wysyla w kubelku <= kubelek pierwszej otrzymanej wiadomosci."""
    casc = R.attacks_with_cid(dataset, rezym, seed)
    got: dict = {}
    for u, v, b, _l, c in casc:
        got[(c, v)] = min(b, got.get((c, v), b))
    bad = sum(1 for u, v, b, _l, c in casc if u != c and (c, u) in got and b <= got[(c, u)])
    assert bad == 0, f"R28: {bad} wysylek przed otrzymaniem"
    return len(casc)


def run_tab(dataset, rezym, seed):
    R = real_causal()
    check_causal(R, dataset, rezym, seed)
    df = pd.DataFrame(R.run_tab(dataset, rezym, seed))
    # opisowo: sonda czasowa przy podziale joint
    from exp_injection_probe import _probe_features

    casc = R.attacks_with_cid(dataset, rezym, seed)
    stream, cids, pos_set, rng = R.build(dataset, rezym, seed, "random", casc)
    pos = sorted(pos_set)
    y = np.array([stream[i][3] for i in pos], np.float32)
    ev = [stream[i] for i in pos]
    X = _probe_features(ev, int(max(e[2] for e in ev)) + 1)
    tr, te = R.split(stream, cids, pos, rng, seed, "joint")
    auc, sens, sens_exp = R._metrics(y[te], R._fit(X, y, tr, te))
    extra = dict(dataset=dataset, rezym=rezym, seed=seed, order="random", variant="base", split="joint",
                 detector="probe_joint", auc=round(auc, 4), sens=round(sens, 4), sens_exp=round(sens_exp, 4))
    return pd.concat([df, pd.DataFrame([extra])], ignore_index=True)


def run_gnn(dataset, rezym, seed):
    R = real_causal()
    check_causal(R, dataset, rezym, seed)
    return pd.DataFrame(R.run_gnn(dataset, rezym, seed))


# ---------------- blok C: wyniki dla calego strumienia symulacji testowej ----------------
def run_c(regime, i):
    E, gen = study_gen()
    mode = "cascade" if regime == "default" else "stealth"
    epochs = 200 if mode == "cascade" else 100
    packs = []
    for seed in (700 + i, 600 + i):  # trening, test
        if mode == "cascade":
            twins, nbr, events, cids = E._simulate("cascade", "default", seed)
        else:
            twins, nbr, events, cids, _d = gen(seed, int(regime), "emp", 60)
        recv_b, sent_b, X1, Xc, y = R27._features(E, events, nbr, seed)
        idx = {t: j for j, t in enumerate(twins)}
        wk = np.array([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
        Xn = E.EC._node_features(events, nbr, idx, len(twins), recv_b, sent_b, tr=np.ones(len(events), bool))
        Xn = torch.tensor(np.asarray(Xn, np.float32))
        Xn[:, 1:] = 0.0
        ef = np.nan_to_num(np.hstack([np.array(X1, np.float32), R27.running_counts(events)]), nan=0.5)
        packs.append(dict(
            events=events, y=y, wk=wk, Xc=Xc, compa=E._compa_features(events),
            t=np.array([[e[2]] for e in events], np.float32), Xn=Xn, ef=torch.tensor(ef, dtype=torch.float32),
            pb=E.EC._event_batches_local(events, idx), n=len(twins),
            s=torch.tensor([idx[e[0]] for e in events]), v=torch.tensor([idx[e[1]] for e in events]),
            cid=np.array([c if e[3] == 1 else -1 for c, e in zip(cids, events)])))
    a, b = packs
    tr = a["wk"]
    everything = np.ones(len(b["y"]), bool)
    out = {}
    for name, key in (("compa", "compa"), ("ctx", "Xc"), ("time_only", "t")):
        m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(a[key][tr], a["y"][tr])
        out[name] = m.predict_proba(b[key][everything])[:, 1]
    torch.manual_seed(600 + i)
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
        out["gnn"] = torch.sigmoid(model(b["Xn"], b["pb"], b["n"], b["ef"], b["s"], b["v"])).numpy()
    ev = b["events"]
    order = np.empty(len(ev), int)
    order[sorted(range(len(ev)), key=lambda j: (ev[j][2], j))] = np.arange(len(ev))
    return pd.DataFrame({"regime": regime, "run": 600 + i, "label": b["y"], "cascade_id": b["cid"],
                         "week_attack": b["wk"], "order": order, "sender": [e[0] for e in ev],
                         "recipient": [e[1] for e in ev], **out})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block", choices=["a", "dly", "tab", "gnn", "c"])
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--seeds", default="100")
    a = ap.parse_args()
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
            df = run_a(int(a.arg[0]), a.arg[1], int(a.arg[2]), seed)
        elif a.block == "dly":
            df = run_dly(int(a.arg[0]), int(a.arg[1]), seed)
        elif a.block == "tab":
            df = run_tab(a.arg[0], a.arg[1], seed)
        elif a.block == "gnn":
            df = run_gnn(a.arg[0], a.arg[1], seed)
        else:
            df = run_c(a.arg[0], seed)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        df.to_parquet(tmp, index=False) if a.block == "c" else df.to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r28:{tag}] seed={seed} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
