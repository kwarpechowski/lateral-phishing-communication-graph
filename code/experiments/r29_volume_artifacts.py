"""Post hoc (po zgloszeniu artykulu A): ile przewagi wolumetrii na grafach realnych wynika z konstrukcji iniekcji.

14 rezimow tabeli II (blast i adaptacyjne: ziarna 0-19; skryte: 100-119), detektory tablicowe, podzial joint.
Mierzy: (1) odsetek zdarzen bedacych pierwsza wiadomoscia nadawcy do odbiorcy (atak i legalne), (2) AUC
pojedynczych cech wolumetrii, (3) AUC z legalnymi zdarzeniami testu wazonymi do wylosowanej proby (bez
rozszerzenia o wszystkie zdarzenia z ta sama trojka nadawca-odbiorca-kubelek).
Uzycie (z code/): PYTHONHASHSEED=0 ENRON_MAILDIR=data/enron_dedup/maildir python experiments/r29_volume_artifacts.py
"""

from __future__ import annotations

import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r29_volume_parts"

CELLS = [(d, r) for d in ("enron", "college", "eu_temporal")
         for r in ("blast_det", "stealthy_det", "stealthy_emp", "adaptive_unbounded", "adaptive_bounded")
         if not (d == "enron" and r == "adaptive_bounded")]


def run(job):
    dataset, rezym, seed = job
    out = PARTS / f"{dataset}_{rezym}_seed{seed}.csv"
    if out.exists():
        return
    import exp_r28 as R28

    R = R28.real_causal()
    casc = R.attacks_with_cid(dataset, rezym, seed)
    stream, cids, pos_set, rng = R.build(dataset, rezym, seed, "random", casc)
    pos = sorted(pos_set)
    y = np.array([stream[i][3] for i in pos], np.float32)
    tr, te = R.split(stream, cids, pos, rng, seed, "joint")
    vol = R.FULL._compa_features_full(stream, pos_set)
    past = R.features_strict(stream, pos_set)[1]
    # wagi: ile razy dane zdarzenie legalne zostalo wylosowane (przed rozszerzeniem o trojki)
    n_real = sum(len(v) for v in R.load(dataset)[1].values())
    pick = Counter(np.random.default_rng(seed).integers(0, n_real, size=R.FULL.BENIGN_RATIO * len(casc)).tolist())
    perm = np.random.default_rng(seed + 24024).permutation(len(stream))
    weight = np.array([1.0 if stream[i][3] == 1 else float(pick.get(int(perm[i]), 0)) for i in pos])
    row = dict(dataset=dataset, rezym=rezym, seed=seed,
               first_attack=float(np.mean(vol[y == 1, 0] == 1.0)), first_legit=float(np.mean(vol[y == 0, 0] == 1.0)))
    for name, X in (("vol", vol), ("ctx_past", past), ("n_sv_only", vol[:, [0]]), ("n_sb_only", vol[:, [1]]),
                    ("total_only", vol[:, [2]])):
        s = R._fit(X, y, tr, te)
        row[f"auc_{name}"] = float(roc_auc_score(y[te], s))
        keep = weight[te] > 0
        row[f"w_auc_{name}"] = float(roc_auc_score(y[te][keep], s[keep], sample_weight=weight[te][keep]))
    w = R._metrics(y[te], R._fit(np.hstack([vol, R._compa_window_features(stream, W=2)[pos]]), y, tr, te))
    s = R._fit(np.hstack([vol, R._compa_window_features(stream, W=2)[pos]]), y, tr, te)
    keep = weight[te] > 0
    row["auc_vol_w"] = w[0]
    row["w_auc_vol_w"] = float(roc_auc_score(y[te][keep], s[keep], sample_weight=weight[te][keep]))
    PARTS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([row]).to_csv(out, index=False)


def main():
    assert os.environ.get("PYTHONHASHSEED") == "0"
    jobs = [(d, r, s) for d, r in CELLS
            for s in (range(100, 120) if r.startswith("stealthy") else range(0, 20))]
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(run, jobs))
    df = pd.concat([pd.read_csv(f) for f in sorted(PARTS.glob("*.csv"))], ignore_index=True)
    g = df.drop(columns="seed").groupby(["dataset", "rezym"]).mean()
    g.round(4).to_csv(CODE / "results" / "r29_volume_artifacts.csv")
    best = g[["auc_vol", "auc_vol_w"]].max(axis=1)
    wbest = g[["w_auc_vol", "w_auc_vol_w"]].max(axis=1)
    t = pd.DataFrame({"first_att": g.first_attack, "first_leg": g.first_legit, "n_sv": g.auc_n_sv_only,
                      "n_sb": g.auc_n_sb_only, "total": g.auc_total_only, "vol": best, "ctx": g.auc_ctx_past,
                      "vol_w": wbest, "ctx_w": g.w_auc_ctx_past})
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
