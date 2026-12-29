"""R30 (R30_PREREG.md, zaakceptowana 29.12.2026): bramka 3 z cechami 1-hop i na grafach realnych, inni atakujacy.
Istniejace harnessy bez zmian na dysku. Tylko detektory tablicowe.

Bloki (z code/):
  a  --arg <default|1|2|3|999> --arg <tlo 60|600>   bramka 3, graf studyjny
  b  --arg <dataset> --arg <rezym>                  bramka 3, graf realny, okno trzech tygodni
  c  --arg <dataset> --arg <mass001|mass01|mimic>   bramki 1-2, graf realny, inny atakujacy
  c3 --arg <det|emp2> --arg <K>                     bramki 1-2, graf studyjny, atak w rytmie konta
Kolejka: python experiments/exp_r30.py all
"""

from __future__ import annotations

import argparse
import inspect
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r30_parts"
LOGS = CODE / "results" / "r30_logs"
WEEK = 28
BUDGET = 0.001
MIN_LEGIT = 2000  # wiadomosci legalnych w kazdym tygodniu okna (blok B)
SPAN = 43  # exp_cascade_realgraphs_temporal: max_span = MAX_HOPS + 40

import exp_r27 as R27  # noqa: E402
import exp_r28 as R28  # noqa: E402
import exp_r29 as R29  # noqa: E402


def _model(X, y):
    return LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(X, y)


# ---------------- prog i alarmy (ta sama regula co r29_analyze.evaluate) ----------------
def alarm_probs(scores, bucket, label, op_start, rolling):
    """Prawdopodobienstwo alarmu dla zdarzen tygodnia pracy [op_start, op_start+28).
    Prog staly: legalne z poprzedniego tygodnia. Kroczacy: co 4 kubelki, wszystko z poprzednich 28."""
    from r28_analyze import calibrate

    prob = np.zeros(len(scores))
    blocks = [(op_start + k, op_start + k + 4) for k in range(0, WEEK, 4)] if rolling else [(op_start, op_start + WEEK)]
    for lo, hi in blocks:
        if rolling:
            cal = (bucket >= lo - WEEK) & (bucket < lo)
        else:
            cal = (bucket >= op_start - WEEK) & (bucket < op_start) & (label == 0)
        assert cal.any()
        ev = (bucket >= lo) & (bucket < hi)
        thr, p = calibrate(scores[cal], BUDGET)
        prob[ev] = (scores[ev] > thr) + p * (scores[ev] == thr)
    return prob


def gate3_rows(det_scores, bucket, label, cid, op_start, usable=True, **keys):
    wk = (bucket >= op_start) & (bucket < op_start + WEEK)
    legit, att = wk & (label == 0), wk & (label == 1)
    rows = []
    for det, s in det_scores.items():
        for cal in ("fixed", "rolling"):
            # bez ataku w treningu nie ma modelu: przebieg zostaje w pliku z pustym wynikiem
            pr = alarm_probs(s, bucket, label, op_start, cal == "rolling") if usable else None
            shares = [1 - np.prod(1 - pr[att & (cid == c)]) for c in np.unique(cid[att])] if usable else []
            rows.append(dict(**keys, detector=det, calibration=cal,
                             fpr=float(pr[legit].mean()) if usable else float("nan"),
                             share=float(np.mean(shares)) if shares else float("nan"), n_campaigns=len(shares),
                             n_legit=int(legit.sum()), n_attack=int(att.sum())))
    return rows


