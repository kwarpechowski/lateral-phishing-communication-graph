"""R8-A1: real-time Enron protocol with FULL background density.

Difference vs exp_cascade_realtime_enron.py (the kept "sampled background"
variant): here the detectors' history is the FULL real core stream (all
core messages in the trimmed window, at their true buckets) plus the
injected attack events. Evaluation events are the attack events and a
matched sample of BENIGN_RATIO x attack real messages (labels for
evaluation only - those messages are part of the stream either way).

- Features (1-hop, receiving-side context, COMPA volume) are computed with
  event-causal windows over the FULL merged stream, stored only for the
  evaluation events.
- The temporal GNN processes the FULL merged stream (edge features = the
  1-hop features, which are history-free, computed for every stream event);
  the BCE loss and all metrics use only the labeled evaluation events
  (victim split as before).
- Timing variant emp draws send gaps from the same full stream the
  detectors observe (per-sender real gap pools, as before).
- Controls: full time permutation of the ENTIRE merged stream (features
  and GNN recomputed from the permuted stream), evaluated on the same
  labeled events (labels unchanged, times permuted).
- Reported per seed: mean background messages per bucket seen by the
  detectors, empty-background fraction of attack events, KS gap statistic
  and the purely temporal injection probe.

Usage:
  python exp_cascade_realtime_enron_full.py --seed 0 --rezym blast
  python exp_cascade_realtime_enron_full.py --check-invariance
  python exp_cascade_realtime_enron_full.py --merge

Output: results/exp_cascade_realtime_enron_full{,_perseed}.csv
Policy: see R8_A1_WINDOW_POLICY.md (pre-registered).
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

from exp_cascade import (  # noqa: E402
    TemporalGNN,
    _index_traffic,
    _node_features,
    _recall_at_fpr,
)
from exp_cascade_sweep import _compa_features  # noqa: E402
from exp_cascade_realtime_enron import (  # noqa: E402
    BENIGN_RATIO,
    EPOCHS,
    _background_density,
    _empty_background_fraction,
    _events,
    _gap_pools,
    _per_bucket,
    _timing_stats,
    parse_enron,
)

WINDOW = 2  # causal feature window in buckets (as in the sampled protocol)


class TemporalGNNFull(TemporalGNN):
    """Memory-safe forward for the FULL-density stream (same semantics as
    TemporalGNN: sequential per-bucket memory updates, classification with the
    pre-update state, full BPTT through the memory chain).

    Differences vs the base forward, purely to bound the autograd graph:
    - logits accumulated in a python list and written once with index_copy
      (the base clones the full logits vector per batch: O(batches x N));
    - the per-bucket message aggregation builds only the rows of touched
      receivers (the base allocates an [n x dim] zeros tensor per batch);
    - chunks of 512 co-temporal events per batch (the base uses 64; within a
      bucket the split order was arbitrary anyway, and the memory updates
      per chunk are identical).
    """

    CHUNK = 512

    def forward(self, Xn, batches, n, edge_feat, s_all, v_all):
        M = torch.relu(self.proj(Xn))
        out = []
        for _b, sb, vb, gidx in batches:
            if len(gidx) == 0:
                continue
            e = torch.cat(
                [
                    M[s_all[gidx]],
                    M[v_all[gidx]],
                    M[s_all[gidx]] * M[v_all[gidx]],
                    edge_feat[gidx],
                ],
                dim=1,
            )
            out.append((gidx, self.clf(e).squeeze(1)))
            msg = torch.relu(self.msg(M[sb]))
            rec, inv = torch.unique(vb, return_inverse=True)
            agg = torch.zeros(len(rec), msg.shape[1]).index_add_(0, inv, msg)
            cnt = (
                torch.zeros(len(rec))
                .index_add_(0, inv, torch.ones(len(vb)))
                .clamp(min=1)
                .unsqueeze(1)
            )
            agg = agg / cnt
            rows = self.upd(agg, M[rec])
            M = M.index_copy(0, rec, rows)
        logits = torch.zeros(len(s_all))
        if out:
            gidx = torch.cat([torch.as_tensor(g, dtype=torch.long) for g, _ in out])
            vals = torch.cat([v for _, v in out])
            logits = logits.index_copy(0, gidx, vals)
        return logits


def _per_bucket_full(events, idx, chunk=512):
    return _per_bucket(events, idx, chunk=chunk)


def _hop_features_all(stream, nbr):
    """History-free 1-hop features for EVERY stream event (GNN edge input)."""
    X = np.empty((len(stream), 3), dtype=np.float32)
    deg = {a: len(nbr.get(a, ())) for a in set(nbr)}
    for i, (s, v, _b, _l) in enumerate(stream):
        cs = nbr.get(v, set())
        X[i] = (
            1.0 if s in cs else 0.0,
            float(len(cs)),
            float(deg.get(s, 0)),
        )
    return X


def _features_full(stream, eval_pos, nbr):
    """Event-causal 1-hop/context features over the FULL stream.

    One sweep over the merged stream (sorted by bucket, stable); per-bucket
    participant sets and the strictly-past window state maintained for all
    events; feature vectors stored only at the labeled evaluation positions.
    """
    n = len(stream)
    X1 = [None] * n
    Xc = [None] * n
    recv_b: dict = defaultdict(set)
    sent_b: dict = defaultdict(set)
    r_pref: dict = defaultdict(set)
    s_pref: dict = defaultdict(set)
    order = sorted(range(n), key=lambda i: (stream[i][2], i))
    eval_set = eval_pos if not isinstance(eval_pos, set) else eval_pos
    for i in order:
        s, v, b, _lab = stream[i]
        cs = nbr.get(v, set())
        deg_v, deg_s = len(cs), len(nbr.get(s, ()))
        f1 = [1.0 if s in cs else 0.0, float(deg_v), float(deg_s)]
        if i in eval_set:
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
        recv_b[b].add(v)
        sent_b[b].add(s)
    pos = sorted(eval_set)
    return (
        np.array([X1[i] for i in pos], np.float32),
        np.array([Xc[i] for i in pos], np.float32),
    )


def _compa_features_full(stream, eval_pos):
    """COMPA volumetric features, event-level causality over the FULL stream,
    stored only at the labeled evaluation positions."""
    X = np.asarray(_compa_features(stream), dtype=np.float32)
    return X[sorted(eval_pos)]


def run_full(
    nbr,
    sent,
    dens,
    pools,
    glob_pool,
    n_buckets,
    seed,
    stealth_k=None,
    timing="det",
    benign_ratio=None,
    attack_mode="causal",
    horizon=28,
):
    rng = np.random.default_rng(seed)
    br = benign_ratio or BENIGN_RATIO

    # 1) attack events (density-sampled starts, matched design, as sampled;
    #    R8: attack_mode=causal -> tylko przyczynowi adresaci nosiciela)
    delays = []  # R9-A-E2: opoznienia otrzymanie->wysylka (kubełki 6h)
    a_stats = {}
    att_events, n_att = _events(
        nbr,
        sent,
        dens,
        pools,
        glob_pool,
        n_buckets,
        seed,
        stealth_k,
        timing,
        attack_mode=attack_mode,
        horizon=horizon,
        delays=delays,
        stats=a_stats,
    )
    attacks = [e for e in att_events if e[3] == 1]
    # R8: diagnostyki generatora (przyczynowosc adresatow, aktywnosc nosicieli)
    from exp_cascade_realtime_enron import _attack_diagnostics, _past_contacts

    hist = _past_contacts(sent)
    new_r_share, inactive_share = _attack_diagnostics(attacks, sent, hist)

    # 2) evaluation sample of real messages: BENIGN_RATIO x attacks
    all_real = [(s, r, b) for s, v in sent.items() for (r, b) in v]
    pick = rng.integers(0, len(all_real), size=br * len(attacks))
    eval_real_keys = {(all_real[i][0], all_real[i][1], all_real[i][2]) for i in pick}

    # 3) FULL merged stream: all real events + attack events
    stream = [(s, r, b, 0) for s, v in sent.items() for (r, b) in v]
    stream.extend(attacks)
    eval_pos = set()
    for i, (s, v, b, lab) in enumerate(stream):
        if lab == 1 or (s, v, b) in eval_real_keys:
            eval_pos.add(i)
    pos_sorted = sorted(eval_pos)
    y = np.array([stream[i][3] for i in pos_sorted], dtype=np.float32)

    # victim split over evaluated victims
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

    # full time permutation of the WHOLE stream; features recomputed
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

    # temporal GNN over the FULL stream; loss only on labeled positions
    nodes = sorted({e[0] for e in stream} | {e[1] for e in stream})
    idx = {t: i for i, t in enumerate(nodes)}
    n = len(nodes)
    recv_b, sent_b = _index_traffic(stream)
    # LEAK-AWARE node features: stream degrees computed ONLY from train-labeled
    # evaluation events (as in the sampled protocol; the full background is
    # in the GNN memory and the causal feature windows, not in node degrees).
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
    tr_t = torch.tensor(tr)
    te_t = torch.tensor(te)
    gnn_auc, gnn_r = _train_temporal_full(
        Xn, pb, n, ef_all, s_idx, v_idx, yt, tr_t, te_t, lab_pos, y, te, seed
    )
    out["gnn_temporal"] = (gnn_auc, gnn_r)
    pb_s = _per_bucket_full(ev_shuf, idx)
    gnn_auc_s, gnn_r_s = _train_temporal_full(
        Xn, pb_s, n, ef_all, s_idx, v_idx, yt, tr_t, te_t, lab_pos, y, te, seed
    )
    out["gnn_temporal_fullperm"] = (gnn_auc_s, gnn_r_s)

    empty_frac = _empty_background_fraction(attacks, dens)
    ks, _p, probe = _timing_stats([stream[i] for i in pos_sorted])
    bg_per_bucket = float(dens.sum()) / max(1, n_buckets)
    delay_days = np.array(delays, dtype=float) * 6.0 / 24.0
    delay_stats = {
        "n_sends": len(delay_days),
        "delay_median_days": float(np.median(delay_days))
        if len(delay_days)
        else float("nan"),
        "delay_p90_days": float(np.quantile(delay_days, 0.9))
        if len(delay_days)
        else float("nan"),
        "delay_max_days": float(delay_days.max())
        if len(delay_days)
        else float("nan"),
        "silent_carriers_frac": (
            a_stats.get("silent", 0) / max(1, a_stats.get("carriers", 0))
            if a_stats.get("carriers")
            else float("nan")
        ),
    }
    return (
        out,
        n_att,
        len(stream),
        empty_frac,
        ks,
        probe,
        bg_per_bucket,
        new_r_share,
        inactive_share,
        delay_stats,
    )


def _train_temporal_full(
    Xn, pb, n, ef, s_idx, v_idx, yt, tr_t, te_t, lab_pos, y_np, te_np, seed, epochs=None
):
    """Temporal GNN trained on the FULL stream; BCE loss and metrics only on
    the labeled evaluation positions."""
    torch.manual_seed(seed)
    m = TemporalGNNFull(Xn.shape[1], ef.shape[1])
    opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4)
    lossf = torch.nn.BCEWithLogitsLoss()
    tr_lab = lab_pos[tr_t]
    te_lab = lab_pos[te_t]
    for _ in range(epochs or EPOCHS):
        m.train()
        opt.zero_grad()
        logits = m(Xn, pb, n, ef, s_idx, v_idx)
        loss = lossf(logits[tr_lab], yt[tr_t])
        loss.backward()
        opt.step()
    m.eval()
    with torch.no_grad():
        s = torch.sigmoid(m(Xn, pb, n, ef, s_idx, v_idx))[te_lab].numpy()
    return roc_auc_score(y_np[te_np], s), _recall_at_fpr(y_np[te_np], s)


def check_invariance(nbr, sent, dens, pools, glob_pool, n_buckets):
    """R8-A1 test: the feature vector of each evaluated real message must be
    identical for BENIGN_RATIO in {3, 10} and two different evaluation draws
    (history does not depend on the evaluation sample in the full protocol).
    Compared at the FEATURE level for messages shared between the draws."""
    att_events, _ = _events(
        nbr,
        sent,
        dens,
        pools,
        glob_pool,
        n_buckets,
        seed=0,
        stealth_k=None,
        timing="det",
    )
    attacks = [e for e in att_events if e[3] == 1]
    stream = [(s, r, b, 0) for s, v in sent.items() for (r, b) in v]
    stream.extend(attacks)
    all_real = [(s, r, b) for s, v in sent.items() for (r, b) in v]
    draws = []
    for br in (3, 10):
        for draw in range(2):
            rng = np.random.default_rng(1000 + draw)
            pick = rng.integers(0, len(all_real), size=br * len(attacks))
            keys = {(all_real[i][0], all_real[i][1], all_real[i][2]) for i in pick}
            pos = {
                i
                for i, (s, v, b, lab) in enumerate(stream)
                if lab == 0 and (s, v, b) in keys
            }
            draws.append((br, draw, pos))
    feats = {}
    for br, draw, pos in draws:
        _, Xc = _features_full(stream, pos, nbr)
        feats[(br, draw)] = Xc
    # compare (3,0) vs (10,0)/(3,1): features of stream positions shared
    base_pos = draws[0][2]
    base_sorted = sorted(base_pos)
    ok_all = True
    for br, draw, pos in draws[1:]:
        shared = sorted(base_pos & pos)
        base_k = {p: feats[(3, 0)][base_sorted.index(p)] for p in shared}
        cur_sorted = sorted(pos)
        for p in shared:
            cur = feats[(br, draw)][cur_sorted.index(p)]
            if not np.array_equal(base_k[p], cur):
                ok_all = False
                print(f"[check-invariance] MISMATCH at pos {p}", flush=True)
                break
    print(
        f"[check-invariance] {'PASS' if ok_all else 'FAIL'}: features of shared"
        f" real messages identical across draws and ratios",
        flush=True,
    )


def main():
    ap = argparse.ArgumentParser()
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
        help="R9-A-E2: horyzont adaptive_bounded (kubełki 6h)",
    )
    ap.add_argument("--benign-ratio", type=int, default=None)
    ap.add_argument("--check-invariance", action="store_true")
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()

    if args.merge:
        merge()
        return

    nbr, sent, n_buckets = parse_enron()
    dens = _background_density(sent, n_buckets)
    pools, glob_pool = _gap_pools(sent)

    if args.check_invariance:
        check_invariance(nbr, sent, dens, pools, glob_pool, n_buckets)
        return

    attack_mode = "causal"
    horizon = 28
    if args.rezym in ("adaptive", "adaptive_unbounded"):  # R8/R9-A-E2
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
        glob_pool,
        n_buckets,
        args.seed,
        stealth_k,
        timing,
        args.benign_ratio,
        attack_mode,
        horizon=horizon,
    )
    sfx = f"{args.rezym}_{timing}_seed{args.seed}"
    fname = RESULTS / f"exp_cascade_realtime_enron_full_{sfx}.csv"
    with fname.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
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
    print(f"[rt-enron-full] -> {fname}", flush=True)


def merge():
    files = sorted(RESULTS.glob("exp_cascade_realtime_enron_full_*.csv"))
    files = [f for f in files if "_perseed" not in f.name]
    rows = []
    for p in files:
        with p.open(encoding="utf-8") as f:
            rows.extend(list(csv.DictReader(f)))
    if not rows:
        print("[rt-enron-full] brak plikow", flush=True)
        return
    per = RESULTS / "exp_cascade_realtime_enron_full_perseed.csv"
    cols = [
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
    ]
    with per.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    agg = {}
    for r in rows:
        k = (r["regime"], r["timing"], r["detector"])
        agg.setdefault(k, {"auc": [], "r1": [], "bg": []})
        agg[k]["auc"].append(float(r["auc"]))
        agg[k]["r1"].append(float(r["sens_fpr1"]))
        agg[k]["bg"].append(float(r["bg_msgs_per_bucket"]))
    out = RESULTS / "exp_cascade_realtime_enron_full.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "regime",
                "timing",
                "detector",
                "auc",
                "sens_fpr1",
                "std_auc",
                "n_seeds",
                "bg_msgs_per_bucket_mean",
            ]
        )
        for (reg, tim, det), v in sorted(agg.items()):
            w.writerow(
                [
                    reg,
                    tim,
                    det,
                    round(float(np.mean(v["auc"])), 4),
                    round(float(np.mean(v["r1"])), 4),
                    round(float(np.std(v["auc"])), 4),
                    len(v["auc"]),
                    round(float(np.mean(v["bg"])), 1),
                ]
            )
    print(f"[rt-enron-full] merge -> {per} + {out}", flush=True)


if __name__ == "__main__":
    main()
