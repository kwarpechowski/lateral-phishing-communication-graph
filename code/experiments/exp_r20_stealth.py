"""R20 (R20_PREREG.md, zaakceptowana cb72dd5): uprzaz skryta przy podziale rozlacznym jednoczesnie po
ofiarach i po kaskadach (split="joint" w eval_split.py).

Siatka: K in {1,2,3,5,blast} x harmonogram {det, emp, emp2 (R18, tlo 3 x atak det)}; detektory compa,
compa_w (R19-B), tab_ctx, gnn_temporal, time_only; AUC i czulosc@1% w obu konwencjach (model@exp).
Dla kazdego ziarna diagnostyka podzialu: ataki w treningu/tescie/wylaczone, prewalencja w tescie.

Uzycie (z code/, R9_WEEKS=3):
  python experiments/exp_r20_stealth.py --plan
  python experiments/exp_r20_stealth.py --worker det,2
  python experiments/exp_r20_stealth.py --merge   -> results/r20_stealth_perseed.csv, r20_split_diag.csv
Ziarna: R20_SEEDS (domyslnie 20).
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

SEEDS = list(range(int(os.environ.get("R20_SEEDS", "20"))))
KEEP = ("compa", "compa_w", "tab_ctx", "gnn_temporal", "time_only")


def plan():
    return [f"{t},{K}" for K in (1, 2, 3, 5, 999) for t in ("det", "emp", "emp2")]


def run(spec):
    timing, K = spec.split(",")
    K = int(K)
    os.environ.update(R19_EXPSENS="1", R19_COMPA_W="1", R19_SPLIT="joint")
    import eval_split as ES
    import exp_cascade_stealth as ST

    sim = None
    if timing == "emp2":
        import exp_r18_stealth as R18

        sim = lambda s, k, t, **kw: R18.simulate(s, k, t, "ratio:3", **kw)  # noqa: E731
    rows, diag = [], []
    for seed in SEEDS:
        res, *_ = ST._eval(seed, K, timing, sim=sim)
        d = dict(ES.JOINT_DIAG)
        diag.append([timing, K, seed, d["att_train"], d["att_test"], d["att_excluded"], round(d["prevalence_test"], 4)])
        for k, (a, r) in res.items():
            if k.split("@")[0] in KEEP:
                rows.append([timing, K, seed, k, round(a, 4), round(r, 4)])
        print(f"  [r20 {spec}] seed {seed}: "
              + " ".join(f"{m}={res[m][0]:.3f}" for m in KEEP if m in res)
              + f" | att tr/te/excl={d['att_train']}/{d['att_test']}/{d['att_excluded']}", flush=True)
    tag = spec.replace(",", "_")
    p = RESULTS / f"r20_stealth_part_{tag}_s{len(SEEDS)}.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for r in rows:
            w.writerow(["row"] + r)
        for r in diag:
            w.writerow(["diag"] + r)
    print(f"[r20] -> {p}", flush=True)


def merge():
    rows, diag = [], []
    for p in sorted(RESULTS.glob("r20_stealth_part_*_s20.csv")):
        with p.open(encoding="utf-8") as f:
            for r in csv.reader(f):
                (rows if r[0] == "row" else diag).append(r[1:])
    with (RESULTS / "r20_stealth_perseed.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timing", "K", "seed", "model", "auc", "recall_fpr1"])
        w.writerows(rows)
    with (RESULTS / "r20_split_diag.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timing", "K", "seed", "att_train", "att_test", "att_excluded", "prevalence_test"])
        w.writerows(diag)
    print(f"[r20] merge: {len(rows)} wierszy, {len(diag)} diag", flush=True)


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
