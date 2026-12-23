"""R24 (R24_PREREG.md): fuzja przy podziale joint w 11 rezimach syntetycznych R15.

Symulacje, cechy i detektory bazowe jak w exp_r15.py (bez zmian w tym pliku); podzial joint z eval_split,
wyniki out-of-fold 3 x 3 po ofiarach i kaskadach (exp_r24_real.fuse).

Uzycie (z code/): python experiments/exp_r24_fusion_syn.py --mode stealth --regime 2 --seeds 0-19
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

_argv = list(sys.argv)
import exp_r15 as E  # noqa: E402  (ustawia R9_WEEKS=3)
import exp_r24_real as R  # noqa: E402
from eval_split import history_mask, split_events  # noqa: E402

sys.argv = _argv

REGIMES = [("cascade", "default")] + [("legal", r) for r in (
    "baseline", "legal-easy", "legal-hard", "stealth", "stealth+legal-hard")] + [
    ("stealth", str(k)) for k in (1, 2, 3, 5, 999)]


def run_seed(mode, regime, seed, epochs=None):
    epochs = epochs or (200 if mode == "cascade" else 100)
    twins, nbr, events, cids = E._simulate(mode, regime, seed)
    recv_b, sent_b = E.EC._index_traffic(events)
    X1, Xc, y = E._features(events, nbr, recv_b, sent_b, seed, rhythm_mode="est")
    Xco = E._compa_features(events)
    idx = {t: i for i, t in enumerate(twins)}
    ya = np.asarray(y, dtype=np.float32)
    # fale legalne moga miec cids >= 0; dla podzialu i OOF kaskada dotyczy wylacznie ataku
    casc = [c if e[3] == 1 else -1 for c, e in zip(cids, events)]
    tr, te = split_events(events, seed, split="joint", weeks=E.WEEKS, t_week=E.T_BUCKETS, cids=casc)
    hist = history_mask(events, weeks=E.WEEKS, t_week=E.T_BUCKETS)
    scorers = {
        "compa": lambda a, b: E._lgbm_scores(Xco, a, ya)[b],
        "ctx": lambda a, b: E._lgbm_scores(Xc, a, ya)[b],
        "gnn": lambda a, b: E._gnn_scores(
            seed, X1, None, events, nbr, idx, len(twins), recv_b, sent_b, a, hist, epochs=epochs)[b],
    }
    victims = np.array([e[1] for e in events])
    full, info = R.fuse(ya, casc, victims, tr, te, scorers, seed)
    rows = []
    for d, s in full.items():
        auc, sens, sens_exp = R._metrics(ya[te], s)
        rows.append(dict(
            dataset=mode, rezym=regime, seed=seed, detector=d, auc=round(auc, 4), sens=round(sens, 4),
            sens_exp=round(sens_exp, 4), att_test=int(ya[te].sum()), **info))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["cascade", "legal", "stealth"])
    ap.add_argument("--regime", required=True)
    ap.add_argument("--seeds", default="0")
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        out = R.PARTS / f"fus_{a.mode}_{a.regime}_seed{seed}.csv"
        if out.exists():
            continue
        t0 = time.time()
        R._write(out, run_seed(a.mode, a.regime, seed))
        print(f"[r24:fus] {a.mode} {a.regime} seed={seed} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
