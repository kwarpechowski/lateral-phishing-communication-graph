"""R7-A1 REWRITE (2026-11-15): real-time protocol on Enron - TRUE background clock.

IMPORTANT PROVENANCE NOTE (per review R7 rule): the original Round-5 script that
produced the manuscript's Tab. 6 (exp_cascade_realtime_*.csv) was never committed
and is not recoverable. This file is a FROM-SCRATCH rewrite by the review agent,
not the original code; every number it produces must be treated as a fresh
computation and the manuscript updated to match (numbers from committed code only).

Protocol (per the manuscript's real-time protocol description + review fixes R7-A2):
- Buckets: 6-hour buckets over the TRUE background clock, axis TRIMMED to the
  corpus activity window 1998-01-01 .. 2002-12-31 (review A2: the untrimmed axis
  spans bogus Date headers - 1980 defaults, 2044 typos - inflating the axis to
  ~93,520 buckets; the trimmed axis is ~7,247).
- Benign: REAL messages at their true buckets (matched benign: a sample of real
  events, true times preserved, size = BENIGN_RATIO x attack events, so benign
  and attack differ ONLY in temporal pattern, on real edges).
- Attack: injected cascades on real contact edges (matched design), timing
  variants: naive blast / stealthy det (one send per bucket, stride 1) /
  stealthy emp (send gaps drawn from the sender's own real gap distribution in
  the trimmed background).
- R7-A2 FIX: cascade start buckets are sampled PROPORTIONALLY TO BACKGROUND
  DENSITY (never from empty buckets); the attack-in-empty-background fraction
  is measured and reported per seed.
- Detectors: 1-hop features, hand-crafted receiving-side context, COMPA-style
  volumetric, temporal GNN; controls: full time permutation (context + GNN),
  which keeps the multiset of times and the co-occurrence structure but breaks
  the time-content coupling.
- Metrics: AUC, sensitivity@FPR1%, KS gap statistic + injection probe (in-run).

Usage: python experiments/exp_cascade_realtime_enron.py [--rezym blast|stealthy]
Output: results/exp_cascade_realtime_enron.csv + ..._perseed.csv
"""

from __future__ import annotations

import csv
import email
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from email.utils import parsedate_to_datetime
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"
ENRON = Path(
    os.environ.get(
        "ENRON_MAILDIR",
        str(
            Path(__file__).resolve().parents[3]
            / "projects/personalized-phishing-defense/code/data/enron/maildir"
        ),
    )
)

from exp_cascade import TemporalGNN, _index_traffic, _node_features, _recall_at_fpr  # noqa: E402
from exp_cascade_sweep import _compa_features  # noqa: E402

# ---- protokol: os czasu ----
WIN_START = datetime(1998, 1, 1, tzinfo=timezone.utc)
WIN_END = datetime(2003, 1, 1, tzinfo=timezone.utc)  # exclusive
BUCKET_SECONDS = 6 * 3600

# ---- graf / atak (spojne z exp_cascade_enron) ----
CORE_MIN_DEG = 2
CORE_CAP = 2000
MIN_SENT = 5
N_CASCADES = 25
MAX_HOPS = 3
MAX_FANOUT = 10
P_INFECT = 0.6
WINDOW = 2
BENIGN_RATIO = 3
EPOCHS = 80
SEEDS = list(range(8))


