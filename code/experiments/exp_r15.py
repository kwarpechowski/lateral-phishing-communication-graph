# -*- coding: utf-8 -*-
"""R15: fuzja out-of-fold (H3) + fuzja rangowa (H4) — reżimy syntetyczne.

Konstrukcja dokładnie jak w R15_PREREG.md:
1. split_events (victim) -> tr; GroupKFold(5) po ofiarach na tr.
2. 3 detektory bazowe (domyslne) uczone na 4/5 tr, oceniaja 1/5 -> OOF na tr.
3. LR (C=1.0, balanced) na rangach percentylowych OOF.
4. Test: detektory na calym tr oceniaja te; rangi na te; LR z pkt 3.
5. H4: srednia rang percentylowych na te (bez uczenia).

Dumpy: results/scores/{mode}_oof_{regime}_seed{N}.parquet (kolumny score_*:
compa, ctx, gnn, fusion_oof, rank_fusion) — wariant w nazwie (R15-0.4).

Uzycie:
  python exp_r15.py synthetic --mode cascade --seeds 100          # sanity
  python exp_r15.py synthetic --mode legal --regime stealth --seeds 0-19
  python exp_r15.py synthetic --mode stealth --regime 1 --seeds 0-19
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

os.environ.setdefault("R9_WEEKS", "3")  # 3 tygodnie jak w R14 (symulacja + split)
ARGV_BACKUP = list(sys.argv)  # exp_legal_cascade czysci sys.argv przy imporcie
CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

from exp_cascade import T_BUCKETS, _recall_at_fpr  # noqa: E402
from exp_cascade_sweep import _compa_features  # noqa: E402
from exp_legal_cascade import _features  # noqa: E402
from eval_split import history_mask, split_events  # noqa: E402
import exp_cascade as EC  # noqa: E402
import exp_cascade_stealth as ST  # noqa: E402
import exp_legal_cascade as LG  # noqa: E402
from exp_r14 import _gnn_scores, _lgbm_scores  # noqa: E402

RESULTS = CODE / "results"
SCORES = RESULTS / "scores"
WEEKS = 3
N_FOLDS = int(os.environ.get("R15_FOLDS", "5"))


def _pct_rank(x):
    """Rangi percentylowe (1 = najwiekszy) na zbiorze ocenianym."""
    s = pd.Series(x)
    return s.rank(method="average", pct=True).to_numpy()


def _simulate(mode, regime, seed):
    if mode == "cascade":
        return EC._simulate(seed, return_cids=True)
    if mode == "stealth":
        return ST._simulate_stealth(seed, K=int(regime), timing="emp", return_cids=True)
    if mode == "legal":
        kw = {
            "baseline": dict(with_legal=False),
            "legal-easy": dict(with_legal=True),
            "legal-hard": dict(with_legal=True, legal_hard=True),
            "stealth": dict(with_legal=False, stealth=True),
            "stealth+legal-hard": dict(with_legal=True, legal_hard=True, stealth=True),
        }[regime]
        return LG._simulate(seed, return_cids=True, **kw)
    raise ValueError(mode)


def run_seed(seed, mode, regime, epochs, dump=True):
    """Jeden seed: OOF fuzja + fuzja rangowa + 3 detektory bazowe (domyslne)."""
    from exp_cascade import _index_traffic

    twins, nbr, events, cids = _simulate(mode, regime, seed)
    recv_b, sent_b = _index_traffic(events)
    X1, Xc, y = _features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    Xco = _compa_features(events)
    idx = {t: i for i, t in enumerate(twins)}
    n = len(twins)
    ya = np.asarray(y, dtype=np.float32)
    tr, te = split_events(events, seed, split="victim", weeks=WEEKS, t_week=T_BUCKETS)
    hist = history_mask(events, weeks=WEEKS, t_week=T_BUCKETS)
    tr_idx = np.where(tr)[0]

    # ---- OOF: GroupKFold po ofiarach (grupa = odbiorca zdarzenia) ----
    groups = np.asarray([events[i][1] for i in tr_idx])
    gkf = GroupKFold(n_splits=N_FOLDS)
    oof = {d: np.full(len(events), np.nan) for d in ("compa", "ctx", "gnn")}
    for fold_tr_pos, fold_val_pos in gkf.split(tr_idx, groups=groups):
        f_tr = np.zeros(len(events), dtype=bool)
        f_tr[tr_idx[fold_tr_pos]] = True
        f_val = tr_idx[fold_val_pos]
        oof["compa"][f_val] = _lgbm_scores(Xco, f_tr, ya)[f_val]
        oof["ctx"][f_val] = _lgbm_scores(Xc, f_tr, ya)[f_val]
        g = _gnn_scores(
            seed,
            X1,
            None,
            events,
            nbr,
            idx,
            n,
            recv_b,
            sent_b,
            f_tr,
            hist,
            epochs=epochs,
        )
        oof["gnn"][f_val] = g[f_val]

    # sanity: OOF AUC na tr (kontrola przecieku — naruszenie = STOP w main)
    oof_auc = {d: float(roc_auc_score(ya[tr], oof[d][tr])) for d in oof}

    # ---- LR na rangach percentylowych OOF ----
    R_oof = np.column_stack([_pct_rank(oof[d][tr]) for d in ("compa", "ctx", "gnn")])
    lr = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    lr.fit(R_oof, ya[tr])

    # ---- detektory bazowe na calym tr -> test ----
    full = {
        "compa": _lgbm_scores(Xco, tr, ya),
        "ctx": _lgbm_scores(Xc, tr, ya),
    }
    full["gnn"] = _gnn_scores(
        seed, X1, None, events, nbr, idx, n, recv_b, sent_b, tr, hist, epochs=epochs
    )
    R_te = np.column_stack([_pct_rank(full[d][te]) for d in ("compa", "ctx", "gnn")])
    fusion_oof = lr.predict_proba(R_te)[:, 1]
    rank_fusion = R_te.mean(axis=1)

    scores = dict(full)
    scores["fusion_oof"] = np.full(len(events), np.nan)
    scores["fusion_oof"][te] = fusion_oof
    scores["rank_fusion"] = np.full(len(events), np.nan)
    scores["rank_fusion"][te] = rank_fusion
    # R17: fuzja na CALYM tygodniu ataku (dla metryk incydentowych, te same reguly
    # progu co detektory bazowe w a_incident.py). tr = LR na rangach OOF (uczciwe,
    # out-of-fold); te = LR na rangach pelnych detektorow (semantyka deploymentu).
    R_tr = np.column_stack([_pct_rank(oof[d][tr]) for d in ("compa", "ctx", "gnn")])
    scores["fusion_week"] = scores["fusion_oof"].copy()
    scores["fusion_week"][tr] = lr.predict_proba(R_tr)[:, 1]
    # rank_fusion na poziomie tygodnia: rangi wszystkich zdarzen tygodnia ataku
    att_all = te | tr
    R_week = np.column_stack(
        [_pct_rank(np.where(att_all, full[d], np.nan)) for d in ("compa", "ctx", "gnn")]
    )
    scores["rank_fusion_week"] = R_week.mean(axis=1)
    scores["rank_fusion_week"][~att_all] = np.nan

    rows = []
    for d in ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion"):
        rows.append(
            (
                mode,
                regime,
                seed,
                d,
                float(roc_auc_score(ya[te], scores[d][te])),
                float(_recall_at_fpr(ya[te], scores[d][te])),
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
        att = te | tr
        df = pd.DataFrame(
            {
                "event_id": np.arange(len(events))[att],
                "seed": seed,
                "cascade_id": np.asarray(cids)[att],
                "bucket": np.asarray([e[2] for e in events])[att],
                "label": ya[att],
                "is_train": tr[att],
                **{f"score_{d}": scores[d][att] for d in scores},
            }
        )
        df.to_parquet(SCORES / f"{mode}_oof_{regime}_seed{seed}.parquet", index=False)
    return rows, oof_auc


def main():
    sys.argv = ARGV_BACKUP
    ap = argparse.ArgumentParser()
    ap.add_argument("simmode", choices=["cascade", "stealth", "legal"])
    ap.add_argument("--regime", default="default")
    ap.add_argument("--seeds", default="100")
    ap.add_argument("--no-dump", action="store_true")
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    seeds = list(range(int(lo), int(hi or lo) + 1))
    epochs = 200 if a.simmode == "cascade" else 100
    t0 = time.time()
    rows = []
    for s in seeds:
        r, oof_auc = run_seed(s, a.simmode, a.regime, epochs, dump=not a.no_dump)
        rows += r
        print(
            f"[r15:{a.simmode}/{a.regime}] seed={s} "
            + "oof_auc="
            + str({k: round(v, 3) for k, v in oof_auc.items()})
            + " te: "
            + " | ".join(f"{x[3]}={x[4]:.3f}" for x in r),
            flush=True,
        )
    out = RESULTS / f"r15_{a.simmode}_{a.regime}_{seeds[0]}-{seeds[-1]}_perseed.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("mode,regime,seed,detector,auc,sens_fpr1,oof_auc\n")
        for m, rg, s, d, auc, sen, oa in rows:
            f.write(f"{m},{rg},{s},{d},{auc:.4f},{sen:.4f},{oa if oa == oa else ''}\n")
    print(f"[r15] -> {out} ({(time.time() - t0) / 60:.1f} min)")


if __name__ == "__main__":
    main()
