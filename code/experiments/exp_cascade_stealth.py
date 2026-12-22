"""Stealthy attacker: czy temporalny GNN wykrywa kaskade, gdy atak UNIKA detekcji wolumenowej (#GP-EXP-24).

Named baseline COMPA bil nasz GNN, bo generator blastowal wszystkie kontakty w jednym buckecie
(ekstremalny burst nadawczy). Realny lateral phisher tego unika (Ho i in.). Tu STEALTHY atak:
zainfekowany wezel wysyla do <=K kontaktow, PO JEDNYM na bucket (brak burstu, maly wolumen per-konto)
-> COMPA traci sygnal nadawczy. Pytanie: czy kontekst ODBIORCZY kaskady (temporalny GNN) wciaz dziala?

Sweep po K (poziom ukrycia): K in {1,2,3,5,unlimited}. Crossover COMPA (spada) vs gnn_temporal.
Wyjscie: results/exp_cascade_stealth.csv
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

import exp_cascade as XC  # noqa: E402
from exp_cascade import (
    T_BUCKETS,
    WEEKS,
    OFF_RHYTHM_FRAC,
    _contact_graph,
    _features,
    _index_traffic,  # noqa: E402
    _node_features,
    _recall_at_fpr,
    TemporalGNN,
)
from exp_cascade_sweep import _compa_features, _event_batches  # noqa: E402
from rhythm_est import estimated_rhythm, permutation_invariance  # noqa: E402
from eval_split import split_events, history_mask  # noqa: E402

SEEDS = list(range(20))  # 20 ziaren (recenzja r1 pkt 13: stealth/baselines = 20 seedow)
EPOCHS = 100
K_GRID = [1, 2, 3, 5, 999]  # 999 = bez ograniczenia (blast, jak dotad)
N_CASCADES = 30
MAX_HOPS = 4
P_INFECT = 0.6


def _benign_gap_pool(seed):
    """R4-A1: empiryczny rozklad odstepow tla tego harnessu — odstepy miedzy
    kolejnymi wysylaniami tego samego nadawcy w benign (matched edges, kubelki
    jednostajne, protokol jak w _simulate_stealth)."""
    twins, nbr = _contact_graph()
    rng = np.random.default_rng(seed + 555)
    edges = [(u, w) for u in nbr for w in nbr[u]]
    by_sender = {}
    for _ in range(3000):
        u, w = edges[int(rng.integers(len(edges)))]
        b = int(rng.integers(T_BUCKETS))
        by_sender.setdefault(u, []).append(b)
    pool = []
    for bs in by_sender.values():
        bs.sort()
        pool.extend(b2 - b1 for b1, b2 in zip(bs, bs[1:]) if b2 > b1)
    return pool or [1]


# R18-A: instrumentacja generatora (nie zmienia losowania ani wynikow)
GEN_DIAG = {}


def _simulate_stealth(seed, K, timing="det", return_cids=False):
    """Kaskada stealthy: <=K wyslan na nosiciela, po jednym na bucket (brak burstu).

    R4-A1: timing="emp" — odstepy kolejnych wyslan nosiciela losowane z
    empirycznego rozkladu odstepow tla (pilot benign, ten sam protokol)."""
    twins, nbr = _contact_graph()
    rng = np.random.default_rng(seed)
    gap_pool = _benign_gap_pool(seed) if timing == "emp" else None
    events = []
    cids = []  # R14: atak 0.., benign -1
    n_wrap = n_same = 0  # R18-A: wysylki zawiniete modulo tydzien / w kubełku infekcji
    week_off = (WEEKS - 1) * T_BUCKETS  # prerejestracja: atak w OSTATNIM tygodniu
    seeds0 = [twins[i] for i in rng.permutation(len(twins))[:N_CASCADES]]
    for ci, s0 in enumerate(seeds0):
        t0 = int(rng.integers(0, max(1, T_BUCKETS - MAX_HOPS - K)))
        infected = {s0}
        frontier = [(s0, t0 + week_off)]
        for _hop in range(MAX_HOPS):
            nxt = []
            for u, tu in frontier:
                tg = sorted(nbr.get(u, ()))
                rng.shuffle(tg)
                # R4-A1: harmonogram odstepow nosiciela z puli tla (kumulatywnie,
                # wylosowany raz na nosiciela — spojny dla wszystkich jego celow)
                if timing == "emp" and gap_pool:
                    gaps = [0] + [
                        gap_pool[int(rng.integers(len(gap_pool)))] for _ in range(K)
                    ]
                    cum = np.cumsum(gaps)
                sent = 0
                for v in tg:
                    if v in infected or sent >= K:
                        continue
                    # relatywnie do tygodnia zakażenia (tu absolutne) —
                    # rozproszenie w obrebie tygodnia, bez przelotu miedzy tyg.
                    if timing == "emp" and gap_pool:
                        raw = tu - week_off + int(cum[sent])
                        bucket = raw % T_BUCKETS
                    else:
                        raw = tu - week_off + 1 + sent
                        bucket = raw % T_BUCKETS  # rozproszenie: 1 wyslanie / bucket
                    n_wrap += raw >= T_BUCKETS
                    n_same += raw == tu - week_off
                    events.append((u, v, bucket + week_off, 1))
                    cids.append(ci)
                    sent += 1
                    if rng.random() < P_INFECT:
                        infected.add(v)
                        nxt.append((v, bucket + week_off))
            frontier = nxt
            if not frontier:
                break
    n_att = sum(1 for e in events if e[3] == 1)
    GEN_DIAG.clear()
    GEN_DIAG.update(
        n_attack=n_att,
        wrap_share=n_wrap / max(1, n_att),
        same_bucket_share=n_same / max(1, n_att),
        n_dropped=0,
    )
    edges = [(u, w) for u in nbr for w in nbr[u]]
    if WEEKS > 1:
        # prerejestracja: benign wg rytmu nadawcy (85/15), caly horyzont
        # T_ABS, laczna liczba zachowana (3*n_att) — proporcja atak:benign
        # jak w trybie 1-tygodniowym
        from graph.build_temporal_overlay import weekly_active

        actives_by_slot = {b: [] for b in range(T_BUCKETS)}
        inactive_by_slot = {b: [] for b in range(T_BUCKETS)}
        for tt in twins:
            # R11-A2: rytm biezacego seeda (zgodny z wyrocznia is_consistent_abs)
            act = weekly_active(tt, T_BUCKETS, seed)
            for slot in range(T_BUCKETS):
                (actives_by_slot if slot in act else inactive_by_slot)[slot].append(tt)
        for _ in range(3 * n_att):
            # R11-A3: slot losowany RAZ — kubełek zdarzenia z rytmu nadawcy
            # (bucket = week * T_BUCKETS + slot). Poprzednio kubełek byl
            # losowany niezaleznie od slotu -> legalne w rytmie tylko 28-30%.
            slot = int(rng.integers(T_BUCKETS))
            if rng.random() >= OFF_RHYTHM_FRAC:
                pool = actives_by_slot[slot]
            else:
                pool = inactive_by_slot[slot]
            if not pool:
                continue
            u = pool[int(rng.integers(len(pool)))]
            tg = sorted(nbr.get(u, ()))
            if not tg:
                continue
            w = tg[int(rng.integers(len(tg)))]
            bucket = int(rng.integers(WEEKS)) * T_BUCKETS + slot
            events.append((u, w, bucket, 0))
            cids.append(-1)
    else:
        for _ in range(3 * n_att):  # benign: dopasowane krawedzie, rozproszone
            u, w = edges[int(rng.integers(len(edges)))]
            events.append((u, w, int(rng.integers(T_BUCKETS)), 0))
            cids.append(-1)
    _perm = rng.permutation(len(events))
    events = [events[i] for i in _perm]
    cids = [cids[i] for i in _perm]
    if return_cids:
        return twins, nbr, events, cids
    return twins, nbr, events


def _tc_stats(events, seed):
    """Udzial zdarzen OFF-rhythm per klasa — audyt bitu rytmu (recenzja r2, pkt 3).
    R9-A-E1: dwie wersje — wyrocznia (is_consistent) i rytm ESTYMOWANY
    (etykietowo-slepy; NaN = brak historii liczony osobno jako 'no_history').
    R11-A1: przy WEEKS>1 statystyki benign liczone w obrebie tygodnia ataku
    (zdarzenia tygodni historii sa z definicji w rytmie i z NaN — zawyzalyby
    audyt)."""
    from exp_cascade import is_consistent, is_consistent_abs

    att = [e for e in events if e[3] == 1]
    if WEEKS > 1:
        wk0 = (WEEKS - 1) * T_BUCKETS
        ben = [e for e in events if e[3] == 0 and e[2] >= wk0]
    else:
        ben = [e for e in events if e[3] == 0]
    off = lambda ev: (
        sum(
            1
            for s, _v, b, _l in ev
            if not (
                is_consistent_abs(s, b, T_BUCKETS, seed)
                if WEEKS > 1
                else is_consistent(s, b, seed)
            )
        )
        / max(1, len(ev))
    )
    est = estimated_rhythm(events)

    def off_est(ev_idx):
        tot = known = 0
        for i in ev_idx:
            if est[i] == est[i]:  # nie NaN
                tot += 1
                known += 1 if est[i] == 0.0 else 0
        return known / max(1, tot)

    att_idx = [i for i, e in enumerate(events) if e[3] == 1]
    if WEEKS > 1:
        wk0 = (WEEKS - 1) * T_BUCKETS
        ben_idx = [i for i, e in enumerate(events) if e[3] == 0 and e[2] >= wk0]
    else:
        ben_idx = [i for i, e in enumerate(events) if e[3] == 0]
    no_hist_att = sum(1 for i in att_idx if est[i] != est[i]) / max(1, len(att_idx))
    no_hist_ben = sum(1 for i in ben_idx if est[i] != est[i]) / max(1, len(ben_idx))
    return (
        off(att),
        off(ben),
        off_est(att_idx),
        off_est(ben_idx),
        no_hist_att,
        no_hist_ben,
    )


def _timing_stats(events):
    """R4-A1: KS odstepow atak vs tlo + AUC czysto czasowej sondy (per seed)."""
    from scipy.stats import ks_2samp

    from exp_injection_probe import _gaps, _probe_auc

    a_g, _ = _gaps(events, 1)
    b_g, _ = _gaps(events, 0)
    if len(a_g) >= 5 and len(b_g) >= 5:
        ks, p = ks_2samp(a_g, b_g)
        ks = float(ks)
    else:
        ks, p = float("nan"), float("nan")
    probe = _probe_auc(events, T_BUCKETS, 123)
    return ks, float(p), probe


def _recall_expected(y, s, t=0.01):
    """R19: czulosc w konwencji oczekiwanego budzetu (blok remisow na progu dzielony ulamkowo)."""
    y = np.asarray(y, float)
    s = np.asarray(s, float)
    ben, atk = np.sort(s[y == 0])[::-1], s[y == 1]
    if len(ben) == 0 or len(atk) == 0:
        return 0.0
    budget = t * len(ben)
    k = int(np.floor(budget))
    thr = ben[min(k, len(ben) - 1)]
    above = float((ben > thr).sum())
    eq = float((ben == thr).sum())
    p = (budget - above) / eq if eq else 0.0
    p = min(max(p, 0.0), 1.0)
    return float(((atk > thr) + p * (atk == thr)).mean())


def _eval(seed, K, timing="det", sim=None):
    """sim: opcjonalny generator (seed, K, timing) -> (twins, nbr, events); R18 podaje
    tu warianty z exp_r18_stealth. Domyslnie generator dotychczasowy."""
    torch.manual_seed(seed)
    import os as _os

    _split = _os.environ.get("R19_SPLIT", "victim")  # R19-C: victim (domyslnie) albo cascade
    _cids = None
    if _split == "cascade":
        assert sim is None, "R19-C: podzial po kaskadach tylko z generatorem dotychczasowym"
        twins, nbr, events, _cids = _simulate_stealth(seed, K, timing, return_cids=True)
    elif _split == "joint":  # R20: cids takze z generatora R18 (emp2)
        twins, nbr, events, _cids = (sim or _simulate_stealth)(seed, K, timing, return_cids=True)
    else:
        twins, nbr, events = (sim or _simulate_stealth)(seed, K, timing)
    LAST_EVENTS[:] = events
    recv_b, sent_b = _index_traffic(events)
    # R9-A-E1: est (glowny) + oracle (kontrola jawna)
    X1, Xc, _y = _features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    X1o, Xco, _y = _features(events, nbr, recv_b, sent_b, seed, rhythm_mode="oracle")
    Xco_c = _compa_features(events)
    from exp_cascade import is_consistent, is_consistent_abs

    est = estimated_rhythm(events)
    # rhythm_only (est): 1.0 = poza rytmem estymowanym; NaN bez historii (LGBM ok)
    Xro = np.array(
        [
            [(1.0 - est[i]) if est[i] == est[i] else float("nan")]
            for i in range(len(events))
        ],
        dtype=np.float32,
    )
    Xro_o = np.array(
        [
            [
                0.0
                if (
                    is_consistent_abs(s, b, T_BUCKETS, seed)
                    if WEEKS > 1
                    else is_consistent(s, b, seed)
                )
                else 1.0
            ]
            for s, _v, b, _l in events
        ],
        dtype=np.float32,
    )
    idx = {t: i for i, t in enumerate(twins)}
    n = len(twins)
    y = np.array([e[3] for e in events], dtype=np.float32)
    # R11-A1: podzial po ofiarach, ale przy WEEKS>1 ocena wylacznie na
    # tygodniu ataku (tygodnie 1-2 = historia dla cech)
    tr, te = split_events(events, seed, split=_split, weeks=WEEKS, t_week=T_BUCKETS, cids=_cids)
    hist = history_mask(events, weeks=WEEKS, t_week=T_BUCKETS)
    out = {}
    # R11-A1: kontrola time_only — LightGBM na samym numerze kubełka
    Xt = np.array([[float(e[2])] for e in events], dtype=np.float32)
    cto = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        Xt[tr], y[tr]
    )
    sto = cto.predict_proba(Xt[te])[:, 1]
    out["time_only"] = (roc_auc_score(y[te], sto), _recall_at_fpr(y[te], sto))
    if _os.environ.get("R19_EXPSENS") == "1":
        out["time_only@exp"] = (roc_auc_score(y[te], sto), _recall_expected(y[te], sto))
    # R11-A4: warianty bez bitu rytmu (kolumna 1) — teza T1 (sygnal
    # odbiorczy) bez bitu rytmu, ktory po R11-A2/A3 nosi silny sygnal
    X1_nr = np.delete(X1, 1, axis=1)
    Xc_nr = np.delete(Xc, 1, axis=1)
    _extra = []
    if _os.environ.get("R19_COMPA_W") == "1":  # R19-B: COMPA z oknem W=2
        from exp_cascade_sweep import _compa_window_features

        _extra = [("compa_w", np.hstack([Xco_c, _compa_window_features(events, W=2)]))]
    if _os.environ.get("R21_ABLATE") == "1":  # R21-A/B: ablacja cech kontekstu (Xc = f1 + burst, recency, prop)
        _extra += [
            ("ctx_nofresh", np.delete(Xc, 5, axis=1)),
            ("ctx_nowave", np.delete(Xc, [4, 6], axis=1)),
            ("fresh_bit", Xc[:, [5]]),
        ]
        _wk = ~history_mask(events, weeks=WEEKS, t_week=T_BUCKETS)
        _yy = np.array([e[3] for e in events])
        R21_DIAG.clear()
        R21_DIAG.update(
            fresh_att=float(Xc[_wk & (_yy == 1), 5].mean()) if (_wk & (_yy == 1)).any() else float("nan"),
            fresh_ben=float(Xc[_wk & (_yy == 0), 5].mean()) if (_wk & (_yy == 0)).any() else float("nan"),
        )
    if _os.environ.get("R23_INCR") == "1":  # R23: detektory przyrostowe (cechy + numer kubelka)
        _cw = dict(_extra).get("compa_w")
        _extra += [
            ("ctx_t", np.hstack([Xc, Xt])),
            ("fresh_t", np.hstack([Xc[:, [5]], Xt])),
            ("hop1_t", np.hstack([X1, Xt])),
        ]
        if _cw is not None:
            _extra += [("compa_w_t", np.hstack([_cw, Xt]))]
    for tag, X in _extra + [
        ("compa", Xco_c),
        ("tab_ctx", Xc),
        ("tab_ctx_oracle", Xco),
        ("tab_ctx_norhythm", Xc_nr),
        ("tab_1hop", X1),
        ("tab_1hop_oracle", X1o),
        ("tab_1hop_norhythm", X1_nr),
        ("rhythm_only", Xro),
        ("rhythm_only_oracle", Xro_o),
    ]:
        # R11: n_jobs=1 — przy 10 rownoleglych workerach domyslne n_jobs=-1
        # (wszystkie rdzenie) powodowalo OMP-thrash (load ~270 na 32 vCPU)
        c = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
            X[tr], y[tr]
        )
        s = c.predict_proba(X[te])[:, 1]
        out[tag] = (roc_auc_score(y[te], s), _recall_at_fpr(y[te], s))
        if _os.environ.get("R19_EXPSENS") == "1":
            out[tag + "@exp"] = (out[tag][0], _recall_expected(y[te], s))
    if _os.environ.get("R22_NOGNN") == "1":  # R22: bez GNN (domyslnie GNN liczony jak dotad)
        oa, ob, oea, oeb, nha, nhb = _tc_stats(events, seed)
        ks, kp, probe = _timing_stats(events)
        return out, int(y.sum()), len(y), (oa, ob, oea, oeb, nha, nhb), ks, kp, probe
    Xn = _node_features(events, nbr, idx, n, recv_b, sent_b, tr=tr | hist)
    s_idx = torch.tensor([idx[e[0]] for e in events])
    v_idx = torch.tensor([idx[e[1]] for e in events])
    # torch: NaN rytmu estymowanego imputowany neutralnie (0.5); LGBM widzi NaN
    X1_t = np.array(X1, np.float32)
    X1_t[:, 1] = np.nan_to_num(X1_t[:, 1], nan=0.5)
    ef = torch.tensor(X1_t, dtype=torch.float32)
    efo = torch.tensor(X1o, dtype=torch.float32)
    yt = torch.tensor(y)
    tr_t = torch.tensor(tr)
    te_t = torch.tensor(te)
    pb = _event_batches(events, idx)

    def _tgn(_ef, epochs=EPOCHS):
        # R11-A4: edge_dim z cech faktycznie uzywanych (norhythm ma o 1 mniej)
        m = TemporalGNN(Xn.shape[1], _ef.shape[1])
        opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4)
        lossf = nn.BCEWithLogitsLoss()
        for _ in range(epochs):
            m.train()
            opt.zero_grad()
            loss = lossf(m(Xn, pb, n, _ef, s_idx, v_idx)[tr_t], yt[tr_t])
            loss.backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            return torch.sigmoid(m(Xn, pb, n, _ef, s_idx, v_idx))[te_t].numpy()

    sg = _tgn(ef)
    out["gnn_temporal"] = (roc_auc_score(y[te], sg), _recall_at_fpr(y[te], sg))
    if _os.environ.get("R19_EXPSENS") == "1":
        out["gnn_temporal@exp"] = (out["gnn_temporal"][0], _recall_expected(y[te], sg))
    sgo = _tgn(efo)
    out["gnn_temporal_oracle"] = (roc_auc_score(y[te], sgo), _recall_at_fpr(y[te], sgo))
    ef_nr = torch.tensor(np.delete(X1_t, 1, axis=1), dtype=torch.float32)
    sgn = _tgn(ef_nr)
    out["gnn_temporal_norhythm"] = (
        roc_auc_score(y[te], sgn),
        _recall_at_fpr(y[te], sgn),
    )
    oa, ob, oea, oeb, nha, nhb = _tc_stats(events, seed)
    ks, kp, probe = _timing_stats(events)
    return out, int(y.sum()), len(y), (oa, ob, oea, oeb, nha, nhb), ks, kp, probe


LAST_EVENTS = []  # R18: zdarzenia ostatniego _eval (diagnostyka tygodnia ataku)
R21_DIAG = {}  # R21: odsetek swiezosci nadawcy (atak / tlo) w tygodniu ataku


def _run_block(timing, K):
    """R9: jeden blok (timing, K) — wszystkie seedy; wyniki do partial CSV."""
    acc = {}
    na = nt = 0
    tc_acc = {
        k: []
        for k in (
            "off_att_oracle",
            "off_ben_oracle",
            "off_att_est",
            "off_ben_est",
            "no_hist_att",
            "no_hist_ben",
        )
    }
    ks_l, pr_l = [], []
    perseed_block = []
    for seed in SEEDS:
        res, na, nt, tcs, ks, kp, probe = _eval(seed, K, timing)
        print(f"    [{timing} K={K}] seed {seed} done", flush=True)
        for kk, vv in zip(
            (
                "off_att_oracle",
                "off_ben_oracle",
                "off_att_est",
                "off_ben_est",
                "no_hist_att",
                "no_hist_ben",
            ),
            tcs,
        ):
            tc_acc[kk].append(vv)
        ks_l.append(ks)
        pr_l.append(probe)
        for k, (a, r) in res.items():
            perseed_block.append([timing, K, seed, k, round(a, 4), round(r, 4)])
            acc.setdefault(k, {"a": [], "r": []})
            acc[k]["a"].append(a)
            acc[k]["r"].append(r)
    rows = [
        [
            timing,
            K,
            k,
            round(float(np.mean(v["a"])), 4),
            round(float(np.mean(v["r"])), 4),
        ]
        for k, v in acc.items()
    ]
    tc_row = [timing, K] + [
        round(float(np.mean(tc_acc[k])), 4)
        for k in (
            "off_att_oracle",
            "off_ben_oracle",
            "off_att_est",
            "off_ben_est",
            "no_hist_att",
            "no_hist_ben",
        )
    ]
    timing_row = [
        timing,
        K,
        round(float(np.nanmean(ks_l)), 4),
        round(float(np.mean(pr_l)), 4),
    ]
    return rows, tc_row, timing_row, perseed_block, na, nt


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--worker",
        default=None,
        help="R9: 'timing,K' — liczy jeden blok do partial CSV",
    )
    ap.add_argument(
        "--merge",
        action="store_true",
        help="R9: scala partial CSV do standardowych plikow",
    )
    args = ap.parse_args()
    torch.set_num_threads(2)

    if args.worker:
        timing, K = args.worker.split(",")
        K = int(K)
        rows, tc_row, timing_row, perseed_block, na, nt = _run_block(timing, K)
        part = (
            RESULTS
            / f"exp_cascade_stealth_part_{timing}_{K}{'_weeks%d' % WEEKS if WEEKS > 1 else ''}.csv"
        )
        with part.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["kind", "timing", "K", "model", "auc", "recall_fpr1"])
            for r in rows:
                w.writerow(["res"] + r)
            w.writerow(["tc"] + tc_row)
            w.writerow(["timing_stats"] + timing_row)
            for r in perseed_block:
                w.writerow(["perseed"] + r)
        lab = "blast" if K == 999 else f"K={K}"
        print(f"  [worker {timing}/{lab}] ataki~{na}/{nt} -> {part}", flush=True)
        return

    if args.merge:
        import glob

        parts = sorted(
            glob.glob(
                str(
                    RESULTS
                    / f"exp_cascade_stealth_part_*{'_weeks%d' % WEEKS if WEEKS > 1 else ''}.csv"
                )
            )
        )
        rows, tc_rows, timing_rows, perseed = [], [], [], []
        for p in parts:
            with open(p, encoding="utf-8") as f:
                for r in csv.reader(f):
                    if not r:
                        continue
                    if r[0] == "res":
                        rows.append(r[1:6])
                    elif r[0] == "tc":
                        tc_rows.append(r[1:9])
                    elif r[0] == "timing_stats":
                        timing_rows.append(r[1:5])
                    elif r[0] == "perseed":
                        perseed.append(r[1:7])
        out = (
            RESULTS
            / f"exp_cascade_stealth{'_weeks%d' % WEEKS if WEEKS > 1 else ''}.csv"
        )
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["timing", "K", "model", "auc", "recall_fpr1"])
            w.writerows(rows)
        out_tc = (
            RESULTS
            / f"exp_cascade_stealth_tc{'_weeks%d' % WEEKS if WEEKS > 1 else ''}.csv"
        )
        with out_tc.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "timing",
                    "K",
                    "off_rhythm_attacks",
                    "off_rhythm_benign",
                    "off_rhythm_attacks_est",
                    "off_rhythm_benign_est",
                    "no_history_attacks",
                    "no_history_benign",
                ]
            )
            w.writerows(tc_rows)
        out_t = (
            RESULTS
            / f"exp_cascade_stealth_timing{'_weeks%d' % WEEKS if WEEKS > 1 else ''}.csv"
        )
        with out_t.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["timing", "K", "ks_mean", "probe_auc"])
            w.writerows(timing_rows)
        out_ps = (
            RESULTS
            / f"exp_cascade_stealth{'_weeks%d' % WEEKS if WEEKS > 1 else ''}_perseed.csv"
        )
        with out_ps.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["timing", "K", "seed", "model", "auc", "recall_fpr1"])
            w.writerows(perseed)
        print(f"[stealth-merge] {len(parts)} parts -> {out} (+tc/timing/perseed)")
        return

    rows = []
    tc_rows = []
    perseed = []
    timing_rows = []
    for timing in ("det", "emp"):
        for K in K_GRID:
            rows_b, tc_row, timing_row, perseed_block, na, nt = _run_block(timing, K)
            rows.extend(rows_b)
            tc_rows.append(tc_row)
            timing_rows.append(timing_row)
            perseed.extend(perseed_block)
            lab = "blast" if K == 999 else f"K={K}"
            print(
                f"  [{timing}] {lab} (ataki~{na}/{nt}): "
                + " | ".join(f"{r[2]} auc={r[3]:.3f} r1={r[4]:.3f}" for r in rows_b),
                flush=True,
            )
    out = RESULTS / "exp_cascade_stealth.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timing", "K", "model", "auc", "recall_fpr1"])
        w.writerows(rows)
    out_tc = RESULTS / "exp_cascade_stealth_tc.csv"
    with out_tc.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "timing",
                "K",
                "off_rhythm_attacks",
                "off_rhythm_benign",
                "off_rhythm_attacks_est",
                "off_rhythm_benign_est",
                "no_history_attacks",
                "no_history_benign",
            ]
        )
        w.writerows(tc_rows)
    out_t = RESULTS / "exp_cascade_stealth_timing.csv"
    with out_t.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timing", "K", "ks_mean", "probe_auc"])
        w.writerows(timing_rows)
    print(
        f"\n[stealth] -> {out}\n[stealth-tc] -> {out_tc}\n[stealth-timing] -> {out_t}"
    )
    out_ps = RESULTS / "exp_cascade_stealth_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timing", "K", "seed", "model", "auc", "recall_fpr1"])
        w.writerows(perseed)
    print(f"[stealth-perseed] -> {out_ps}")


if __name__ == "__main__":
    main()
