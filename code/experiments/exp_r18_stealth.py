"""R18-A i R18-B (prerejestracja: experiments/R18_PREREG.md, zaakceptowana 51a20c3).

R18-A — warianty harmonogramu ataku skrytego na grafie studyjnym:
  det        — odstepy deterministyczne (tu+1+sent), zawijanie modulo tydzien (jak dotad)
  det_nowrap — j.w., wysylka za koncem tygodnia ataku odrzucana
  emp        — pula odstepow z osobnego pilota tla o jednostajnych kubełkach
               (exp_cascade_stealth._benign_gap_pool), pierwszy odstep 0, zawijanie (jak dotad)
  emp_g0     — pula z TLA TEGO PRZEBIEGU (tygodnie historii), pierwszy odstep 0, bez zawijania
  emp2       — pula z tla tego przebiegu, pierwszy odstep z puli (>=1), bez zawijania

R18-B — gestosc tla (BG_MODE):
  legacy   — generator dotychczasowy (exp_cascade_stealth._simulate_stealth), tlo 3 x n_att
  ratio:R  — tlo = R x n_ref, n_ref = liczba zdarzen ataku harmonogramu det (to samo ziarno i K)
  fixed    — tlo = 3 x n_ref(blast det) dla ziarna, to samo dla kazdego K

Doprecyzowanie implementacyjne (zapisane w R18_PREREG.md przed wynikami): poza trybem legacy
tlo jest generowane PRZED atakiem (osobny strumien losowy, seed+9001), aby pula odstepow emp2
mogla pochodzic z tygodni historii tego samego tla. Dlatego liczebnosc tla odnosi sie do n_ref
(atak det), a nie do liczby zdarzen ataku danego wariantu; faktyczna proporcja jest zapisywana.

Uzycie:
  python exp_r18_stealth.py --worker det,2,ratio:3      # jeden blok -> results/r18_stealth_part_*.csv
  python exp_r18_stealth.py --merge                      # -> results/r18_stealth*.csv
  python exp_r18_stealth.py --plan A|B                   # wypisuje liste blokow do uruchomienia
Ziarna: R18_SEEDS (domyslnie 20 = 0..19; pilot np. R18_SEEDS=2).
"""

from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

import exp_cascade_stealth as ST  # noqa: E402
from exp_cascade import T_BUCKETS, WEEKS, OFF_RHYTHM_FRAC, _contact_graph  # noqa: E402

SEEDS = list(range(int(os.environ.get("R18_SEEDS", "20"))))
TIMINGS_A = ["det", "det_nowrap", "emp", "emp_g0", "emp2"]
K_GRID = [1, 2, 3, 5, 999]
BG_B = ["ratio:3", "ratio:10", "ratio:30", "fixed"]
TIMINGS_B = ["det", "emp2"]
MIN_SENDER_GAPS = 5  # pula per nadawca od 5 odstepow, inaczej globalna (jak na grafach realnych)
BG_STREAM = 9001

DIAG = {}  # diagnostyka ostatniej symulacji


def _benign(rng, twins, nbr, n_bg, seed):
    """Tlo jak w exp_cascade_stealth (WEEKS>1): rytm nadawcy 85/15, slot losowany raz,
    tydzien jednostajnie z WEEKS. Zwraca liste zdarzen (u, w, bucket, 0)."""
    from graph.build_temporal_overlay import weekly_active

    actives = {b: [] for b in range(T_BUCKETS)}
    inactive = {b: [] for b in range(T_BUCKETS)}
    for tt in twins:
        act = weekly_active(tt, T_BUCKETS, seed)
        for slot in range(T_BUCKETS):
            (actives if slot in act else inactive)[slot].append(tt)
    out = []
    for _ in range(n_bg):
        slot = int(rng.integers(T_BUCKETS))
        pool = actives[slot] if rng.random() >= OFF_RHYTHM_FRAC else inactive[slot]
        if not pool:
            continue
        u = pool[int(rng.integers(len(pool)))]
        tg = sorted(nbr.get(u, ()))
        if not tg:
            continue
        w = tg[int(rng.integers(len(tg)))]
        out.append((u, w, int(rng.integers(WEEKS)) * T_BUCKETS + slot, 0))
    return out


def _history_pools(bg):
    """Pule odstepow z tygodni historii (0..WEEKS-2) tla tego przebiegu: per nadawca + globalna."""
    wk0 = (WEEKS - 1) * T_BUCKETS
    by_s = defaultdict(list)
    for u, _w, b, _l in bg:
        if b < wk0:
            by_s[u].append(b)
    per, glob = {}, []
    for u, bs in by_s.items():
        bs.sort()
        g = [b2 - b1 for b1, b2 in zip(bs, bs[1:]) if b2 > b1]
        glob.extend(g)
        if len(g) >= MIN_SENDER_GAPS:
            per[u] = g
    return per, (glob or [1])