# ---------------- A: graf studyjny ----------------
def run_a(regime, level, i):
    E, gen = R28.study_gen()
    E.EC.BENIGN_PER_BUCKET = level  # kaskada domyslna; skryte: poziom przez gen()
    packs = []
    for seed in (1100 + i, 1000 + i):  # trening, test
        if regime == "default":
            twins, nbr, events, cids = E._simulate("cascade", "default", seed)
        else:
            twins, nbr, events, cids, _d = gen(seed, int(regime), "emp2", level)
        _rb, _sb, _X1, Xc, y = R27._features(E, events, nbr, seed)
        bucket = np.array([e[2] for e in events])
        packs.append(dict(
            X={"hop1": Xc[:, :4], "ctx": Xc, "compa": R29.compa_windowed(events)},
            y=np.asarray(y, int), bucket=bucket, wk=bucket // E.T_BUCKETS == E.WEEKS - 1,
            cid=np.array([c if e[3] == 1 else -1 for c, e in zip(cids, events)])))
    a, b = packs
    n_bg = int(((b["y"] == 0) & b["wk"]).sum())
    assert n_bg > 0.8 * level * WEEK, (level, n_bg)
    sc = {d: _model(a["X"][d][a["wk"]], a["y"][a["wk"]]).predict_proba(b["X"][d])[:, 1] for d in a["X"]}
    op_start = (E.WEEKS - 1) * E.T_BUCKETS
    return pd.DataFrame(gate3_rows(sc, b["bucket"], b["y"], b["cid"], op_start,
                                   regime=regime, level=level, run=i))


# ---------------- grafy realne: wspolne ----------------
_REAL: dict = {}


def real():
    if "R" not in _REAL:
        _REAL["R"] = R28.real_causal()
    return _REAL["R"]


