"""R31 (R31_PREREG.md, zaakceptowana 29.12.2026). Istniejace harnessy bez zmian na dysku. Detektory tablicowe.

Bloki (z code/):
  a_syn  --arg <default|1|2|3|999> --arg <60|600>   bramka 3 z wolumetria okienkowa, graf studyjny
  a_real --arg <dataset> --arg <rezym>              to samo, graf realny
  b_real --arg <dataset> --arg <rezym|mass001|mass01|mimic>   bramki 1-2, proba negatywna dopasowana w czasie
  b_syn  --arg <det|emp2|rdet|remp2> --arg <K>      to samo, graf studyjny (r* = atak w rytmie)
  c      --arg <dataset> --arg <blast_det|stealthy_emp>   wabiki przed tygodniem pracy
  d      --arg <college|eu_temporal>                diagnostyka skryptu code/tool
Kolejka: python experiments/exp_r31.py all
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
sys.path.insert(0, str(CODE / "tool"))
PARTS = CODE / "results" / "r31_parts"
LOGS = CODE / "results" / "r31_logs"
WEEK = 28
K_NEG = 5

import exp_r27 as R27  # noqa: E402
import exp_r28 as R28  # noqa: E402
import exp_r29 as R29  # noqa: E402
import exp_r30 as X  # noqa: E402


def volume_windowed_burst(stream):
    """Wolumetria okienkowa: liczniki z 28 kubelkow + trzy cechy okna 2 kubelkow."""
    from exp_cascade_sweep import _compa_window_features

    return np.hstack([R29.compa_windowed(stream), _compa_window_features(stream, W=2)])


# ---------------- A ----------------
def run_a_syn(regime, level, i):
    E, gen = R28.study_gen()
    E.EC.BENIGN_PER_BUCKET = level
    packs = []
    for seed in (1500 + i, 1400 + i):  # trening, test
        if regime == "default":
            twins, nbr, events, cids = E._simulate("cascade", "default", seed)
        else:
            twins, nbr, events, cids, _d = gen(seed, int(regime), "emp2", level)
        _rb, _sb, _X1, Xc, y = R27._features(E, events, nbr, seed)
        bucket = np.array([e[2] for e in events])
        cv = R29.compa_windowed(events)
        packs.append(dict(X={"compa_wv": volume_windowed_burst(events), "compa": cv, "ctx": Xc},
                          y=np.asarray(y, int), bucket=bucket, wk=bucket // E.T_BUCKETS == E.WEEKS - 1,
                          cid=np.array([c if e[3] == 1 else -1 for c, e in zip(cids, events)])))
    a, b = packs
    n_bg = int(((b["y"] == 0) & b["wk"]).sum())
    assert n_bg > 0.8 * level * WEEK, (level, n_bg)
    sc = {d: X._model(a["X"][d][a["wk"]], a["y"][a["wk"]]).predict_proba(b["X"][d])[:, 1] for d in a["X"]}
    op = (E.WEEKS - 1) * E.T_BUCKETS
    return pd.DataFrame(X.gate3_rows(sc, b["bucket"], b["y"], b["cid"], op, regime=regime, level=level, run=i))


def _train_models(dataset, rezym, w, attack_seed, order_seed, detectors):
    st, _c = X.window_stream(dataset, X.attacks_in_week(dataset, rezym, attack_seed, w), (w + 1) * WEEK, order_seed)
    pos, F = _features(st, w * WEEK, detectors)
    y = np.array([st[j][3] for j in pos])
    usable = bool(y.sum() > 0)
    return ({d: X._model(F[d], y) for d in detectors} if usable else {}), usable, int(y.sum())


def _features(stream, start, detectors):
    pos, F = X.window_features(stream, start)
    if "compa_wv" in detectors:
        from exp_cascade_sweep import _compa_window_features

        F["compa_wv"] = np.hstack([F["compa"], _compa_window_features(stream, W=2)[pos]])
    return pos, F


def run_a_real(dataset, rezym, i, dets=("compa_wv", "compa", "ctx"), base=(40000, 42000, 44000, 43000, 45000)):
    weeks = X.eligible_weeks(dataset)
    s_week, s_tr, s_tr_order, s_op, s_op_order = (b + i for b in base)
    rng = np.random.default_rng(s_week)
    w = int(weeks[int(rng.integers(len(weeks)))])
    models, usable, n_tr = _train_models(dataset, rezym, w, s_tr, s_tr_order, dets)
    st, cid = X.window_stream(dataset, X.attacks_in_week(dataset, rezym, s_op, w + 2), (w + 3) * WEEK, s_op_order)
    pos, F = _features(st, (w + 1) * WEEK, dets)
    bucket = np.array([st[j][2] for j in pos])
    label = np.array([st[j][3] for j in pos])
    assert label[bucket < (w + 2) * WEEK].sum() == 0
    sc = {d: models[d].predict_proba(F[d])[:, 1] if usable else np.zeros(len(pos)) for d in dets}
    return pd.DataFrame(X.gate3_rows(sc, bucket, label, cid[pos], (w + 2) * WEEK, usable=usable, dataset=dataset,
                                     rezym=rezym, run=i, week=w, n_windows=len(weeks), n_attack_train=n_tr))


# ---------------- B: proba negatywna dopasowana w czasie ----------------
def matched_split(recipient, bucket, cid, seed):
    """Podzial laczny (1/3 odbiorcow i 1/3 kampanii testowe) i po obu stronach dokladnie K_NEG legalnych na atak
    w kazdym kubelku. recipient, bucket, cid: po zdarzeniach kandydujacych (cid = -1 dla legalnych).
    Zwraca (idx treningowe, idx testowe, udzial pominietych atakow)."""
    rng = np.random.default_rng(seed)
    att = cid >= 0
    in_att = np.isin(bucket, np.unique(bucket[att]))
    recips = sorted(set(recipient[in_att].tolist()))
    test_r = set(np.array(recips, dtype=object)[rng.permutation(len(recips))[: len(recips) // 3]].tolist())
    camps = sorted(set(cid[att].tolist()))
    test_c = set(np.array(camps)[rng.permutation(len(camps))[: max(1, len(camps) // 3)]].tolist())
    vic = np.array([r in test_r for r in recipient])
    held = np.array([c in test_c for c in cid])
    sides = (~vic & (~att | ~held), vic & (~att | held))
    out, n_kept, n_all = [], 0, 0
    for side in sides:
        by_a, by_l = defaultdict(list), defaultdict(list)
        for j in np.flatnonzero(side & in_att):
            (by_a if att[j] else by_l)[bucket[j]].append(j)
        chosen = []
        for b, a_idx in sorted(by_a.items()):
            n_all += len(a_idx)
            n = min(len(a_idx), len(by_l[b]) // K_NEG)
            if n == 0:
                continue
            chosen += rng.choice(a_idx, n, replace=False).tolist()
            chosen += rng.choice(by_l[b], n * K_NEG, replace=False).tolist()
            n_kept += n
        out.append(np.array(sorted(chosen), dtype=int))
    tr, te = out
    for part in (tr, te):
        for b in np.unique(bucket[part]):
            sel = part[bucket[part] == b]
            assert (~att[sel]).sum() == K_NEG * att[sel].sum(), "R31: proporcja nie jest stala"
    assert not set(recipient[tr].tolist()) & set(recipient[te].tolist())
    assert not set(cid[tr][att[tr]].tolist()) & set(cid[te][att[te]].tolist())
    info = dict(dropped=round(1 - n_kept / max(1, n_all), 4),
                camps_train=len(set(cid[tr][att[tr]].tolist())), camps_test=len(set(cid[te][att[te]].tolist())))
    return tr, te, info


def _auc_rows(mats, label, tr, te, dets, **keys):
    """mats[d] to macierze w porzadku `rows`; tr, te to indeksy w tym porzadku."""
    R = X.real()
    rows = []
    for d in dets:
        M = mats[d]
        # po dopasowaniu strona moze zostac bez przykladow: ziarno zostaje z pustym AUC, komorka niepelna
        ok = label[tr].sum() > 0 and label[te].sum() > 0
        auc = R._metrics(label[te], X._model(M[tr], label[tr]).predict_proba(M[te])[:, 1])[0] if ok else float("nan")
        rows.append(dict(**keys, detector=d, auc=auc, att_train=int(label[tr].sum()), att_test=int(label[te].sum())))
    return rows


B_DETS = ("tab_1hop", "tab_ctx", "compa", "compa_w", "time_only")


def run_b_real(dataset, rezym, seed):
    R = X.real()
    nbr, sent = R.load(dataset)[0], R.load(dataset)[1]
    if rezym in ("mass001", "mass01", "mimic"):
        casc = X.attacks_other(dataset, rezym, seed)
    else:
        R28.check_causal(R, dataset, rezym, seed)
        casc = R.attacks_with_cid(dataset, rezym, seed)
    stream = [(s, r, b, 0) for s, v in sent.items() for (r, b) in v] + [e[:4] for e in casc]
    code: dict = {}
    cid = [-1] * (len(stream) - len(casc)) + [code.setdefault(e[4], len(code)) for e in casc]
    perm = np.random.default_rng(seed + 24024).permutation(len(stream))
    stream = [stream[i] for i in perm]
    cid = np.array([cid[i] for i in perm])
    bucket = np.array([e[2] for e in stream])
    recipient = np.array([e[1] for e in stream], dtype=object)
    tr, te, info = matched_split(recipient, bucket, cid, seed)
    pos = sorted(set(tr.tolist()) | set(te.tolist()))
    mats = R.tabular_matrices(stream, set(pos), nbr, strict=True)
    where = {p: j for j, p in enumerate(pos)}
    label = np.array([stream[p][3] for p in pos])
    return pd.DataFrame(_auc_rows(mats, label, [where[p] for p in tr], [where[p] for p in te], B_DETS,
                                  testbed=dataset, rezym=rezym, seed=seed, **info))


def run_b_syn(timing, K, seed):
    if timing.startswith("r"):
        E, ns = X.rhythm_gen()
        name = {"det": "det_nowrap"}.get(timing[1:], timing[1:])
        twins, nbr, events, cids = ns["simulate"](seed, K, name, "ratio:3", return_cids=True)
    else:
        E, gen = R28.study_gen()
        twins, nbr, events, cids, _d = gen(seed, K, timing, 60)
    _rb, _sb, _X1, Xc, y = R27._features(E, events, nbr, seed)
    sets = R28._tab_sets(E, events, Xc)
    sets["tab_1hop"] = Xc[:, :4]
    wk = np.flatnonzero([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
    cid = np.array([cids[j] if events[j][3] == 1 else -1 for j in wk])
    bucket = np.array([events[j][2] for j in wk])
    recipient = np.array([events[j][1] for j in wk], dtype=object)
    tr, te, info = matched_split(recipient, bucket, cid, seed)
    label = np.array([events[j][3] for j in wk])
    mats = {d: sets[d][wk] for d in B_DETS}
    return pd.DataFrame(_auc_rows(mats, label, tr, te, B_DETS, testbed="study", rezym=f"{timing}_{K}", seed=seed,
                                  **info))


# ---------------- C: wabiki ----------------
LEVELS = (0.0, 0.001, 0.01, 0.05)
C_DETS = ("compa", "compa_wv", "hop1", "ctx")


def decoys(dataset, week, n_sends, seed, forbidden):
    """Kampanie blast w tygodniu `week` z kont innych niz `forbidden`, przyciete do n_sends wysylek."""
    out, code = [], 0
    for k in range(200):
        casc = X.attacks_in_week(dataset, "blast_det", seed + 1000 * k, week)
        origins = sorted({e[4] for e in casc})
        np.random.default_rng(seed + 7 * k).shuffle(origins)
        for origin in origins:
            if origin in forbidden:
                continue
            for u, v, b, lab, _o in (e for e in casc if e[4] == origin):
                out.append((u, v, b, lab, ("decoy", code)))
            code += 1
            if len(out) >= n_sends:
                return out[:n_sends]
    raise RuntimeError(f"za malo wabikow: {len(out)} z {n_sends}")


def paired_stream(dataset, attacks, dec, end, seed):
    """Legalne i ataki pracy dostaja te same klucze losowe przy kazdym poziomie wabikow, wiec ich wzajemna
    kolejnosc w kubelku sie nie zmienia; wabiki maja klucze z osobnego generatora."""
    sent = X.real().load(dataset)[1]
    stream = [(s, r, b, 0) for s, v in sent.items() for (r, b) in v if b < end]
    cid = [-1] * len(stream)
    code: dict = {}
    for u, v, b, _l, c in attacks:
        stream.append((u, v, b, 1))
        cid.append(code.setdefault(c, len(code)))
    keys = np.random.default_rng(seed).random(len(stream))
    for u, v, b, _l, c in dec:
        stream.append((u, v, b, 1))
        cid.append(code.setdefault(c, len(code)))
    keys = np.concatenate([keys, np.random.default_rng(seed + 3000).random(len(dec))])
    order = np.argsort(keys, kind="stable")
    return [stream[i] for i in order], np.array([cid[i] for i in order])


def run_c(dataset, rezym, i):
    weeks = X.eligible_weeks(dataset)
    rng = np.random.default_rng(41000 + i)
    w = int(weeks[int(rng.integers(len(weeks)))])
    models, usable, n_tr = _train_models(dataset, rezym, w, 46000 + i, 47000 + i, C_DETS)
    op = X.attacks_in_week(dataset, rezym, 48000 + i, w + 2)
    origins = {e[4] for e in op}
    sent = X.real().load(dataset)[1]
    n_legit_week = sum(1 for v in sent.values() for _r, b in v if (w + 2) * WEEK <= b < (w + 3) * WEEK)
    pool = decoys(dataset, w + 1, int(round(max(LEVELS) * n_legit_week)), 49000 + i, origins)
    rows = []
    for level in LEVELS:
        dec = pool[: int(round(level * n_legit_week))]
        st, cid = paired_stream(dataset, op, dec, (w + 3) * WEEK, 50000 + i)
        pos, F = _features(st, w * WEEK, C_DETS)
        bucket = np.array([st[j][2] for j in pos])
        label = np.array([st[j][3] for j in pos])
        in_cal = (bucket >= (w + 1) * WEEK) & (bucket < (w + 2) * WEEK)
        assert label[in_cal].sum() == len(dec) and label[bucket < (w + 1) * WEEK].sum() == 0
        sc = {d: models[d].predict_proba(F[d])[:, 1] if usable else np.zeros(len(pos)) for d in C_DETS}
        res = X.gate3_rows(sc, bucket, label, cid[pos], (w + 2) * WEEK, usable=usable, dataset=dataset, rezym=rezym,
                           run=i, week=w, level=level, n_decoy=len(dec), n_attack_train=n_tr)
        for r in res:
            alarms = float("nan")
            if usable and len(dec):
                pr = X.alarm_probs(sc[r["detector"]], bucket, label, (w + 1) * WEEK, r["calibration"] == "rolling")
                alarms = float(pr[in_cal & (label == 1)].sum())
            r["decoy_alarms"] = alarms
        rows += res
    return pd.DataFrame(rows)


# ---------------- D: diagnostyka skryptu ----------------
D_CONFIGS = ["tool", "data", "weeks", "features", "injector", "all"]


def _log(dataset, data):
    """Zdarzenia (nadawca, odbiorca, kubelek) wg zrodla: surowy log skryptu albo rdzen artykulu."""
    import acceptance_test as T

    if data == "raw":
        raw = T.read_log(CODE / "data" / "realgraphs" / f"{dataset}.txt")
        t0 = raw[0][2]
        return [(s, r, int((t - t0) // T.BUCKET)) for s, r, t in raw]
    sent = X.real().load(dataset)[1]
    return sorted(((s, r, b) for s, v in sent.items() for r, b in v), key=lambda e: (e[2], e[0], e[1]))


def _register_raw(dataset, events):
    """Struktury generatora R24 dla surowego logu."""
    R = X.real()
    SN = R.SN
    sent = defaultdict(list)
    for s, r, b in events:
        sent[s].append((r, b))
    sent = dict(sent)
    nbr = defaultdict(set)
    for s, v in sent.items():
        for r, _b in v:
            nbr[s].add(r)
            nbr[r].add(s)
    nb = max(b for _s, _r, b in events) + 1
    pools, glob = SN._gap_pools(sent)
    R._DATA[f"raw_{dataset}"] = (dict(nbr), sent, nb, SN._density(sent, nb), pools, glob)


def run_d(dataset, seed):
    import acceptance_test as T

    rows = []
    for config in D_CONFIGS:
        data = "core" if config in ("data", "all") else "raw"
        paper_weeks = config in ("weeks", "all")
        paper_features = config in ("features", "all")
        paper_injector = config in ("injector", "all")
        events = _log(dataset, data)
        name = dataset if data == "core" else f"raw_{dataset}"
        if data == "raw":
            _register_raw(dataset, events)
        per_week = np.bincount([b // WEEK for _s, _r, b in events])
        if paper_weeks:
            need = X.MIN_LEGIT
            ok = [w for w in range(3, len(per_week) - 2)
                  if (w + 3) * WEEK <= max(b for *_x, b in events) + 1 - X.SPAN and per_week[w:w + 3].min() >= need]
            start = int(ok[int(np.random.default_rng(51000 + seed).integers(len(ok)))]) - 3
        else:
            start = int(np.argmax(np.convolve(per_week, np.ones(6), "valid")))
        lo = start * WEEK
        win = [(s, r, b - lo) for s, r, b in events if lo <= b < lo + 6 * WEEK]
        scenarios = ["blast_det", "stealthy_det", "stealthy_emp"] if paper_injector else list(T.SCENARIOS)
        for sc_name in scenarios:
            streams = {}
            for week, s_off in ((3, 0), (5, 1000)):
                if paper_injector:
                    casc = X.attacks_in_week(name, sc_name, 52000 + seed + s_off, start + week)
                    code: dict = {}
                    att = [(u, v, b - lo, code.setdefault(o, len(code))) for u, v, b, _l, o in casc]
                    base = [(s, r, b, -1) for s, r, b in (win if paper_features is False else win)] + att
                    order = np.lexsort((np.random.default_rng(seed + s_off).random(len(base)), [e[2] for e in base]))
                    st = [base[j] for j in order]
                else:
                    st = T.inject(win, week, sc_name, seed + s_off, 20)
                streams[week] = st
            feats = {}
            for week, st in streams.items():
                if paper_features:
                    # cechy artykulu: pelna historia przed oknem, bez bitu rytmu, wolumetria z 28 kubelkow
                    hist = [(s, r, b - lo, -1) for s, r, b in events if b < lo]
                    full = hist + st
                    rel = [(s, r, b, int(c >= 0)) for s, r, b, c in full]
                    first = len(hist)
                    pos = set(range(first, len(full)))
                    R = X.real()
                    X1, Xc = R.features_strict(rel, pos)
                    feats[week] = {"volume": R29.compa_windowed(rel)[first:], "local": X1, "context": Xc}
                else:
                    f = T.features(st)
                    feats[week] = {d: f[d] for d in T.DETECTORS}
            tr_st, te_st = streams[3], streams[5]
            idx = np.array([j for j, e in enumerate(tr_st) if e[2] // WEEK == 3])
            y = np.array([e[3] >= 0 for e in tr_st], int)
            buckets = np.array([e[2] for e in te_st])
            ev = np.flatnonzero(buckets // WEEK == 5)
            pool = np.arange(len(te_st))
            for d in T.DETECTORS:
                if y[idx].sum() == 0:
                    continue
                scores = T.fit(feats[3][d], y, idx).predict_proba(feats[5][d])[:, 1]
                for rule, rolling in (("fixed", False), ("rolling", True)):
                    _share, fpr = T.campaigns_and_rate(scores, te_st, ev, pool, buckets, 0.001, rolling, 5 * WEEK, seed)
                    rows.append(dict(dataset=dataset, seed=seed, config=config, scenario=sc_name, detector=d,
                                     calibration=rule, fpr=fpr, start_week=start))
    return pd.DataFrame(rows)


# ---------------- kolejka ----------------
def job(block, seeds, *args):
    return [block, *[x for a in args for x in ("--arg", str(a))], "--seeds", seeds]


def jobs():
    regimes = ["default", "1", "2", "3", "999"]
    light = [job("a_syn", "0-39", r, lv) for r in regimes for lv in (60, 600)]
    light += [job("b_syn", "1600-1619", t, k) for t in ("det", "emp2") for k in (1, 2, 3, 5, 999)]
    light += [job("b_syn", "1600-1619", t, k) for t in ("rdet", "remp2") for k in (1, 2, 3, 999)]
    real = ["blast_det", "stealthy_det", "stealthy_emp", "adaptive_unbounded"]
    for g in ("eu_temporal", "college"):
        light += [job("b_real", "1600-1619", g, k) for k in real + ["adaptive_bounded", "mass001", "mass01", "mimic"]]
    light += [job("a_real", "0-39", "eu_temporal", r) for r in X.B_REZYMY]
    light += [job("c", "0-39", "eu_temporal", r) for r in ("blast_det", "stealthy_emp")]
    light += [job("d", "0-9", g) for g in ("eu_temporal", "college")]
    heavy = [job("b_real", "1600-1619", "enron", k) for k in real + ["mass001", "mass01", "mimic"]]
    heavy += [job("a_real", "0-39", "enron", r) for r in X.B_REZYMY]
    heavy += [job("c", "0-39", "enron", r) for r in ("blast_det", "stealthy_emp")]
    return [(6, light), (3, heavy)]


def run_all():
    LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
               ENRON_MAILDIR=str(CODE / "data" / "enron_dedup" / "maildir"))

    def one(j):
        name = "_".join(x for x in j if not x.startswith("--"))
        with (LOGS / f"{name}.log").open("a") as f:
            rc = subprocess.call([sys.executable, __file__, *j], cwd=CODE, env=env, stdout=f, stderr=subprocess.STDOUT)
        print(f"[r31] {'FAIL rc=%d' % rc if rc else 'ok'} {name}", flush=True)
        return rc

    failed = 0
    for workers, group in jobs():
        with ThreadPoolExecutor(workers) as ex:
            failed += sum(1 for rc in ex.map(one, group) if rc)
    print(f"[r31] GOTOWE, nieudanych zadan: {failed}", flush=True)


def run_test():
    """Zgodnosc z R30: run_a_real z ziarnami R30 daje wiersze R30 (kontekst i wolumetria)."""
    ok = 0
    for rz in ("blast_det", "stealthy_emp", "adaptive_bounded"):
        for i in (0, 1):
            ref = pd.read_csv(CODE / "results" / "r30_parts" / f"b_eu_temporal_{rz}_seed{i}.csv")
            rows = run_a_real("eu_temporal", rz, i, dets=("compa", "ctx"), base=(30000, 31000, 32000, 33000, 34000))
            for r in rows.itertuples():
                a = ref[(ref.detector == r.detector) & (ref.calibration == r.calibration)].iloc[0]
                assert abs(a.fpr - r.fpr) < 1e-12 and abs(a.share - r.share) < 1e-9, (rz, i, r.detector, r.calibration)
                ok += 1
    print(f"[r31] test zgodnosci z R30 przez run_a_real: {ok} wierszy identycznych")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block", choices=["a_syn", "a_real", "b_real", "b_syn", "c", "d", "test", "all"])
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--seeds", default="99")
    a = ap.parse_args()
    if a.block == "all":
        return run_all()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    if "enron" in a.arg:
        assert "enron_dedup" in os.environ.get("ENRON_MAILDIR", ""), "ustaw ENRON_MAILDIR=data/enron_dedup/maildir"
    import torch

    torch.set_num_threads(1)
    if a.block == "test":
        return run_test()
    fns = {"a_syn": lambda s: run_a_syn(a.arg[0], int(a.arg[1]), s), "a_real": lambda s: run_a_real(*a.arg, s),
           "b_real": lambda s: run_b_real(*a.arg, s), "b_syn": lambda s: run_b_syn(a.arg[0], int(a.arg[1]), s),
           "c": lambda s: run_c(*a.arg, s), "d": lambda s: run_d(a.arg[0], s)}
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        out = PARTS / f"{'__'.join([a.block, *a.arg])}__seed{seed}.csv"
        if out.exists():
            continue
        t0 = time.time()
        df = fns[a.block](seed)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        df.to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r31] {out.stem} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
