"""R8-A2: real-time protocol with FULL background density on SNAP temporal
graphs (true timestamps): CollegeMsg and email-Eu-core-temporal.

Same protocol as exp_cascade_realtime_enron_full.py (see R8_A1_WINDOW_POLICY.md),
applied to the SNAP temporal streams: the detectors' history is the FULL real
edge stream at its true 6-hour buckets plus the injected attack events;
evaluation = attack events + BENIGN_RATIO x attack real messages (matched
sample); features event-causal over the full merged stream; temporal GNN
(TemporalGNNFull) over the full stream with loss on labeled events only;
controls: full time permutation of the entire merged stream; timing emp draws
send gaps from the same stream.

Data (at the source, SNAP/Stanford, public):
- CollegeMsg: Plexus et al. 2006, college-msg.txt.gz (u, v, unix epoch).
- email-Eu-core-temporal: Paranjape et al. 2017 (u, v, unix epoch).

Usage:
  python exp_cascade_realgraphs_temporal.py --dataset college --seed 0 --rezym blast
  python exp_cascade_realgraphs_temporal.py --merge

Output: results/exp_cascade_realgraphs_temporal{,_perseed}.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"
GRAPHS = CODE / "data" / "realgraphs"

from exp_cascade import _index_traffic, _node_features, _recall_at_fpr  # noqa: E402
from exp_cascade_sweep import _compa_features  # noqa: E402
from exp_cascade_realtime_enron_full import (  # noqa: E402
    _compa_features_full,
    _features_full,
    _hop_features_all,
    _per_bucket_full,
    _train_temporal_full,
    TemporalGNNFull,
)
from exp_cascade_realtime_enron import (  # noqa: E402
    _empty_background_fraction,
    _timing_stats,
)

BUCKET_SECONDS = 6 * 3600
CORE_MIN_DEG = 2
CORE_CAP = 2000
MIN_SENT = 5
N_CASCADES = 25
MAX_HOPS = 3
MAX_FANOUT = 10
P_INFECT = 0.6
BENIGN_RATIO = 3
EPOCHS = 80
SEEDS = list(range(10))
WINDOW = 2

FILES = {
    "college": GRAPHS / "college.txt",
    "eu_temporal": GRAPHS / "eu_temporal.txt",
}


def parse_snap_temporal(path: Path):
    """sender -> [(recipient, bucket)] over the stream's OWN time span
    (bucket 0 = first timestamp; true relative clock)."""
    ts = []
    edges = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) < 3:
                continue
            u, v, t = p[0], p[1], int(p[2])
            if u == v:
                continue
            ts.append(t)
            edges.append((u, v, t))
    t0 = min(ts)
    t_max = max(ts) - t0
    n_buckets = int(t_max // BUCKET_SECONDS) + 1
    sent = defaultdict(list)
    for u, v, t in edges:
        sent[u].append((v, int((t - t0) // BUCKET_SECONDS)))
    sent = {s: v for s, v in sent.items() if len(v) >= MIN_SENT}
    # core graph
    nbr_full = defaultdict(set)
    for s, v in sent.items():
        for r, _b in v:
            nbr_full[s].add(r)
            nbr_full[r].add(s)
    deg = {a: len(ns) for a, ns in nbr_full.items() if len(ns) >= CORE_MIN_DEG}
    core = set(sorted(deg, key=deg.get, reverse=True)[:CORE_CAP])
    nbr = {a: (nbr_full[a] & core) for a in core}
    nbr = {a: ns for a, ns in nbr.items() if ns}
    core = set(nbr)
    sent = {
        s: [(r, b) for (r, b) in vv if r in core] for s, vv in sent.items() if s in core
    }
    sent = {s: v for s, v in sent.items() if len(v) >= MIN_SENT}
    n_events = sum(len(v) for v in sent.values())
    print(
        f"[rt-snap] {path.name}: core={len(sent)} senders, real_events="
        f"{n_events}, axis_buckets={n_buckets}",
        flush=True,
    )
    return nbr, sent, n_buckets


def _density(sent, n_buckets):
    d = np.zeros(n_buckets, dtype=np.int64)
    for v in sent.values():
        for _r, b in v:
            d[b] += 1
    return d


def _gap_pools(sent):
    pools = {}
    glob = []
    for s, v in sent.items():
        bs = sorted(b for _r, b in v)
        gaps = [b2 - b1 for b1, b2 in zip(bs, bs[1:]) if b2 > b1]
        if gaps:
            pools[s] = gaps
            glob.extend(gaps)
    return pools, (glob or [1])


def _past_contacts(sent):
    """R8: sender -> (ndarray posortowanych kubełkow, odbiorcy wg kubełka)."""
    hist = {}
    for u, ev in sent.items():
        ev_sorted = sorted(ev, key=lambda x: x[1])
        hist[u] = (
            np.array([b for _r, b in ev_sorted], dtype=np.int64),
            [r for r, _b in ev_sorted],
        )
    return hist


def _past_recipients(hist, u, b):
    entry = hist.get(u)
    if entry is None:
        return []
    bs, rs = entry
    idx = int(np.searchsorted(bs, b, side="left"))
    if idx == 0:
        return []
    out, seen = [], set()
    for r in rs[:idx]:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def _past_recipient_counts(hist, u, b):
    """R9-A-E2: dawni adresaci nosiciela z liczbami wiadomości STRICTLY przed
    kubelkiem b (wagi losowania adresatów wariantu adaptive_bounded)."""
    entry = hist.get(u)
    if entry is None:
        return {}
    bs, rs = entry
    idx = int(np.searchsorted(bs, b, side="left"))
    cnt: dict = {}
    for r in rs[:idx]:
        cnt[r] = cnt.get(r, 0) + 1
    return cnt


def _attack_diagnostics(attacks, sent, hist, week_buckets=28):
    """R8: new_recipient_share (wysylki do nie-dawnych adresatow) i
    inactive_sender_share (nosiciel bez realnej wysylki w poprz. tygodniu)."""
    if not attacks:
        return 0.0, 0.0
    new_r, inactive = 0, 0
    for u, v, b, _l in attacks:
        past = set(_past_recipients(hist, u, b))
        if v not in past:
            new_r += 1
        sends = [bb for _r, bb in sent.get(u, [])]
        if not any(b - week_buckets <= bb <= b for bb in sends):
            inactive += 1
    n = len(attacks)
    return new_r / n, inactive / n


def _attacks(
    nbr,
    sent,
    dens,
    pools,
    glob,
    n_buckets,
    seed,
    stealth_k,
    timing,
    attack_mode="causal",
    horizon=28,
    delays=None,
    stats=None,
):
    """R8 (generator artifact fix): cele ataku TYLKO z przyczynowych kontaktow
    nosiciela (odbiorcy, do ktorych pisal STRICTLY PRZED kubelkiem wysylki —
    bez relacji z przyszlosci). attack_mode:
    * 'causal' — adresaci przyczynowi, harmonogram det/emp;
    * 'adaptive'/'adaptive_unbounded' — dodatkowo kazda wysylka w kubelku, w
      ktorym nosiciel realnie byl aktywny (wlasne kubełki nadawcy, bez limitu
      czasu od otrzymania wiadomosci), odbiorcy przeszli;
    * 'adaptive_bounded' (R9-A-E2) — nosiciel wysyla w swoich NAJBLIZSZYCH
      stealth_k aktywnych kubełkach po otrzymaniu wiadomosci, w horyzoncie
      <= horizon kubełkow (domyslnie 28 = 7 dni); jesli w horyzoncie nie ma
      zadnej aktywnosci — NIE wysyla; adresaci losowani sposrod dawnych
      kontaktow z waga proporcjonalna do liczby wczesniejszych wiadomosci.
    delays (opcjonalna lista) zbiera opoznienia otrzymanie->wysylka (kubełki)
    wszystkich zdarzen ataku wariantow adaptacyjnych."""
    rng = np.random.default_rng(seed)
    senders = sorted(sent)
    hist = _past_contacts(sent)
    p = dens.astype(np.float64)
    p = p / p.sum()
    max_span = MAX_HOPS + 40
    casc = []

    def sample_start():
        hi = n_buckets - max_span
        while True:
            b = int(rng.choice(n_buckets, p=p))
            if b < hi:
                return b

    def _active_buckets(u, lo):
        bs = hist.get(u, (np.array([], dtype=np.int64), []))[0]
        return bs[bs >= lo]

    for s0 in [senders[i] for i in rng.permutation(len(senders))[:N_CASCADES]]:
        t0 = sample_start()
        if stealth_k is None:  # blast
            infected = {s0}
            frontier = [s0]
            for hop in range(MAX_HOPS):
                nxt = []
                bucket = t0 + hop
                for u in frontier:
                    tg = _past_recipients(hist, u, bucket)
                    rng.shuffle(tg)
                    for v in tg[:MAX_FANOUT]:
                        if v in infected:
                            continue
                        casc.append((u, v, bucket, 1))
                        if rng.random() < P_INFECT:
                            infected.add(v)
                            nxt.append(v)
                frontier = nxt
                if not frontier:
                    break
        else:  # stealthy
            infected = {s0}
            frontier = [(s0, t0)]
            for _hop in range(MAX_HOPS):
                nxt = []
                for u, tu in frontier:
                    if stats is not None:
                        stats["carriers"] = stats.get("carriers", 0) + 1
                    if attack_mode == "adaptive_bounded":
                        # R9-A-E2: najblizsze aktywne kubełki w horyzoncie
                        act = _active_buckets(u, tu + 1)
                        act = act[act <= tu + horizon]
                        if len(act) == 0:
                            if stats is not None:
                                stats["silent"] = stats.get("silent", 0) + 1
                            continue  # brak aktywnosci w horyzoncie — nie wysyla
                        picks = sorted(act[:stealth_k])
                        for b in picks:
                            # adresat wazony liczba wczesniejszych wiadomosci
                            cnt = _past_recipient_counts(hist, u, int(b))
                            cand = [r for r in cnt if r not in infected]
                            if not cand:
                                continue
                            w = np.array([cnt[r] for r in cand], dtype=float)
                            v = cand[int(rng.choice(len(cand), p=w / w.sum()))]
                            casc.append((u, v, int(b), 1))
                            if delays is not None:
                                delays.append(int(b) - tu)
                            if rng.random() < P_INFECT:
                                infected.add(v)
                                nxt.append((v, int(b)))
                        continue
                    if attack_mode in ("adaptive", "adaptive_unbounded"):
                        act = _active_buckets(u, tu + 1)
                        if len(act) == 0:
                            continue
                        picks = sorted(
                            rng.choice(
                                act, size=min(stealth_k, len(act)), replace=False
                            )
                        )
                        for b in picks:
                            # R8: jeden odbiorca na kubel aktywnosci nosiciela,
                            # wylacznie z kontaktow PRZED tym kubelkiem
                            tg = _past_recipients(hist, u, int(b))
                            rng.shuffle(tg)
                            for v in tg:
                                if v in infected:
                                    continue
                                casc.append((u, v, int(b), 1))
                                if delays is not None:
                                    delays.append(int(b) - tu)
                                if rng.random() < P_INFECT:
                                    infected.add(v)
                                    nxt.append((v, int(b)))
                                break
                        continue
                    tg = _past_recipients(hist, u, tu + 1)
                    rng.shuffle(tg)
                    if timing == "det":
                        gaps = [0] + [1] * stealth_k
                    else:
                        pool = pools.get(u, glob)
                        gaps = [0] + [
                            pool[int(rng.integers(len(pool)))] for _ in range(stealth_k)
                        ]
                    cum = np.cumsum(gaps)
                    sent_n = 0
                    for v in tg:
                        if v in infected or sent_n >= stealth_k:
                            continue
                        bucket = tu + int(cum[sent_n])
                        if bucket >= n_buckets:
                            break
                        casc.append((u, v, int(bucket), 1))
                        sent_n += 1
                        if rng.random() < P_INFECT:
                            infected.add(v)
                            nxt.append((v, int(bucket)))
                frontier = nxt
                if not frontier:
                    break
    return casc


def run_full(
    nbr,
    sent,
    dens,
    pools,
    glob,
    n_buckets,
    seed,
    stealth_k=None,
    timing="det",
    attack_mode="causal",
    horizon=28,
):
    rng = np.random.default_rng(seed)
    delays = []  # R9-A-E2: opoznienia otrzymanie->wysylka (kubełki 6h)
    a_stats: dict = {}
    attacks = _attacks(
        nbr,
        sent,
        dens,
        pools,
        glob,
        n_buckets,
        seed,
        stealth_k,
        timing,
        attack_mode=attack_mode,
        horizon=horizon,
        delays=delays,
        stats=a_stats,
    )
    hist = _past_contacts(sent)
    new_r, inact = _attack_diagnostics(attacks, sent, hist)
    all_real = [(s, r, b) for s, v in sent.items() for (r, b) in v]
    pick = rng.integers(0, len(all_real), size=BENIGN_RATIO * len(attacks))
    eval_real_keys = {(all_real[i][0], all_real[i][1], all_real[i][2]) for i in pick}
    stream = [(s, r, b, 0) for s, v in sent.items() for (r, b) in v]
    stream.extend(attacks)
    eval_pos = set()
    for i, (s, v, b, lab) in enumerate(stream):
        if lab == 1 or (s, v, b) in eval_real_keys:
            eval_pos.add(i)
    pos_sorted = sorted(eval_pos)
    y = np.array([stream[i][3] for i in pos_sorted], dtype=np.float32)
    vics = sorted({stream[i][1] for i in eval_pos})
    te_v = set(np.array(vics)[rng.permutation(len(vics))[: max(1, len(vics) // 3)]])
    te = np.array([stream[i][1] in te_v for i in pos_sorted])
    tr = ~te

    X1, Xc = _features_full(stream, eval_pos, nbr)
    out = {}
    for name, X in (
        ("tab_1hop", X1),
        ("tab_ctx", Xc),
        ("compa", _compa_features_full(stream, eval_pos)),
    ):
        c = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
            X[tr], y[tr]
        )
        s = c.predict_proba(X[te])[:, 1]
        out[name] = (roc_auc_score(y[te], s), _recall_at_fpr(y[te], s))

    perm = rng.permutation(len(stream))
    ev_shuf = [
        (stream[i][0], stream[i][1], stream[perm[i]][2], stream[i][3])
        for i in range(len(stream))
    ]
    _X1s, Xcs = _features_full(ev_shuf, eval_pos, nbr)
    cs = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        Xcs[tr], y[tr]
    )
    ss = cs.predict_proba(Xcs[te])[:, 1]
    out["tab_ctx_fullperm"] = (roc_auc_score(y[te], ss), _recall_at_fpr(y[te], ss))

    nodes = sorted({e[0] for e in stream} | {e[1] for e in stream})
    idx = {t: i for i, t in enumerate(nodes)}
    n = len(nodes)
    recv_b, sent_b = _index_traffic(stream)
    tr_stream = np.zeros(len(stream), dtype=bool)
    for k, p in enumerate(pos_sorted):
        if tr[k]:
            tr_stream[p] = True
    Xn = _node_features(stream, nbr, idx, n, recv_b, sent_b, tr=tr_stream)
    ef_all = torch.tensor(_hop_features_all(stream, nbr), dtype=torch.float32)
    s_idx = torch.tensor([idx[e[0]] for e in stream])
    v_idx = torch.tensor([idx[e[1]] for e in stream])
    pb = _per_bucket_full(stream, idx)
    yt = torch.tensor(y)
    lab_pos = torch.tensor(pos_sorted)
    a, r = _train_temporal_full(
        Xn,
        pb,
        n,
        ef_all,
        s_idx,
        v_idx,
        yt,
        torch.tensor(tr),
        torch.tensor(te),
        lab_pos,
        y,
        te,
        seed,
    )
    out["gnn_temporal"] = (a, r)
    pb_s = _per_bucket_full(ev_shuf, idx)
    a2, r2 = _train_temporal_full(
        Xn,
        pb_s,
        n,
        ef_all,
        s_idx,
        v_idx,
        yt,
        torch.tensor(tr),
        torch.tensor(te),
        lab_pos,
        y,
        te,
        seed,
    )
    out["gnn_temporal_fullperm"] = (a2, r2)

    empty_frac = _empty_background_fraction(attacks, dens)
    ks, _p, probe = _timing_stats([stream[i] for i in pos_sorted])
    bg_pb = float(dens.sum()) / max(1, n_buckets)
    delay_days = np.array(delays, dtype=float) * 6.0 / 24.0
    delay_stats = {
        "n_sends": len(delay_days),
        "delay_median_days": float(np.median(delay_days))
        if len(delay_days)
        else float("nan"),
        "delay_p90_days": float(np.quantile(delay_days, 0.9))
        if len(delay_days)
        else float("nan"),
        "delay_max_days": float(delay_days.max()) if len(delay_days) else float("nan"),
        "silent_carriers_frac": (
            a_stats.get("silent", 0) / max(1, a_stats.get("carriers", 0))
            if a_stats.get("carriers")
            else float("nan")
        ),
    }
    return (
        out,
        len(attacks),
        len(stream),
        empty_frac,
        ks,
        probe,
        bg_pb,
        new_r,
        inact,
        delay_stats,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="college", choices=["college", "eu_temporal"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument(
        "--rezym",
        default="blast",
        choices=[
            "blast",
            "stealthy",
            "adaptive",
            "adaptive_unbounded",
            "adaptive_bounded",
        ],
    )
    ap.add_argument("--timing", default="det", choices=["det", "emp"])
    ap.add_argument(
        "--horizon",
        type=int,
        default=28,
        help="R9-A-E2: horyzont adaptive_bounded (kubelki 6h)",
    )
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()

    if args.merge:
        merge()
        return

    nbr, sent, n_buckets = parse_snap_temporal(FILES[args.dataset])
    dens = _density(sent, n_buckets)
    pools, glob = _gap_pools(sent)
    attack_mode = "causal"
    horizon = 28
    if args.rezym in (
        "adaptive",
        "adaptive_unbounded",
    ):  # R8: bez limitu czasu od otrzymania
        stealth_k, timing, attack_mode = 2, "emp", "adaptive_unbounded"
    elif args.rezym == "adaptive_bounded":  # R9-A-E2: horyzont <= 7 dni
        stealth_k, timing, attack_mode, horizon = (
            2,
            "emp",
            "adaptive_bounded",
            args.horizon,
        )
    elif args.rezym == "blast":
        stealth_k, timing = None, args.timing
    else:
        stealth_k, timing = 2, args.timing
    (
        out,
        n_att,
        n_stream,
        empty_frac,
        ks,
        probe,
        bg_pb,
        new_r,
        inact,
        dstat,
    ) = run_full(
        nbr,
        sent,
        dens,
        pools,
        glob,
        n_buckets,
        args.seed,
        stealth_k,
        timing,
        attack_mode,
        horizon=horizon,
    )
    fname = RESULTS / (
        f"exp_cascade_realgraphs_temporal_{args.dataset}_"
        f"{args.rezym}_{timing}_seed{args.seed}.csv"
    )
    with fname.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "dataset",
                "regime",
                "timing",
                "seed",
                "detector",
                "auc",
                "sens_fpr1",
                "n_attack",
                "n_stream",
                "bg_msgs_per_bucket",
                "attack_empty_bg",
                "ks_gaps",
                "probe",
                "new_recipient_share",
                "inactive_sender_share",
                "delay_n_sends",
                "delay_median_days",
                "delay_p90_days",
                "delay_max_days",
                "silent_carriers_frac",
            ]
        )
        for k, (auc, r1) in sorted(out.items()):
            w.writerow(
                [
                    args.dataset,
                    args.rezym,
                    timing,
                    args.seed,
                    k,
                    round(float(auc), 4),
                    round(float(r1), 4),
                    n_att,
                    n_stream,
                    round(bg_pb, 1),
                    round(empty_frac, 4),
                    round(ks, 4),
                    round(probe, 4),
                    round(new_r, 4),
                    round(inact, 4),
                    dstat["n_sends"],
                    round(dstat["delay_median_days"], 2),
                    round(dstat["delay_p90_days"], 2),
                    round(dstat["delay_max_days"], 2),
                    round(dstat["silent_carriers_frac"], 4),
                ]
            )
    print(f"[rt-snap] -> {fname}", flush=True)


def merge():
    files = sorted(RESULTS.glob("exp_cascade_realgraphs_temporal_*_seed*.csv"))
    rows = []
    for p in files:
        with p.open(encoding="utf-8") as f:
            rows.extend(list(csv.DictReader(f)))
    if not rows:
        print("[rt-snap] brak plikow", flush=True)
        return
    per = RESULTS / "exp_cascade_realgraphs_temporal_perseed.csv"
    cols = [
        "dataset",
        "regime",
        "timing",
        "seed",
        "detector",
        "auc",
        "sens_fpr1",
        "n_attack",
        "n_stream",
        "bg_msgs_per_bucket",
        "attack_empty_bg",
        "ks_gaps",
        "probe",
    ]
    with per.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    agg = {}
    for r in rows:
        k = (r["dataset"], r["regime"], r["timing"], r["detector"])
        agg.setdefault(k, {"auc": [], "r1": []})
        agg[k]["auc"].append(float(r["auc"]))
        agg[k]["r1"].append(float(r["sens_fpr1"]))
    out = RESULTS / "exp_cascade_realgraphs_temporal.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "dataset",
                "regime",
                "timing",
                "detector",
                "auc",
                "sens_fpr1",
                "std_auc",
                "n_seeds",
            ]
        )
        for (ds, reg, tim, det), v in sorted(agg.items()):
            w.writerow(
                [
                    ds,
                    reg,
                    tim,
                    det,
                    round(float(np.mean(v["auc"])), 4),
                    round(float(np.mean(v["r1"])), 4),
                    round(float(np.std(v["auc"])), 4),
                    len(v["auc"]),
                ]
            )
    print(f"[rt-snap] merge -> {per} + {out}", flush=True)


if __name__ == "__main__":
    main()