def _n_attack_det(seed, K):
    """Liczba zdarzen ataku harmonogramu det (generator dotychczasowy, to samo ziarno)."""
    _tw, _nb, ev = ST._simulate_stealth(seed, K, "det")
    return sum(1 for e in ev if e[3] == 1)


def simulate(seed, K, timing, bg_mode, return_cids=False):
    """R20: return_cids=True dodaje 4. element -- cascade_id (atak: 0..n-1, tlo: -1)."""
    if bg_mode == "legacy":
        assert timing in ("det", "emp"), "legacy tylko dla det/emp"
        if return_cids:
            tw, nb, ev, cids = ST._simulate_stealth(seed, K, timing, return_cids=True)
        else:
            tw, nb, ev = ST._simulate_stealth(seed, K, timing)
        n_att = sum(1 for e in ev if e[3] == 1)
        DIAG.clear()
        DIAG.update(ST.GEN_DIAG)
        DIAG.update(n_benign=len(ev) - n_att, n_ref=n_att)
        return (tw, nb, ev, cids) if return_cids else (tw, nb, ev)
    twins, nbr = _contact_graph()
    if bg_mode.startswith("ratio:"):
        n_ref = _n_attack_det(seed, K)
        n_bg = int(bg_mode.split(":")[1]) * n_ref
    elif bg_mode == "fixed":
        n_ref = _n_attack_det(seed, 999)
        n_bg = 3 * n_ref
    else:
        raise ValueError(bg_mode)
    bg = _benign(np.random.default_rng(seed + BG_STREAM), twins, nbr, n_bg, seed)
    per_pool, glob_pool = _history_pools(bg)
    pilot_pool = ST._benign_gap_pool(seed) if timing == "emp" else None

    rng = np.random.default_rng(seed)
    week_off = (WEEKS - 1) * T_BUCKETS
    nowrap = timing in ("det_nowrap", "emp_g0", "emp2") or timing.startswith("det_d")
    # R21-B: det_dD -- pierwsza wysylka D kubelkow po zakazeniu (domyslnie 1, jak det)
    delay = int(timing[5:]) if timing.startswith("det_d") else 1
    att = []
    n_wrap = n_same = n_drop = 0
    seeds0 = [twins[i] for i in rng.permutation(len(twins))[: ST.N_CASCADES]]
    att_c = []
    for ci, s0 in enumerate(seeds0):
        # R22: R22_T0MODE=fit -- najdluzsza sciezka kaskady miesci sie w tygodniu (domyslnie orig, bez zmian)
        _mode = os.environ.get("R22_T0MODE", "orig")
        # R23: fit2 -- zakres startu z najdluzszej sciezki kaskady MAX_HOPS*(d+K-1) (poprawka trybu fit z R22)
        _span = {"fit": ST.MAX_HOPS * delay, "fit2": ST.MAX_HOPS * (delay + K - 1)}.get(_mode, ST.MAX_HOPS)
        t0 = int(rng.integers(0, max(1, T_BUCKETS - _span - K)))
        infected = {s0}
        frontier = [(s0, t0 + week_off)]
        for _hop in range(ST.MAX_HOPS):
            nxt = []
            for u, tu in frontier:
                tg = sorted(nbr.get(u, ()))
                rng.shuffle(tg)
                if timing == "emp":
                    pool = pilot_pool
                elif timing in ("emp_g0", "emp2"):
                    pool = per_pool.get(u, glob_pool)
                else:
                    pool = None
                if pool is not None:
                    draws = [pool[int(rng.integers(len(pool)))] for _ in range(K)]
                    gaps = ([0] + draws) if timing in ("emp", "emp_g0") else draws
                    cum = np.cumsum(gaps)
                sent = 0
                for v in tg:
                    if v in infected or sent >= K:
                        continue
                    rel = tu - week_off
                    raw = rel + int(cum[sent]) if pool is not None else rel + delay + sent
                    if raw >= T_BUCKETS:
                        if nowrap:
                            n_drop += 1
                            sent += 1  # budzet wysylki zuzyty, wysylka nie dochodzi do skutku
                            continue
                        n_wrap += 1
                    n_same += raw == rel
                    bucket = raw % T_BUCKETS + week_off
                    att.append((u, v, bucket, 1))
                    att_c.append(ci)
                    sent += 1
                    if rng.random() < ST.P_INFECT:
                        infected.add(v)
                        nxt.append((v, bucket))
            frontier = nxt
            if not frontier:
                break
    events = att + bg
    cids_all = att_c + [-1] * len(bg)
    perm = rng.permutation(len(events))
    events = [events[i] for i in perm]
    cids_all = [cids_all[i] for i in perm]
    n_att = len(att)
    DIAG.clear()
    DIAG.update(
        n_attack=n_att,
        n_benign=len(bg),
        n_ref=n_ref,
        wrap_share=n_wrap / max(1, n_att),
        same_bucket_share=n_same / max(1, n_att),
        n_dropped=n_drop,
        # R22: sredni kubelek ataku i tla tygodnia ataku (wzgledem poczatku tygodnia)
        att_bucket_mean=float(np.mean([e[2] - week_off for e in att])) if att else float("nan"),
        bg_bucket_mean=float(np.mean([e[2] - week_off for e in bg if e[2] >= week_off])) if bg else float("nan"),
    )
    return (twins, nbr, events, cids_all) if return_cids else (twins, nbr, events)