def eligible_weeks(dataset):
    """Tygodnie w, dla ktorych w, w+1, w+2 maja >= MIN_LEGIT wiadomosci i okno miesci sie w warunku generatora."""
    R = real()
    _nbr, sent, nb, *_ = R.load(dataset)
    b = np.array([bb for v in sent.values() for _r, bb in v])
    per_week = np.bincount(b // WEEK, minlength=nb // WEEK + 1)
    return [w for w in range(1, len(per_week) - 2)
            if (w + 3) * WEEK <= nb - SPAN and per_week[w:w + 3].min() >= MIN_LEGIT]


def attacks_in_week(dataset, rezym, seed, week):
    """Ataki generatora R24/R28 z poczatkami kampanii w tygodniu `week`: maska rozkladu czasu, generator bez zmian."""
    R = real()
    saved = R.load(dataset)
    nbr, sent, nb, dens, pools, glob = saved
    lo, hi = week * WEEK, (week + 1) * WEEK
    masked = np.zeros_like(dens)
    masked[lo:hi] = dens[lo:hi]
    R._DATA[dataset] = (nbr, sent, nb, masked, pools, glob)
    try:
        R28.check_causal(R, dataset, rezym, seed)
        casc = R.attacks_with_cid(dataset, rezym, seed)
    finally:
        R._DATA[dataset] = saved
    assert all(e[2] >= lo for e in casc)
    return [e for e in casc if e[2] < hi]


def window_stream(dataset, attacks, end, seed):
    """Legalne przed kubelkiem `end` + ataki; losowa kolejnosc w kubelku."""
    R = real()
    sent = R.load(dataset)[1]
    stream = [(s, r, b, 0) for s, v in sent.items() for (r, b) in v if b < end]
    cid = [-1] * len(stream)
    code: dict = {}
    for u, v, b, _l, c in attacks:
        stream.append((u, v, b, 1))
        cid.append(code.setdefault(c, len(code)))
    perm = np.random.default_rng(seed).permutation(len(stream))
    return [stream[i] for i in perm], np.array([cid[i] for i in perm])


def window_features(stream, start):
    """Cechy dla zdarzen o kubelku >= start; liczniki i kontakty z calej wczesniejszej historii strumienia."""
    R = real()
    pos = {i for i, e in enumerate(stream) if e[2] >= start}
    X1, Xc = R.features_strict(stream, pos)
    order = sorted(pos)
    return order, {"hop1": X1, "ctx": Xc, "compa": R29.compa_windowed(stream)[order]}


def run_b(dataset, rezym, i):
    weeks = eligible_weeks(dataset)
    if not weeks:
        raise SystemExit(f"{dataset}: brak okien")
    rng = np.random.default_rng(30000 + i)
    w = int(weeks[int(rng.integers(len(weeks)))])
    # trening: tydzien w
    st, _c = window_stream(dataset, attacks_in_week(dataset, rezym, 31000 + i, w), (w + 1) * WEEK, 32000 + i)
    pos, X = window_features(st, w * WEEK)
    y = np.array([st[j][3] for j in pos])
    usable = bool(y.sum() > 0)
    models = {d: _model(X[d], y) for d in X} if usable else {}
    # praca: tydzien w+2, kalibracja w+1 (bez ataku)
    st, cid = window_stream(dataset, attacks_in_week(dataset, rezym, 33000 + i, w + 2), (w + 3) * WEEK, 34000 + i)
    pos, X = window_features(st, (w + 1) * WEEK)
    bucket = np.array([st[j][2] for j in pos])
    label = np.array([st[j][3] for j in pos])
    assert label[bucket < (w + 2) * WEEK].sum() == 0
    sc = {d: models[d].predict_proba(X[d])[:, 1] if usable else np.zeros(len(pos)) for d in X}
    return pd.DataFrame(gate3_rows(sc, bucket, label, cid[pos], (w + 2) * WEEK,
                                   usable=usable, dataset=dataset, rezym=rezym, run=i, week=w,
                                   n_windows=len(weeks), n_attack_train=int(y.sum())))


# ---------------- C1, C2: inni atakujacy ----------------
def attacks_other(dataset, kind, seed):
    """mass001/mass01: do 100 dawnych adresatow w jednym kubelku, p_inf 0.01/0.1.
    mimic: dwa pozniejsze kubelki aktywnosci, liczba wysylek z rozkladu nosiciela, adresaci wg liczb wiadomosci."""
    R = real()
    _nbr, sent, nb, dens, *_ = R.load(dataset)
    SN = R.SN
    hist = SN._past_contacts(sent)
    rng = np.random.default_rng(seed)
    senders = sorted(sent)
    p = dens.astype(np.float64) / dens.sum()
    casc = []
    for s0 in [senders[j] for j in rng.permutation(len(senders))[: SN.N_CASCADES]]:
        t0 = int(rng.choice(nb, p=p))
        while t0 >= nb - SPAN:
            t0 = int(rng.choice(nb, p=p))
        infected = {s0}
        frontier = [(s0, t0)]
        for hop in range(SN.MAX_HOPS):
            nxt = []
            for u, tu in frontier:
                if kind.startswith("mass"):
                    p_inf = {"mass001": 0.01, "mass01": 0.1}[kind]
                    b = tu if hop == 0 else tu + 1
                    tg = SN._past_recipients(hist, u, b)
                    rng.shuffle(tg)
                    for v in [v for v in tg if v not in infected][:100]:
                        casc.append((u, v, b, 1, s0))
                        if rng.random() < p_inf:
                            infected.add(v)
                            nxt.append((v, b))
                    continue
                assert kind == "mimic"
                bs = hist.get(u, (np.array([], dtype=np.int64), []))[0]
                later = np.unique(bs[bs >= tu + 1])
                if len(later) == 0:
                    continue
                for b in sorted(rng.choice(later, size=min(2, len(later)), replace=False)):
                    cnt = SN._past_recipient_counts(hist, u, int(b))
                    cand = [r for r in cnt if r not in infected]
                    if not cand:
                        continue
                    before = bs[bs < b]
                    _u, per_bucket = np.unique(before, return_counts=True)
                    n = min(int(per_bucket[int(rng.integers(len(per_bucket)))]), SN.MAX_FANOUT, len(cand))
                    w = np.array([cnt[r] for r in cand], float)
                    for j in rng.choice(len(cand), size=n, replace=False, p=w / w.sum()):
                        v = cand[int(j)]
                        casc.append((u, v, int(b), 1, s0))
                        if rng.random() < 0.6:
                            infected.add(v)
                            nxt.append((v, int(b)))
            frontier = nxt
            if not frontier:
                break
    return casc


def run_c(dataset, kind, seed):
    R = real()
    nbr = R.load(dataset)[0]
    casc = attacks_other(dataset, kind, seed)
    stream, cids, pos_set, rng = R.build(dataset, "blast_det", seed, "random", casc)
    pos = sorted(pos_set)
    y = np.array([stream[i][3] for i in pos], np.float32)
    mats = R.tabular_matrices(stream, pos_set, nbr, strict=True)
    tr, te = R.split(stream, cids, pos, rng, seed, "joint")
    rows = []
    for det in ("tab_1hop", "tab_ctx", "compa", "compa_w", "time_only"):
        auc, sens, _e = R._metrics(y[te], R._fit(mats[det], y, tr, te))
        rows.append(dict(dataset=dataset, rezym=kind, seed=seed, detector=det, auc=auc, sens=sens,
                         n_attack=int(y.sum()), att_train=int((y.astype(bool) & tr).sum()),
                         att_test=int((y.astype(bool) & te).sum())))
    return pd.DataFrame(rows)


# ---------------- C3: graf studyjny, atak w rytmie ----------------
def rhythm_gen():
    """Generator R28 z jedna zmiana: wysylka przesunieta na najblizszy kubelek rytmu konta, nie wczesniejszy niz
    nastepny po poprzedniej wysylce nosiciela; poza tydzien -- pomijana."""
    E, gen = R28.study_gen()
    if "rhythm" not in _REAL:
        sim = next(c.cell_contents for c in gen.__closure__
                   if callable(c.cell_contents) and getattr(c.cell_contents, "__name__", "") == "simulate")
        import exp_r18_stealth as R18

        src = inspect.getsource(R18.simulate)
        src, k = re.subn(r"T_BUCKETS - _span - K\)", "T_BUCKETS - _span - min(K, 5))", src)
        assert k == 1
        src, a = re.subn(r"\n( +)sent = 0\n", r"\n\1sent = 0\n\1last = -1\n", src)
        src, b = re.subn(r"\n( +)(raw = rel \+ int\(cum\[sent\]\) if pool is not None else rel \+ delay \+ sent)\n",
                         r"\n\1\2\n\1raw = _to_rhythm(u, max(raw, last + 1), seed)\n\1last = raw\n", src)
        assert a == 1 and b == 1, (a, b)
        from graph.build_temporal_overlay import weekly_active

        ns = dict(sim.__globals__)

        def _to_rhythm(u, raw, seed):
            act = weekly_active(u, ns["T_BUCKETS"], seed)
            while raw < ns["T_BUCKETS"] and raw not in act:
                raw += 1
            return raw

        ns["_to_rhythm"] = _to_rhythm
        exec(compile("from __future__ import annotations\n" + src, "<r30 rhythm>", "exec"), ns)
        _REAL["rhythm"] = ns
    return E, _REAL["rhythm"]


def run_c3(timing, K, seed):
    E, ns = rhythm_gen()
    name = {"det": "det_nowrap"}.get(timing, timing)
    twins, nbr, events, cids = ns["simulate"](seed, K, name, "ratio:3", return_cids=True)
    # to samo tlo co w R28: 60 na kubelek (domyslna wartosc zamknietego poziomu w _benign)
    n_bg = sum(1 for e in events if e[3] == 0 and e[2] >= (E.WEEKS - 1) * E.T_BUCKETS)
    assert 0.8 * 60 * WEEK < n_bg <= 60 * WEEK, n_bg
    _rb, _sb, _X1, Xc, y = R27._features(E, events, nbr, seed)
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    wk = np.array([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
    sets = R28._tab_sets(E, events, Xc)
    sets["hop1"] = Xc[:, :4]
    tr, te = R27._splits(E, events, casc, seed, ("joint",))["joint"]
    rows = []
    for det in ("hop1", "tab_ctx", "compa", "compa_w", "time_only"):
        rows.append(dict(timing=timing, K=K, seed=seed, detector=det,
                         **R27._metrics(y[te], R27._lgbm(sets[det], y, tr, te)), att_test=int(y[te].sum()),
                         n_attack=int(y.sum()), rhythm_attack=float(np.nanmean(Xc[y == 1, 1])),
                         rhythm_legit=float(np.nanmean(Xc[(y == 0) & wk, 1])),
                         n_dropped=int(ns["DIAG"]["n_dropped"])))
    return pd.DataFrame(rows)


def run_test():
    """Zgodnosc generatora: przy niezmienionym rozkladzie czasu droga przez R._DATA daje ataki R24/R28."""
    R = real()
    for g in ("eu_temporal", "college"):
        for rz in B_REZYMY:
            base = R.attacks_with_cid(g, rz, 100)
            saved = R.load(g)
            R._DATA[g] = (*saved[:3], saved[3].copy(), *saved[4:])
            try:
                same = R.attacks_with_cid(g, rz, 100)
            finally:
                R._DATA[g] = saved
            assert same == base and len(base) > 0, (g, rz)
            print(f"[r30] test {g} {rz}: {len(base)} atakow identycznych")


# ---------------- kolejka ----------------
REGIMES = ["default", "1", "2", "3", "999"]
B_REZYMY = ["blast_det", "stealthy_det", "stealthy_emp", "adaptive_bounded"]
GRAPHS = ["enron", "eu_temporal", "college"]


def job(block, seeds, *args):
    return [block, *[x for a in args for x in ("--arg", str(a))], "--seeds", seeds]


def jobs():
    light = [job("a", "0-39", r, lv) for r in REGIMES for lv in (60, 600)]
    light += [job("c3", "1300-1319", t, k) for t in ("det", "emp2") for k in (1, 2, 3, 999)]
    light += [job("c", "300-319", g, k) for g in ("eu_temporal", "college") for k in ("mass001", "mass01", "mimic")]
    light += [job("b", "0-39", g, r) for g in ("eu_temporal", "college") for r in B_REZYMY]
    heavy = [job("c", "300-319", "enron", k) for k in ("mass001", "mass01", "mimic")]
    heavy += [job("b", "0-39", "enron", r) for r in B_REZYMY]
    return [(6, light), (3, heavy)]


def run_all():
    LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
               ENRON_MAILDIR=str(CODE / "data" / "enron_dedup" / "maildir"))

    def one(j):
        name = "_".join(x for x in j if not x.startswith("--"))
        with (LOGS / f"{name}.log").open("a") as f:
            rc = subprocess.call([sys.executable, __file__, *j], cwd=CODE, env=env, stdout=f, stderr=subprocess.STDOUT)
        print(f"[r30] {'FAIL rc=%d' % rc if rc else 'ok'} {name}", flush=True)
        return rc

    failed = 0
    for workers, group in jobs():
        with ThreadPoolExecutor(workers) as ex:
            failed += sum(1 for rc in ex.map(one, group) if rc)
    print(f"[r30] GOTOWE, nieudanych zadan: {failed}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block", choices=["a", "b", "c", "c3", "test", "all"])
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--seeds", default="99")
    a = ap.parse_args()
    if a.block == "all":
        return run_all()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    if "enron" in a.arg:
        assert "enron_dedup" in os.environ.get("ENRON_MAILDIR", ""), "ustaw ENRON_MAILDIR=data/enron_dedup/maildir"
    if a.block == "test":
        return run_test()
    import torch

    torch.set_num_threads(1)
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        out = PARTS / f"{'_'.join([a.block, *a.arg])}_seed{seed}.csv"
        if out.exists():
            continue
        t0 = time.time()
        if a.block == "a":
            df = run_a(a.arg[0], int(a.arg[1]), seed)
        elif a.block == "b":
            df = run_b(a.arg[0], a.arg[1], seed)
        elif a.block == "c":
            df = run_c(a.arg[0], a.arg[1], seed)
        else:
            df = run_c3(a.arg[0], int(a.arg[1]), seed)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        df.to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r30] {out.stem} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
