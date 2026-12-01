# -*- coding: utf-8 -*-
"""R14-B3: metryki na poziomie incydentu z dumpów zdarzeniowych (code/results/scores/).

Reguły (prerejestracja R14):
- próg: budżet B alarmów na 1000 legalnych wiadomości tygodnia ataku ->
  dozwolona liczba alarmów = B/1000 * n_legal; próg = B-ta najwyższa legalna ocena
  (alarm = score >= próg);
- odsetek wykrytych kaskad ataku: kaskady (cascade_id >= 0) z co najmniej jednym alarmem;
- czas do pierwszego alarmu: min(bucket alarmu) - min(bucket kaskady), w kubełkach;
- bazowa przelicznik: legalne alarmy (FP) na jedną wykrytą kaskadę.

Legalne fale (cascade_id -100-i/-200-i) liczą się do legalnego ruchu (label 0).
Wyjście: code/results/r14_incident.csv (długi format, per seed × detektor × budżet).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
SCORES = CODE / "results" / "scores"
OUT = CODE / "results" / "r14_incident.csv"
BUDGETS = (1, 5, 10)
DETECTORS = ("compa", "ctx", "gnn", "hybrid", "stack")


def threshold(benign_scores: np.ndarray, budget: int) -> float:
    # R15/0.5: prog kwantylowy z interpolacja (oczekiwany FP = budget/1000 legalnych,
    # niezaleznie od N). Wczesniej: max(1, round(budget/1000*N)) — przy N~66
    # (stealth K=1) wszystkie budzety 1/5/10 zaokraglaly sie do 1 alarmu -> identyczne
    # progi i identyczny detected_frac (anomalia B3 z R14_RESULTS).
    return float(np.quantile(np.asarray(benign_scores), 1.0 - budget / 1000.0))


def main():
    rows = []
    files = sorted(SCORES.glob("*.parquet"))
    if not files:
        print("brak parquetów w", SCORES)
        sys.exit(1)
    for f in files:
        # <mode>_<regime>_seed<N>.parquet
        stem = f.stem
        mode, regime, seed_s = stem.rsplit("_", 2)
        seed = int(seed_s.replace("seed", ""))
        df = pd.read_parquet(f)
        benign = df[df.label == 0]
        attacks = df[(df.label == 1) & (df.cascade_id >= 0)]
        for det in DETECTORS:
            sc = df[f"score_{det}"].to_numpy()
            ben_sc = sc[benign.index.to_numpy()]
            for b in BUDGETS:
                thr = threshold(ben_sc, b)
                fire = sc >= thr
                # wykryte kaskady + czas do alarmu
                att_fire = attacks.assign(fire=fire[attacks.index.to_numpy()])
                per_casc = att_fire[att_fire.fire].groupby("cascade_id")["bucket"].min()
                all_casc = attacks.groupby("cascade_id")["bucket"].min()
                det_frac = len(per_casc) / max(1, len(all_casc))
                if len(per_casc):
                    t2a = (per_casc - all_casc[per_casc.index]).to_numpy()
                    t_mean = float(np.mean(t2a))
                else:
                    t_mean = float("nan")
                fp_total = int(fire[benign.index.to_numpy()].sum())
                rows.append(
                    dict(
                        mode=mode,
                        regime=regime,
                        seed=seed,
                        detector=det,
                        budget=b,
                        detected_frac=round(det_frac, 4),
                        mean_time_to_alarm=round(t_mean, 2),
                        fp_per_detected=round(fp_total / max(1, len(per_casc)), 2),
                    )
                )
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("ok:", OUT, f"({len(rows)} wierszy)")


if __name__ == "__main__":
    main()