def _week_stats(events):
    """KS odstepow i sonda czasowa liczone WYLACZNIE w tygodniu ataku (R18-A)."""
    from scipy.stats import ks_2samp

    from exp_injection_probe import _gaps, _probe_auc

    wk0 = (WEEKS - 1) * T_BUCKETS
    ev = [e for e in events if e[2] >= wk0]
    a_g, _ = _gaps(ev, 1)
    b_g, _ = _gaps(ev, 0)
    ks = float(ks_2samp(a_g, b_g)[0]) if len(a_g) >= 5 and len(b_g) >= 5 else float("nan")
    try:
        probe = _probe_auc(ev, T_BUCKETS, 123)
    except ValueError:
        probe = float("nan")
    bg_week = sum(1 for e in ev if e[3] == 0)
    return ks, probe, bg_week / T_BUCKETS, sum(1 for e in ev if e[3] == 1) / max(1, len(ev))


def run_block(timing, K, bg_mode):
    perseed, diag = [], []
    for seed in SEEDS:
        sim = lambda s, k, t: simulate(s, k, t, bg_mode)  # noqa: E731
        res, *_rest = ST._eval(seed, K, timing, sim=sim)
        d = dict(DIAG)
        ks_w, probe_w, bg_pb, prev = _week_stats(ST.LAST_EVENTS)
        for k, (a, r) in res.items():
            perseed.append([timing, K, bg_mode, seed, k, round(a, 4), round(r, 4)])
        diag.append(
            [timing, K, bg_mode, seed, d["n_attack"], d["n_benign"], d["n_ref"],
             round(d["wrap_share"], 4), round(d["same_bucket_share"], 4), d["n_dropped"],
             round(ks_w, 4), round(probe_w, 4), round(bg_pb, 3), round(prev, 4)]
        )
        print(f"  [r18 {timing} K={K} {bg_mode}] seed {seed}: "
              + " ".join(f"{k}={v[0]:.3f}" for k, v in res.items()
                         if k in ("compa", "tab_ctx", "gnn_temporal", "time_only"))
              + f" | KSw={ks_w:.2f} att={d['n_attack']} bg={d['n_benign']}", flush=True)
    return perseed, diag


PERSEED_HDR = ["timing", "K", "bg_mode", "seed", "model", "auc", "recall_fpr1"]
DIAG_HDR = ["timing", "K", "bg_mode", "seed", "n_attack", "n_benign", "n_ref", "wrap_share",
            "same_bucket_share", "n_dropped", "ks_attack_week", "probe_attack_week",
            "bg_per_bucket_attack_week", "prevalence_attack_week"]


def plan(block):
    """Lista blokow (timing, K, bg_mode) z prerejestracji."""
    out = []
    if block == "A":
        for K in K_GRID:
            for t in ("det", "emp"):
                out.append((t, K, "legacy"))  # reprodukcja tab. 5.3 + instrumentacja
            for t in TIMINGS_A:
                out.append((t, K, "ratio:3"))
    elif block == "B":
        for K in K_GRID:
            for t in TIMINGS_B:
                for bg in BG_B:
                    if bg == "ratio:3":
                        continue  # policzone w bloku A
                    out.append((t, K, bg))
    return out


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", help="timing,K,bg_mode")
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--plan", choices=["A", "B"])
    a = ap.parse_args()
    torch.set_num_threads(int(os.environ.get("R18_THREADS", "2")))
    if a.plan:
        for t, K, bg in plan(a.plan):
            print(f"{t},{K},{bg}")
        return
    if a.worker:
        t, K, bg = a.worker.split(",")
        perseed, diag = run_block(t, int(K), bg)
        tag = f"{t}_{K}_{bg.replace(':', '')}_s{len(SEEDS)}"
        part = RESULTS / f"r18_stealth_part_{tag}.csv"
        with part.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            for r in perseed:
                w.writerow(["perseed"] + r)
            for r in diag:
                w.writerow(["diag"] + r)
        print(f"[r18] -> {part}", flush=True)
        return
    if a.merge:
        perseed, diag = [], []
        for p in sorted(RESULTS.glob("r18_stealth_part_*.csv")):
            with p.open(encoding="utf-8") as f:
                for r in csv.reader(f):
                    (perseed if r[0] == "perseed" else diag).append(r[1:])
        with (RESULTS / "r18_stealth_perseed.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(PERSEED_HDR)
            w.writerows(perseed)
        with (RESULTS / "r18_stealth_diag.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(DIAG_HDR)
            w.writerows(diag)
        print(f"[r18] merge: {len(perseed)} wierszy perseed, {len(diag)} diag", flush=True)
        return
    ap.print_help()


if __name__ == "__main__":
    from r18_env import ensure_hashseed

    ensure_hashseed()
    main()
