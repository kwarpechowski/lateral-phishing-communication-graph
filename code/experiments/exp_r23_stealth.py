"""R23 (R23_PREREG.md, zaakceptowana db729c8): test przyrostowy ponad polozenie ataku pod opoznieniem
przekazania. Siatka: tryb {orig, fit2} x d in {1,3,6} x W in {2,8} x K in {2,3}. Generator R18 bez zawijania
(d=1 -> det_nowrap, d>1 -> det_dD), tlo ratio:3, podzial joint, bez GNN (R22_NOGNN=1), R23_INCR=1.
Detektory: time_only, tab_ctx, compa_w, fresh_bit oraz przyrostowe ctx_t, fresh_t, compa_w_t, hop1_t.

Uzycie (z code/, R9_WEEKS=3):
  python experiments/exp_r23_stealth.py --plan
  python experiments/exp_r23_stealth.py --worker orig,3,4,2      # tryb,d,W,K
  python experiments/exp_r23_stealth.py --merge   -> results/r23_perseed.csv, results/r23_diag.csv
Ziarna: R23_SEEDS (domyslnie 20).
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import torch

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

SEEDS = list(range(int(os.environ.get("R23_SEEDS", "20"))))
KEEP = ("time_only", "tab_ctx", "compa_w", "fresh_bit", "ctx_t", "fresh_t", "compa_w_t", "hop1_t")


def plan():
    return [f"{m},{d},{W},{K}" for m in ("orig", "fit2") for d in (1, 3, 6) for W in (2, 8) for K in (2, 3)]


def run(spec):
    mode, d, W, K = spec.split(",")
    d, W, K = int(d), int(W), int(K)
    os.environ.update(R19_EXPSENS="1", R19_COMPA_W="1", R19_SPLIT="joint", R21_ABLATE="1", R21_WINDOW=str(W),
                      R22_T0MODE=mode, R22_NOGNN="1", R23_INCR="1")
    import eval_split as ES
    import exp_cascade_stealth as ST
    import exp_r18_stealth as R18

    timing = "det_nowrap" if d == 1 else f"det_d{d}"
    sim = lambda s, k, t, **kw: R18.simulate(s, k, t, "ratio:3", **kw)  # noqa: E731
    rows, diag = [], []
    for seed in SEEDS:
        res, *_ = ST._eval(seed, K, timing, sim=sim)
        g, j, f = dict(R18.DIAG), dict(ES.JOINT_DIAG), dict(ST.R21_DIAG)
        diag.append([mode, d, W, K, seed, round(f["fresh_att"], 4), round(f["fresh_ben"], 4), g["n_attack"],
                     g["n_dropped"], round(g["att_bucket_mean"], 3), round(g["bg_bucket_mean"], 3),
                     j.get("att_train", ""), j.get("att_test", "")])
        for k, (a, r) in res.items():
            if k.split("@")[0] in KEEP:
                rows.append([mode, d, W, K, seed, k, round(a, 4), round(r, 4)])
        print(f"  [r23 {spec}] seed {seed}: " + " ".join(f"{m}={res[m][0]:.3f}" for m in KEEP if m in res)
              + f" | fresh att/ben={f['fresh_att']:.2f}/{f['fresh_ben']:.2f} n_att={g['n_attack']}", flush=True)
    p = RESULTS / f"r23_part_{spec.replace(',', '_')}_s{len(SEEDS)}.csv"
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        for r in rows:
            w.writerow(["row"] + r)
        for r in diag:
            w.writerow(["diag"] + r)
    print(f"[r23] -> {p}", flush=True)


def merge():
    rows, diag = [], []
    for p in sorted(RESULTS.glob("r23_part_*_s20.csv")):
        with p.open(encoding="utf-8") as fh:
            for r in csv.reader(fh):
                (rows if r[0] == "row" else diag).append(r[1:])
    with (RESULTS / "r23_perseed.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["t0mode", "delay", "window", "K", "seed", "model", "auc", "recall_fpr1"])
        w.writerows(rows)
    with (RESULTS / "r23_diag.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["t0mode", "delay", "window", "K", "seed", "fresh_att", "fresh_ben", "n_attack", "n_dropped",
                    "att_bucket_mean", "bg_bucket_mean", "att_train", "att_test"])
        w.writerows(diag)
    print(f"[r23] merge: {len(rows)} wierszy, {len(diag)} diag", flush=True)


if __name__ == "__main__":
    from r18_env import ensure_hashseed

    ensure_hashseed()
    torch.set_num_threads(int(os.environ.get("R18_THREADS", "1")))
    a = sys.argv[1:]
    if a[:1] == ["--plan"]:
        print("\n".join(plan()))
    elif a[:1] == ["--worker"]:
        run(a[1])
    elif a[:1] == ["--merge"]:
        merge()