def _true_bucket(dt) -> int:
    """6-hour bucket index over the TRIMMED true axis; -1 = outside window."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    if dt < WIN_START or dt >= WIN_END:
        return -1
    return int((dt - WIN_START).total_seconds() // BUCKET_SECONDS)


def _parse_one(f):
    """Parse a single maildir file -> list[(frm, r, bucket)]; -1 bucket = outside window."""
    try:
        msg = email.message_from_bytes(f.read_bytes())
        frm = str(msg.get("From") or "").strip().lower()
        to = str(msg.get("To") or "") + "," + str(msg.get("Cc") or "")
        date = msg.get("Date")
        if not frm or "@" not in frm or not date:
            return []
        b = _true_bucket(parsedate_to_datetime(str(date)))
        if b < 0:
            return [(frm, None, -1)]
        return [
            (frm, r.strip().lower(), b)
            for r in to.split(",")
            if "@" in r and r.strip().lower() != frm
        ]
    except Exception:
        return []


def parse_enron():
    """Real contact graph + TRUE-time events from the trimmed maildir stream.

    Threaded pass over the maildir (single-threaded parsing of 500k files
    takes hours on Windows); the parsed stream is cached to JSON next to
    the maildir so restarts are instant."""
    import json
    from concurrent.futures import ThreadPoolExecutor

    cache = ENRON.parent / "enron_realtime_parse.json"
    if cache.exists():
        blob = json.loads(cache.read_text(encoding="utf-8"))
        sent = defaultdict(list)
        for s, rs in blob["sent"].items():
            sent[s] = [(r, b) for r, b in rs]
        n_files = blob["n_files"]
        n_dropped = blob["n_dropped"]
        print(
            f"[rt-enron] cache hit {cache} (files={n_files}, dropped={n_dropped})",
            flush=True,
        )
    else:
        paths = [f for f in ENRON.rglob("*") if f.is_file()]
        n_files = len(paths)
        n_dropped = 0
        sent = defaultdict(list)
        print(f"[rt-enron] threaded parse of {n_files} files...", flush=True)
        with ThreadPoolExecutor(max_workers=24) as ex:
            for out in ex.map(_parse_one, paths, chunksize=256):
                for frm, r, b in out:
                    if b == -1:
                        n_dropped += 1
                    else:
                        sent[frm].append((r, b))
        cache.write_text(
            json.dumps(
                {
                    "sent": {s: v for s, v in sent.items()},
                    "n_files": n_files,
                    "n_dropped": n_dropped,
                }
            ),
            encoding="utf-8",
        )
        print(f"[rt-enron] cached parse -> {cache}", flush=True)
    sent = {s: v for s, v in sent.items() if len(v) >= MIN_SENT}
    print(
        f"[rt-enron] senders after MIN_SENT: {len(sent)}, events: {sum(len(v) for v in sent.values())}",
        flush=True,
    )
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
    print(
        f"[rt-enron] senders in core: {len(sent)}, events after restriction: {sum(len(v) for v in sent.values())}",
        flush=True,
    )
    sent = {s: v for s, v in sent.items() if len(v) >= MIN_SENT}
    n_events = sum(len(v) for v in sent.values())
    n_buckets = int((WIN_END - WIN_START).total_seconds() // BUCKET_SECONDS)
    print(
        f"[rt-enron] files={n_files} dropped_out_of_window={n_dropped} "
        f"core={len(core)} real_events={n_events} axis_buckets={n_buckets}",
        flush=True,
    )
    return nbr, sent, n_buckets


def _background_density(sent, n_buckets):
    """Background activity per bucket over the trimmed axis (for start sampling)."""
    dens = np.zeros(n_buckets, dtype=np.int64)
    for v in sent.values():
        for _r, b in v:
            dens[b] += 1
    return dens


def _gap_pools(sent):
    """Per-sender empirical gap distributions from the trimmed background."""
    pools = {}
    global_pool = []
    for s, v in sent.items():
        bs = sorted(b for _r, b in v)
        gaps = [b2 - b1 for b1, b2 in zip(bs, bs[1:]) if b2 > b1]
        if gaps:
            pools[s] = gaps
            global_pool.extend(gaps)
    return pools, (global_pool or [1])


def _past_contacts(sent):
    """R8: przygotowanie do przyczynowych kontaktow ataku.
    sender -> (ndarray posortowanych kubełkow, lista odbiorcow wg kubełka).
    past_recipients(u, b) = unikalni odbiorcy u z kubełkow STRICTLY < b."""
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
    """R9-A-E2: dawni adresaci nosiciela z liczbami wiadomosci STRICTLY przed
    kubelkiem b (wagi losowania adresatow wariantu adaptive_bounded)."""
    entry = hist.get(u)
    if entry is None:
        return {}
    bs, rs = entry
    idx = int(np.searchsorted(bs, b, side="left"))
    cnt = {}
    for r in rs[:idx]:
        cnt[r] = cnt.get(r, 0) + 1
    return cnt


def _events(
    nbr,
    sent,
    dens,
    pools,
    glob_pool,
    n_buckets,
    seed,
    stealth_k=None,
    timing="det",
    attack_mode="causal",
    horizon=28,
    delays=None,
    stats=None,
):
    """Real benign (sampled, TRUE times) + injected cascades (density-sampled starts).

    R8 (generator artifact fix): the attack targets are drawn ONLY from the
    carrier's causal contacts — recipients the carrier actually wrote to
    STRICTLY BEFORE the attack bucket (no future contacts). attack_mode:
    * "causal" (default) - past-recipients targeting, emp/det schedule as before;
    * "adaptive" - additionally every attack send lands in a bucket where the
      carrier was historically active (its own real send buckets), and the
      recipients are past contacts at that bucket;
    * "adaptive_unbounded" - jak "adaptive" (nazwa jawna od R9-A-E2: nosiciel
      losuje przyszle kubełki aktywnosci BEZ limitu czasu od otrzymania);
    * "adaptive_bounded" (R9-A-E2) - nosiciel wysyla w swoich NAJBLIZSZYCH
      stealth_k aktywnych kubełkach po otrzymaniu, w horyzoncie <= horizon
      kubełkow (28 = 7 dni); brak aktywnosci w horyzoncie = brak wysylki;
      adresaci losowani z dawnych kontaktow z waga proporcjonalna do liczby
      wczesniejszych wiadomosci.
    delays/stats (opcjonalne) zbieraja opoznienia otrzymanie->wysylka oraz
    licznik nosicieli bez aktywnosci w horyzoncie."""
    rng = np.random.default_rng(seed)
    senders = sorted(sent)
    hist = _past_contacts(sent)
    p = dens.astype(np.float64)
    p = p / p.sum()

    def sample_start(max_span):
        hi = n_buckets - max_span
        while True:
            b = int(rng.choice(n_buckets, p=p))
            if b < hi:
                return b

    def _active_buckets(u, lo):
        bs = hist.get(u, (np.array([], dtype=np.int64), []))[0]
        return bs[bs >= lo]

    max_span = MAX_HOPS + 40  # zapas na odstepy emp
    casc = []
    seeds0 = [senders[i] for i in rng.permutation(len(senders))[:N_CASCADES]]
    for s0 in seeds0:
        t0 = sample_start(max_span)
        if stealth_k is None:  # BLAST: caly hop w jednym kubelku
            infected = {s0}
            frontier = [s0]
            for hop in range(MAX_HOPS):
                nxt = []
                bucket = t0 + hop
                for u in frontier:
                    # R8: tylko przyczynowi adresaci (kontakty sprzed kubełka wysylki)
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
        else:  # STEALTHY: <=K wyslan/nosiciela
            infected = {s0}
            frontier = [(s0, t0)]
            for _hop in range(MAX_HOPS):
                nxt = []
                for u, tu in frontier:
                    if stats is not None:
                        stats["carriers"] = stats.get("carriers", 0) + 1
                    if attack_mode == "adaptive_bounded":
                        # R9-A-E2: najblizsze aktywne kubełki w horyzoncie H
                        act = _active_buckets(u, tu + 1)
                        act = act[act <= tu + horizon]
                        if len(act) == 0:
                            if stats is not None:
                                stats["silent"] = stats.get("silent", 0) + 1
                            continue
                        picks = sorted(act[:stealth_k])
                        # adresat wazony liczba wczesniejszych wiadomosci
                        # (jedna wysylka na kubeł aktywnosci, jak w SNAP)
                        for b in picks:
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
                        # kazde wyslanie w kubelku, w ktorym nosiciel realnie
                        # byl aktywny (wlasne kubełki nadawcy >= momentu infekcji)
                        act = _active_buckets(u, tu + 1)
                        if len(act) == 0:
                            continue
                        picks = rng.choice(
                            act, size=min(stealth_k, len(act)), replace=False
                        )
                        tg_all = sorted(
                            {
                                v
                                for b in picks
                                for v in _past_recipients(hist, u, int(b))
                            }
                        )
                        rng.shuffle(tg_all)
                        sent_n = 0
                        for v in tg_all:
                            if v in infected or sent_n >= stealth_k:
                                continue
                            bucket = int(picks[sent_n % len(picks)])
                            casc.append((u, v, bucket, 1))
                            if delays is not None:
                                delays.append(bucket - tu)
                            sent_n += 1
                            if rng.random() < P_INFECT:
                                infected.add(v)
                                nxt.append((v, bucket))
                        continue
                    # R8: adresaci przyczynowi - kontakty nabyte DO momentu
                    # infekcji (tu+1); konserwatywny podzbor kontaktow sprzed
                    # kazdego z pozniejszych wyslan (wysylki sa w kubełkach >= tu)
                    tg = _past_recipients(hist, u, tu + 1)
                    rng.shuffle(tg)
                    if timing == "det":
                        # deterministyczny harmonogram: rowne odstepy
                        # (jeden wysyl na kolejny kubel)
                        gaps = [0] + [1] * stealth_k
                    else:
                        # emp: odstepy z wlasnego rozkladu tla nadawcy
                        pool = pools.get(u, glob_pool)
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
    # --- matched benign: proba REALNYCH zdarzen w prawdziwych czasach ---
    all_real = [(s, r, b) for s, v in sent.items() for (r, b) in v]
    pick = rng.integers(0, len(all_real), size=BENIGN_RATIO * len(casc))
    benign = [(all_real[i][0], all_real[i][1], all_real[i][2], 0) for i in pick]
    events = casc + benign
    rng.shuffle(events)
    return events, len(casc)


def _attack_diagnostics(casc, sent, hist, week_buckets=28):
    """R8: diagnostyki generatora ataku.
    new_recipient_share: odsetek wysylan ataku do odbiorcow, do ktorych nosiciel
    NIE pisal wczesniej (przed kubelkiem zdarzenia) - artefakt z r8 review;
    inactive_sender_share: odsetek zdarzen ataku od nosicieli bez realnej
    wysylki w poprzednim tygodniu (week_buckets kubełkow 6h)."""
    if not casc:
        return 0.0, 0.0
    new_r, inactive = 0, 0
    last_send = {}
    for s, v in sent.items():
        last_send[s] = max(b for _r, b in v)
    first_send = {}
    for s, v in sent.items():
        first_send[s] = min(b for _r, b in v)
    for u, v, b, _l in casc:
        past = set(_past_recipients(hist, u, b))
        if v not in past:
            new_r += 1
        sends = [bb for _r, bb in sent.get(u, [])]
        if not any(b - week_buckets <= bb <= b for bb in sends):
            inactive += 1
    n = len(casc)
    return new_r / n, inactive / n


def _empty_background_fraction(casc, dens):
    """R7-A2: odsetek zdarzen ataku w kubelkach bez ZADNEGO ruchu tla w oknie +-W."""
    live = dens > 0
    n = len(dens)
    empty = 0
    for _s, _v, b, _l in casc:
        lo, hi = max(0, b - WINDOW), min(n, b + WINDOW + 1)
        if not live[lo:hi].any():
            empty += 1
    return empty / max(1, len(casc))


def _features(events, nbr, recv_b, sent_b):
    """X_1hop, X_ctx - przyczynowosc zdarzeniowa (jak exp_cascade_enron)."""
    n = len(events)
    X1 = [None] * n
    Xc = [None] * n
    r_pref, s_pref = defaultdict(set), defaultdict(set)
    order = sorted(range(n), key=lambda i: (events[i][2], i))
    for i in order:
        s, v, b, _lab = events[i]
        cs = nbr.get(v, set())
        deg_v, deg_s = len(cs), len(nbr.get(s, set()))
        f1 = [1.0 if s in cs else 0.0, float(deg_v), float(deg_s)]
        recent_recv = set(r_pref.get(b, ()))
        recent_sent = set(s_pref.get(b, ()))
        for bb in range(max(0, b - WINDOW), b):
            recent_recv |= recv_b.get(bb, set())
            recent_sent |= sent_b.get(bb, set())
        burst = len((cs - {s}) & recent_recv) / max(1, deg_v)
        sender_recency = 1.0 if s in recent_recv else 0.0
        prop = len((cs - {s}) & recent_sent) / max(1, deg_v)
        Xc[i] = f1 + [burst, sender_recency, prop]
        X1[i] = f1
        r_pref[b].add(v)
        s_pref[b].add(s)
    return np.array(X1, np.float32), np.array(Xc, np.float32)


def _per_bucket(events, idx, chunk=64):
    by_b = {}
    for i, e in enumerate(events):
        by_b.setdefault(e[2], []).append(i)
    pb = []
    for b in sorted(by_b):
        g = by_b[b]
        for c in range(0, len(g), chunk):
            part = g[c : c + chunk]
            sb = torch.tensor([idx[events[i][0]] for i in part])
            vb = torch.tensor([idx[events[i][1]] for i in part])
            pb.append((b, sb, vb, part))
    return pb


def _train_temporal(Xn, pb, n, ef, s_idx, v_idx, yt, tr_t, te_t, y, te, seed):
    torch.manual_seed(seed)
    m = TemporalGNN(Xn.shape[1], ef.shape[1])
    opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4)
    lossf = nn.BCEWithLogitsLoss()
    for _ in range(EPOCHS):
        m.train()
        opt.zero_grad()
        loss = lossf(m(Xn, pb, n, ef, s_idx, v_idx)[tr_t], yt[tr_t])
        loss.backward()
        opt.step()
    m.eval()
    with torch.no_grad():
        s = torch.sigmoid(m(Xn, pb, n, ef, s_idx, v_idx))[te_t].numpy()
    if R18 and not np.all(np.isfinite(s)):
        # R18-E: wynikiem bloku sa kolumny gestosci; rozbiezny GNN zapisany jako NaN
        return float("nan"), float("nan")
    return roc_auc_score(y[te], s), _recall_at_fpr(y[te], s)


def _timing_stats(events):
    from scipy.stats import ks_2samp
    from exp_injection_probe import _gaps, _probe_auc

    a_g, _ = _gaps(events, 1)
    b_g, _ = _gaps(events, 0)
    if len(a_g) >= 5 and len(b_g) >= 5:
        ks, p = ks_2samp(a_g, b_g)
        ks = float(ks)
    else:
        ks, p = float("nan"), float("nan")
    probe = _probe_auc(
        events, N_BUCKETS_CONST := int(max(e[2] for e in events)) + 1, 123
    )
    return ks, float(p), probe


_PROFILE = os.environ.get("RT_PROFILE", "") == "1"


def _pt(stage, t0):
    if _PROFILE:
        print(f"  [prof] {stage}: {time.time() - t0:.1f}s", flush=True)


# R18-E: instrumentacja gestosci tla (wypelniane w run(), nie zmienia wynikow)
R18 = "--r18" in sys.argv
LAST_DIAG = {}
if R18 and __name__ == "__main__":
    from r18_env import ensure_hashseed

    ensure_hashseed()


def _density_diag(events, te, n_buckets):
    """R18-E: liczby ataku/tla i gestosc tla w zbiorze ocenianym (protokol matched-core)."""
    ben_b = [e[2] for e in events if e[3] == 0]
    n_att = sum(1 for e in events if e[3] == 1)
    n_act = len(set(ben_b))
    return {
        "n_attack": n_att,
        "n_benign": len(ben_b),
        "axis_buckets": int(n_buckets),
        "bg_msgs_per_bucket_axis": round(len(ben_b) / n_buckets, 4),
        "bg_msgs_per_bucket_active": round(len(ben_b) / n_act, 4) if n_act else 0.0,
        "n_neg_test": int(sum(1 for e, t in zip(events, te) if t and e[3] == 0)),
    }


def run(
    nbr, sent, dens, pools, glob_pool, n_buckets, seed, stealth_k=None, timing="det"
):
    _t = time.time()
    events, n_att = _events(
        nbr, sent, dens, pools, glob_pool, n_buckets, seed, stealth_k, timing
    )
    empty_frac = _empty_background_fraction([e for e in events if e[3] == 1], dens)
    nodes = sorted({e[0] for e in events} | {e[1] for e in events})
    idx = {t: i for i, t in enumerate(nodes)}
    n = len(nodes)
    recv_b, sent_b = _index_traffic(events)
    X1, Xc = _features(events, nbr, recv_b, sent_b)
    y = np.array([e[3] for e in events], dtype=np.float32)
    vics = sorted({e[1] for e in events})
    rng = np.random.default_rng(seed)
    te_v = set(np.array(vics)[rng.permutation(len(vics))[: max(1, len(vics) // 3)]])
    te = np.array([e[1] in te_v for e in events])
    LAST_DIAG.clear()
    LAST_DIAG.update(_density_diag(events, te, n_buckets))
    _pt("events+features", _t)
    _t = time.time()
    tr = ~te
    out = {}
    for name, X in (
        ("tab_1hop", X1),
        ("tab_ctx", Xc),
        ("compa", _compa_features(events)),
    ):
        c = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
            X[tr], y[tr]
        )
        s = c.predict_proba(X[te])[:, 1]
        out[name] = (roc_auc_score(y[te], s), _recall_at_fpr(y[te], s))
    _pt("lgbm-3", _t)
    _t = time.time()
    # kontrola FULL-PERMUTATION czasu (zachowuje multizbior czasow i ko-wystepowanie):
    perm = rng.permutation(len(events))
    ev_shuf = [
        (events[i][0], events[i][1], events[perm[i]][2], events[i][3])
        for i in range(len(events))
    ]
    X1s, Xcs = _features(ev_shuf, nbr, *_index_traffic(ev_shuf))
    cs = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        Xcs[tr], y[tr]
    )
    ss = cs.predict_proba(Xcs[te])[:, 1]
    out["tab_ctx_fullperm"] = (roc_auc_score(y[te], ss), _recall_at_fpr(y[te], ss))
    # temporal GNN + kontrola tasowanego czasu
    _pt("ctx-fullperm", _t)
    _t = time.time()
    Xn = _node_features(events, nbr, idx, n, recv_b, sent_b, tr=tr)
    s_idx = torch.tensor([idx[e[0]] for e in events])
    v_idx = torch.tensor([idx[e[1]] for e in events])
    ef = torch.tensor(X1, dtype=torch.float32)
    yt, tr_t, te_t = torch.tensor(y), torch.tensor(tr), torch.tensor(te)
    pb = _per_bucket(events, idx)
    out["gnn_temporal"] = _train_temporal(
        Xn, pb, n, ef, s_idx, v_idx, yt, tr_t, te_t, y, te, seed
    )
    pb_s = _per_bucket(ev_shuf, idx)
    out["gnn_temporal_fullperm"] = _train_temporal(
        Xn, pb_s, n, ef, s_idx, v_idx, yt, tr_t, te_t, y, te, seed
    )
    _pt("gnn-2", _t)
    _t = time.time()
    ks, kp, probe = _timing_stats(events)
    _pt("probe", _t)
    return out, n, len(events), n_att, empty_frac, ks, probe


def main():
    if "--merge" in sys.argv:
        # tryb --merge: zlacz pliki seed* -> standardowe CSV (perseed + agregat)
        files = sorted(RESULTS.glob("exp_cascade_realtime_enron_seed*.csv"))
        rows = []
        for p in files:
            with p.open(encoding="utf-8") as f:
                rows.extend(list(csv.DictReader(f)))
        if not rows:
            print("[rt-enron] brak plikow seed*", flush=True)
            return
        with (RESULTS / "exp_cascade_realtime_enron_perseed.csv").open(
            "w", newline=""
        ) as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "regime",
                    "timing",
                    "seed",
                    "detector",
                    "auc",
                    "sens_fpr1",
                    "attack_empty_bg",
                    "ks_gaps",
                    "probe",
                ]
            )
            for r in rows:
                w.writerow(
                    [
                        r["regime"],
                        r["timing"],
                        r["seed"],
                        r["detector"],
                        r["auc"],
                        r["sens_fpr1"],
                        r.get("attack_empty_bg", ""),
                        r.get("ks_gaps", ""),
                        r.get("probe", ""),
                    ]
                )
        agg = {}
        for r in rows:
            k = (r["regime"], r["timing"], r["detector"])
            agg.setdefault(k, {"auc": [], "r1": []})
            agg[k]["auc"].append(float(r["auc"]))
            agg[k]["r1"].append(float(r["sens_fpr1"]))
        with (RESULTS / "exp_cascade_realtime_enron.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["regime", "timing", "detector", "auc", "sens_fpr1", "std_auc"])
            for (regime, timing, det), v in sorted(agg.items()):
                w.writerow(
                    [
                        regime,
                        timing,
                        det,
                        round(float(np.mean(v["auc"])), 4),
                        round(float(np.mean(v["r1"])), 4),
                        round(float(np.std(v["auc"])), 4),
                    ]
                )
        print(
            f"[rt-enron] merge ok: {len(files)} plikow seed, "
            f"{len(rows)} wierszy perseed",
            flush=True,
        )
        return

    if not ENRON.exists():
        print(f"[rt-enron] brak maildira {ENRON}")
        return
    t0 = time.time()
    print("[rt-enron] parsowanie maildira (TRUE clock, trimmed window)...", flush=True)
    nbr, sent, n_buckets = parse_enron()
    dens = _background_density(sent, n_buckets)
    pools, glob_pool = _gap_pools(sent)
    print(f"[rt-enron] active buckets: {int((dens > 0).sum())}/{n_buckets}", flush=True)
    only = None
    if "--rezym" in sys.argv:
        only = sys.argv[sys.argv.index("--rezym") + 1]
    one_seed = None
    if "--seed" in sys.argv:
        one_seed = int(sys.argv[sys.argv.index("--seed") + 1])
        torch.set_num_threads(int(os.environ.get("TORCH_THREADS", "4")))
    variants = [("blast", None, "det"), ("stealthy", 2, "det"), ("stealthy", 2, "emp")]
    agg, perseed = {}, []
    diag_rows = []
    seeds = [one_seed] if one_seed is not None else SEEDS
    for regime, sk, timing in variants:
        if only and regime != only:
            continue
        print(f"=== [rt-enron] {regime}/{timing} ===", flush=True)
        for seed in seeds:
            res, nn_, ne, na, ef_, ks, probe = run(
                nbr,
                sent,
                dens,
                pools,
                glob_pool,
                n_buckets,
                seed,
                stealth_k=sk,
                timing=timing,
            )
            diag_rows.append([regime, timing, seed] + list(LAST_DIAG.values()))
            for k, (a, r) in res.items():
                agg.setdefault((regime, timing, k), {"auc": [], "r1": []})
                agg[(regime, timing, k)]["auc"].append(a)
                agg[(regime, timing, k)]["r1"].append(r)
                perseed.append(
                    [
                        regime,
                        timing,
                        seed,
                        k,
                        round(a, 4),
                        round(r, 4),
                        round(ef_, 4),
                        round(ks, 3),
                        round(probe, 3),
                    ]
                )
            print(
                f"  [{regime}/{timing}] seed={seed} nodes={nn_} ev={ne} att={na} "
                f"emptyBg={ef_:.3f} KS={ks:.2f} probe={probe:.2f} "
                + " | ".join(f"{k}={v[0]:.3f}/{v[1]:.3f}" for k, v in res.items()),
                flush=True,
            )

    RESULTS.mkdir(exist_ok=True)
    if R18:
        # R18-E: osobne pliki; istniejace wyniki nie sa nadpisywane
        tag = f"_seed{one_seed}" if one_seed is not None else (f"_{only}" if only else "")
        with (RESULTS / f"r18_matchedcore_enron{tag}_perseed.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["regime", "timing", "seed", "detector", "auc", "sens_fpr1",
                        "attack_empty_bg", "ks_gaps", "probe"])
            w.writerows(perseed)
        with (RESULTS / f"r18_matchedcore_enron{tag}_density.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["regime", "timing", "seed", "n_attack", "n_benign", "axis_buckets",
                        "bg_msgs_per_bucket_axis", "bg_msgs_per_bucket_active", "n_neg_test"])
            w.writerows(diag_rows)
        print(f"[r18-E] enron{tag} -> r18_matchedcore_enron{tag}_*.csv", flush=True)
        return
    if one_seed is not None:
        # tryb --seed: zapis wierszy per-seed (sklada je --merge)
        out = RESULTS / f"exp_cascade_realtime_enron_seed{one_seed}.csv"
        with out.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "regime",
                    "timing",
                    "seed",
                    "detector",
                    "auc",
                    "sens_fpr1",
                    "attack_empty_bg",
                    "ks_gaps",
                    "probe",
                ]
            )
            w.writerows(perseed)
        print(f"[rt-enron] seed {one_seed} done -> {out.name}", flush=True)
        return
    suffix = f"_{only}" if only else ""
    with (RESULTS / f"exp_cascade_realtime_enron{suffix}.csv").open(
        "w", newline=""
    ) as f:
        w = csv.writer(f)
        w.writerow(["regime", "timing", "detector", "auc", "sens_fpr1"])
        for (regime, timing, k), v in sorted(agg.items()):
            w.writerow(
                [
                    regime,
                    timing,
                    k,
                    round(float(np.mean(v["auc"])), 4),
                    round(float(np.mean(v["r1"])), 4),
                    round(float(np.std(v["auc"])), 4),
                ]
            )
    with (RESULTS / f"exp_cascade_realtime_enron{suffix}_perseed.csv").open(
        "w", newline=""
    ) as f:
        w = csv.writer(f)
        w.writerow(
            [
                "regime",
                "timing",
                "seed",
                "detector",
                "auc",
                "sens_fpr1",
                "attack_empty_bg",
                "ks_gaps",
                "probe",
            ]
        )
        w.writerows(perseed)
    print(
        f"[rt-enron] done in {time.time() - t0:.0f}s -> exp_cascade_realtime_enron{suffix}.csv",
        flush=True,
    )


if __name__ == "__main__":
    main()
