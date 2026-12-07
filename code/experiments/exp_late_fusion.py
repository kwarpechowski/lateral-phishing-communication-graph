# -*- coding: utf-8 -*-
"""BJ4/B4: fuzja POZNA (late fusion) tresci z multipleksem — stacking jak w A (R15).

Protokol (BJ4_PREREG H4.1, konstrukcja dokladnie jak exp_r15.py pracy A):
1. zdarzenia fuzji (exp_content_fusion.run), split po ofiarach (rng seed);
2. GroupKFold(5) po ofiarach na split treningowym -> OOF wyniki dwoch modeli
   bazowych (tresc TF-IDF, multipleks+rytm) na czesci treningowej;
3. LogisticRegression(C=1.0, class_weight='balanced') na rangach percentylowych OOF;
4. test: modele bazowe uczone na calym train oceniaja test; rangi; LR z pkt 3.
Porownanie: late fusion vs sam multiplex vs wczesna fuzja cech (sklejanie), z CI.

Wyjscie: results/exp_late_fusion.csv (+ _perseed.csv).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import GroupKFold

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

sys.argv = [sys.argv[0]]

from exp_content_fusion import _load_corpus, build_events  # noqa: E402
from experiments.week_axis import hist_rows, week_rhythm  # noqa: E402

SEEDS = list(range(20))


def _pct_rank(x):
    return pd.Series(x).rank(method="average", pct=True).to_numpy()


def _recall_at_fpr(y, s, t=0.01):
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    m = fpr <= t
    return float(tpr[m].max()) if m.any() else 0.0


def run(seed, regime):
    adj, names, twins, rows = build_events(seed, regime)
    texts = [r[0] for r in rows]
    y = np.array([r[1] for r in rows])
    vic = [r[3] for r in rows]
    order = sorted(set(vic))
    te_v = set(
        np.array(order)[
            np.random.default_rng(seed).permutation(len(order))[
                : max(1, len(order) // 3)
            ]
        ]
    )
    te = np.array([x in te_v for x in vic])
    tr = ~te

    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=20000).fit(
        [t for t, m in zip(texts, tr) if m]
    )
    Xc_tr = vec.transform([t for t, m in zip(texts, tr) if m])
    Xc_te = vec.transform([t for t, m in zip(texts, te) if m])
    rhythm = week_rhythm(hist_rows(twins, seed), rows, bucket_idx=5, sender_idx=2)
    mux = np.array(
        [
            [1.0 if s in adj[L].get(v, set()) else 0.0 for L in names]
            + [float(rhythm[i])]
            for i, (_t, _l, s, v, b, _ab) in enumerate(rows)
        ],
        dtype=np.float32,
    )
    Xm_tr, Xm_te = csr_matrix(mux[tr]), csr_matrix(mux[te])
    ytr, yte = y[tr], y[te]

    def fit(Xtr, Xte, ysub):
        clf = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=200, verbose=-1
        ).fit(Xtr, ysub)
        return clf.predict_proba(Xte)[:, 1]

    # --- OOF na czesci treningowej (GroupKFold po ofiarach) ---
    groups = np.array([vic[i] for i in range(len(vic)) if tr[i]])
    oof_c = np.zeros(len(ytr))
    oof_m = np.zeros(len(ytr))
    for f_tr, f_te in GroupKFold(n_splits=5).split(np.zeros(len(ytr)), ytr, groups):
        oof_c[f_te] = fit(Xc_tr[f_tr], Xc_tr[f_te], ytr[f_tr])
        oof_m[f_te] = fit(Xm_tr[f_tr], Xm_tr[f_te], ytr[f_tr])
    R_oof = np.column_stack([_pct_rank(oof_c), _pct_rank(oof_m)])
    lr = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    lr.fit(R_oof, ytr)

    # --- test: pelne modele bazowe + rangi + LR; oraz wczesna fuzja cech ---
    s_c = fit(Xc_tr, Xc_te, ytr)
    s_m = fit(Xm_tr, Xm_te, ytr)
    R_te = np.column_stack([_pct_rank(s_c), _pct_rank(s_m)])
    s_late = lr.predict_proba(R_te)[:, 1]
    s_early = fit(hstack([Xc_tr, Xm_tr]).tocsr(), hstack([Xc_te, Xm_te]).tocsr(), ytr)
    return {
        "content_auc": roc_auc_score(yte, s_c),
        "mux_auc": roc_auc_score(yte, s_m),
        "late_auc": roc_auc_score(yte, s_late),
        "early_auc": roc_auc_score(yte, s_early),
        "mux_r1": _recall_at_fpr(yte, s_m),
        "late_r1": _recall_at_fpr(yte, s_late),
        "early_r1": _recall_at_fpr(yte, s_early),
    }


def main():
    _bt, _at, _ab = _load_corpus()  # warmup corpusow
    acc = {}
    perseed = []
    for regime in ("tell", "mimicry"):
        for seed in SEEDS:
            r = run(seed, regime)
            for k, v in r.items():
                acc.setdefault((regime, k), []).append(v)
            perseed.append(
                [regime, seed]
                + [
                    round(r[k], 4)
                    for k in ("content_auc", "mux_auc", "late_auc", "early_auc")
                ]
            )
            print(
                f"  [{regime}] seed {seed}: mux={r['mux_auc']:.3f} "
                f"late={r['late_auc']:.3f} early={r['early_auc']:.3f}",
                flush=True,
            )
    out = RESULTS / "exp_late_fusion.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["regime", "metric", "mean", "n_seeds"])
        for (regime, k), v in acc.items():
            w.writerow([regime, k, round(float(np.mean(v)), 4), len(v)])
    out_ps = RESULTS / "exp_late_fusion_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["regime", "seed", "content_auc", "mux_auc", "late_auc", "early_auc"]
        )
        w.writerows(perseed)
    print(f"[late-fusion] -> {out}")


if __name__ == "__main__":
    main()
