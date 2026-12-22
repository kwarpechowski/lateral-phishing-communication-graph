"""R19-C, pomiar opisowy po wynikach (iteracja 89 przegladu): w jakim stopniu podzial split="cascade"
narusza rozlacznosc po ofiarach. Dla 20 ziaren i siatki R19-C: odsetek testowych zdarzen ataku, ktorych
ofiara jest atakowana takze w treningu, i udzial ruchu legalnego w tescie.
Uruchom z code/ (R9_WEEKS=3): python experiments/r19_split_overlap.py -> results/r19_C_split_overlap.csv
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import exp_cascade_stealth as ST  # noqa: E402
from eval_split import split_events  # noqa: E402

rows = []
for t in ("det", "emp"):
    for K in (1, 2, 3):
        ov, bs = [], []
        for seed in range(20):
            _tw, _nb, ev, c = ST._simulate_stealth(seed, K, t, return_cids=True)
            tr, te = split_events(ev, seed, split="cascade", weeks=3, t_week=28, cids=c)
            trv = {e[1] for e, m in zip(ev, tr) if m and e[3] == 1}
            ta = [e for e, m in zip(ev, te) if m and e[3] == 1]
            ov.append(np.mean([e[1] in trv for e in ta]) if ta else np.nan)
            nb_te = sum(1 for e, m in zip(ev, te) if m and e[3] == 0)
            nb_all = sum(1 for e, m in zip(ev, tr | te) if m and e[3] == 0)
            bs.append(nb_te / nb_all)
        rows.append([t, K, round(float(np.nanmean(ov)), 4), round(float(np.mean(bs)), 4), 20])
out = Path(__file__).resolve().parent.parent / "results" / "r19_C_split_overlap.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["timing", "K", "test_attack_victim_in_train_attack", "test_share_of_benign", "n_seeds"])
    w.writerows(rows)
print(open(out).read())
