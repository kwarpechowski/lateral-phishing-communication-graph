# -*- coding: utf-8 -*-
"""R15: fuzja out-of-fold (H3) + fuzja rangowa (H4) na PRAWDZIWYCH grafach.

Protokół lustrzany do run_full z exp_cascade_realtime_enron_full.py /
exp_cascade_realgraphs_temporal.py (bez zmiany tych plików i ich agregatów):

1. Dane (Enron full-density / CollegeMsg / email-Eu-core-temporal) + ataki —
   identycznie jak w harnessach bazowych (te same funkcje).
2. Podział po ofiarach (1/3 test) jak run_full; OOF: GroupKFold(5) po ofiarach
   na części treningowej (R15_PREREG).
3. Detektory bazowe domyślne: compa, ctx (tab_ctx), gnn_temporal.
4. LR(C=1.0, balanced) na rangach percentylowych OOF; test przez rangi + LR.
5. Fuzja rangowa: średnia rang percentylowych na teście.
6. Dump: results/scores/{dataset}_oof_{rezym}_{timing}_seed{N}.parquet
   (kolumny: bucket, label, is_train, cascade_id [nadawca ataku; legalne: -1],
   score_compa/ctx/gnn/fusion_oof/rank_fusion).

Uzycie:
  python exp_r15_real.py --dataset enron --rezym blast --timing det --seed 0
  python exp_r15_real.py --dataset college --rezym adaptive_unbounded --seed 0-9
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ARGV_BACKUP = list(sys.argv)  # harnessi czyszczą sys.argv przy imporcie
CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

from exp_cascade_realtime_enron import BENIGN_RATIO, EPOCHS  # noqa: E402
from exp_cascade_realtime_enron_full import (  # noqa: E402
    TemporalGNNFull,
    _background_density,
    _compa_features_full,
    _events,
    _features_full,
    _gap_pools,
    _hop_features_all,
    _node_features,
    _per_bucket_full,
    parse_enron,
)
from exp_cascade_realgraphs_temporal import (  # noqa: E402
    FILES,
    _attacks,
    _density,
    _gap_pools as _snap_gap_pools,
    parse_snap_temporal,
)
from exp_cascade import _index_traffic, _recall_at_fpr  # noqa: E402

RESULTS = CODE / "results"
SCORES = RESULTS / "scores"
N_FOLDS = int(__import__("os").environ.get("R15_FOLDS", "5"))


def _pct_rank(x):
    return pd.Series(x).rank(method="average", pct=True).to_numpy()


def _gnn_scores_full(
    seed,
    Xn,
    pb,
    n,
    ef_all,
    s_idx,
    v_idx,
    yt,
    tr_local,
    tr_lab_pos,
    score_pos,
    epochs=EPOCHS,
):
    """TemporalGNNFull: trening na tr_lab_pos (strumien), scoring score_pos."""
    torch.manual_seed(seed)
    m = TemporalGNNFull(Xn.shape[1], ef_all.shape[1])
    opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4)
    lossf = torch.nn.BCEWithLogitsLoss()
    for _ in range(epochs):
        m.train()
        opt.zero_grad()
        logits = m(Xn, pb, n, ef_all, s_idx, v_idx)
        loss = lossf(logits[tr_lab_pos], yt[tr_local])
        loss.backward()
        opt.step()
    m.eval()
    with torch.no_grad():
        return torch.sigmoid(m(Xn, pb, n, ef_all, s_idx, v_idx))[score_pos].numpy()


def _prep(dataset, rezym, timing, seed, horizon=28):
    """Dane + ataki + stream + eval_pos + tr/te — lustrzanie do run_full."""
    if dataset == "enron":
        nbr, sent, n_buckets = parse_enron()
        dens = _background_density(sent, n_buckets)
        pools, glob = _gap_pools(sent)
        stealth_k, attack_mode = (None, "causal")
        if rezym in ("adaptive", "adaptive_unbounded"):
            stealth_k, timing, attack_mode = 2, "emp", "adaptive_unbounded"
        elif rezym == "adaptive_bounded":
            stealth_k, timing, attack_mode = 2, "emp", "adaptive_bounded"
        elif rezym == "blast":
            stealth_k, timing = None, timing
        else:
            stealth_k, timing = 2, timing
        attacks, _ = _events(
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
        )
    else:
        nbr, sent, n_buckets = parse_snap_temporal(FILES[dataset])
        dens = _density(sent, n_buckets)
        pools, glob = _snap_gap_pools(sent)
        stealth_k, attack_mode = (None, "causal")
        if rezym in ("adaptive", "adaptive_unbounded"):
            stealth_k, timing, attack_mode = 2, "emp", "adaptive_unbounded"
        elif rezym == "adaptive_bounded":
            stealth_k, timing, attack_mode = 2, "emp", "adaptive_bounded"
        elif rezym == "blast":
            stealth_k, timing = None, timing
        else:
            stealth_k, timing = 2, timing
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
        )
    rng = np.random.default_rng(seed)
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
    return nbr, stream, pos_sorted, y, tr, te


def run_seed(dataset, rezym, timing, seed, dump=True):
    nbr, stream, pos_sorted, y, tr, te = _prep(dataset, rezym, timing, seed)
    X1, Xc = _features_full(stream, set(pos_sorted), nbr)
    Xco = _compa_features_full(stream, set(pos_sorted))
    Xs = {"compa": Xco, "ctx": Xc}

    # ---- OOF po ofiarach (GroupKFold) na tr ----
    groups = np.asarray([stream[i][1] for i in np.array(pos_sorted)[tr]])
    tr_pos = np.where(tr)[0]
    gkf = GroupKFold(n_splits=N_FOLDS)
    oof = {d: np.full(len(tr_pos), np.nan) for d in ("compa", "ctx", "gnn")}

    nodes = sorted({e[0] for e in stream} | {e[1] for e in stream})
    idx = {t: i for i, t in enumerate(nodes)}
    n = len(nodes)
    recv_b, sent_b = _index_traffic(stream)
    ef_all = torch.tensor(_hop_features_all(stream, nbr), dtype=torch.float32)
    s_idx = torch.tensor([idx[e[0]] for e in stream])
    v_idx = torch.tensor([idx[e[1]] for e in stream])
    pb = _per_bucket_full(stream, idx)
    yt = torch.tensor(y)

    for f_tr_local, f_val_local in gkf.split(tr_pos, groups=groups):
        f_tr = tr_pos[f_tr_local]  # lokalne indeksy w pos_sorted
        f_val = tr_pos[f_val_local]
        for d in ("compa", "ctx"):
            m = LGBMClassifier(
                n_jobs=1, random_state=42, n_estimators=200, verbose=-1
            ).fit(Xs[d][f_tr], y[f_tr])
            oof[d][f_val_local] = m.predict_proba(Xs[d][f_val])[:, 1]
        # GNN: features z fold-train labels (leak-aware), loss na f_tr
        tr_stream = np.zeros(len(stream), dtype=bool)
        for k in f_tr:
            tr_stream[pos_sorted[k]] = True
        Xn = _node_features(stream, nbr, idx, n, recv_b, sent_b, tr=tr_stream)
        g = _gnn_scores_full(
            seed,
            Xn,
            pb,
            n,
            ef_all,
            s_idx,
            v_idx,
            yt,
            torch.tensor(f_tr),
            torch.tensor([pos_sorted[k] for k in f_tr]),
            torch.tensor([pos_sorted[k] for k in f_val]),
        )
        oof["gnn"][f_val_local] = g

    oof_auc = {d: float(roc_auc_score(y[tr_pos], oof[d])) for d in oof}

    # ---- LR na rangach OOF ----
    R_oof = np.column_stack([_pct_rank(oof[d]) for d in ("compa", "ctx", "gnn")])
    lr = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    lr.fit(R_oof, y[tr_pos])

    # ---- detektory bazowe na calym tr -> test ----
    te_pos = np.where(te)[0]
    full = {}
    for d in ("compa", "ctx"):
        m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
            Xs[d][tr_pos], y[tr_pos]
        )
        full[d] = m.predict_proba(Xs[d][te_pos])[:, 1]
    tr_stream = np.zeros(len(stream), dtype=bool)
    for k in tr_pos:
        tr_stream[pos_sorted[k]] = True
    Xn = _node_features(stream, nbr, idx, n, recv_b, sent_b, tr=tr_stream)
    full["gnn"] = _gnn_scores_full(
        seed,
        Xn,
        pb,
        n,
        ef_all,
        s_idx,
        v_idx,
        yt,
        torch.tensor(tr_pos),
        torch.tensor([pos_sorted[k] for k in tr_pos]),
        torch.tensor([pos_sorted[k] for k in te_pos]),
    )

    R_te = np.column_stack([_pct_rank(full[d]) for d in ("compa", "ctx", "gnn")])
    fusion_oof = lr.predict_proba(R_te)[:, 1]
    rank_fusion = R_te.mean(axis=1)

    scores = dict(full)
    scores["fusion_oof"] = fusion_oof
    scores["rank_fusion"] = rank_fusion

    rows = []
    yte = y[te_pos]
    for d in ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion"):
        rows.append(
            (
                dataset,
                rezym,
                timing,
                seed,
                d,
                float(roc_auc_score(yte, scores[d])),
                float(_recall_at_fpr(yte, scores[d])),
                oof_auc["compa"]
                if d == "compa"
                else oof_auc["ctx"]
                if d == "ctx"
                else oof_auc["gnn"]
                if d == "gnn"
                else np.nan,
            )
        )

    if dump:
        buckets = np.asarray([stream[pos_sorted[k]][2] for k in range(len(pos_sorted))])
        casc = np.asarray(
            [
                stream[pos_sorted[k]][0] if stream[pos_sorted[k]][3] == 1 else -1
                for k in range(len(pos_sorted))
            ]
        )
        sd = {d: np.full(len(pos_sorted), np.nan) for d in scores}
        for d in scores:
            sd[d][te_pos] = scores[d]
        df = pd.DataFrame(
            {
                "bucket": buckets,
                "label": y,
                "is_train": tr,
                "cascade_id": casc,
                "seed": seed,
                **{f"score_{d}": sd[d] for d in scores},
            }
        )
        df.to_parquet(
            SCORES / f"{dataset}_oof_{rezym}_{timing}_seed{seed}.parquet", index=False
        )
    return rows, oof_auc


def main():
    sys.argv = ARGV_BACKUP
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--dataset", choices=["enron", "college", "eu_temporal"], required=True
    )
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
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--no-dump", action="store_true")
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    seeds = list(range(int(lo), int(hi or lo) + 1))
    t0 = time.time()
    rows = []
    for s in seeds:
        r, oof_auc = run_seed(a.dataset, a.rezym, a.timing, s, dump=not a.no_dump)
        rows += r
        print(
            f"[r15r:{a.dataset}/{a.rezym}/{a.timing}] seed={s} "
            + "oof="
            + str({k: round(v, 3) for k, v in oof_auc.items()})
            + " te: "
            + " | ".join(f"{x[4]}={x[5]:.3f}" for x in r),
            flush=True,
        )
    out = (
        RESULTS
        / f"r15_{a.dataset}_{a.rezym}_{a.timing}_{seeds[0]}-{seeds[-1]}_perseed.csv"
    )
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("dataset,rezym,timing,seed,detector,auc,sens_fpr1,oof_auc\n")
        for row in rows:
            f.write(",".join(str(x if x == x else "") for x in row) + "\n")
    print(f"[r15r] -> {out} ({(time.time() - t0) / 60:.1f} min)")


if __name__ == "__main__":
    main()
