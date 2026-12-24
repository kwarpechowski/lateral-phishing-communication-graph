"""Post hoc (po zgloszeniu artykulu A): skad bierze sie przewaga cech lokalnych na grafie studyjnym.

Te same symulacje, ziarna i podzial co R29 blok A (ziarna 200-219, joint, tlo 60) oraz kaskada domyslna
(ziarna 0-19). Warianty: sam bit rytmu, same stopnie, 1-hop bez rytmu, pelny 1-hop, kontekst bez rytmu.
Uzycie (z code/): PYTHONHASHSEED=0 .venv-r18/bin/python experiments/r29_local_decomp.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
import exp_r29 as R  # noqa: E402

SETS = {"rhythm": [1], "degrees": [2, 3], "hop1_no_rhythm": [0, 2, 3], "hop1": [0, 1, 2, 3],
        "context_no_rhythm": [0, 2, 3, 4, 5, 6], "context": [0, 1, 2, 3, 4, 5, 6]}


def main():
    E, gen = R.R28.study_gen()
    rows = []
    cells = [(t, K) for t in ("det", "emp2") for K in (1, 2, 3, 5, 999)] + [("default", 0)]
    for timing, K in cells:
        for seed in range(0, 20) if timing == "default" else range(200, 220):
            if timing == "default":
                twins, nbr, events, cids = E._simulate("cascade", "default", seed)
            else:
                twins, nbr, events, cids, _d = gen(seed, K, timing, 60)
            _rb, _sb, _X1, Xc, y = R.R27._features(E, events, nbr, seed)
            casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
            tr, te = R.R27._splits(E, events, casc, seed, ("joint",))["joint"]
            week = np.array([e[2] // E.T_BUCKETS == E.WEEKS - 1 for e in events])
            rhythm = Xc[:, 1]
            shared = dict(contact_always_one=bool(np.all(Xc[:, 0] == 1)),
                          rhythm_attack=float(np.nanmean(rhythm[y == 1])),
                          rhythm_legit=float(np.nanmean(rhythm[(y == 0) & week])))
            for name, cols in SETS.items():
                auc = roc_auc_score(y[te], R.R27._lgbm(Xc[:, cols], y, tr, te))
                rows.append(dict(timing=timing, K=K, seed=seed, features=name, auc=round(float(auc), 4), **shared))
        print(timing, K, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(CODE / "results" / "r29_local_decomp_perseed.csv", index=False)
    s = df.groupby(["timing", "K", "features"])[["auc", "contact_always_one", "rhythm_attack", "rhythm_legit"]].mean()
    s.round(4).to_csv(CODE / "results" / "r29_local_decomp.csv")
    print(s.auc.unstack().round(2).to_string())
    print(s[["contact_always_one", "rhythm_attack", "rhythm_legit"]].groupby(level=[0, 1]).first().round(2))


if __name__ == "__main__":
    main()
