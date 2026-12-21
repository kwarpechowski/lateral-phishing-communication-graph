"""R19-B i R19-C (R19_PREREG.md, zaakceptowana 69544e9) na uprzezy skrytej grafu studyjnego.

R19-B: COMPA z oknem W=2 (compa_w) obok dotychczasowej COMPA; harmonogramy det, emp (generator
       dotychczasowy) i emp2 (generator R18, tlo 3 x atak det); K in {1,2,3,5,blast}.
R19-C: podzial victim (dotychczasowy) i cascade (kaskady rozlaczne); harmonogramy det i emp; K in {1,2,3}.

Kazdy przebieg zapisuje AUC i czulosc@1% w konwencji deterministycznej i oczekiwanego budzetu
(model@exp). Wyniki do results/r19_stealth_part_*.csv; --merge -> results/r19_stealth_perseed.csv.

Uzycie (z code/, R9_WEEKS=3):
  python experiments/exp_r19_stealth.py --plan B|C
  python experiments/exp_r19_stealth.py --worker B,det,2        # blok, harmonogram, K
  python experiments/exp_r19_stealth.py --worker C,cascade,det,1 # blok, podzial, harmonogram, K
  python experiments/exp_r19_stealth.py --merge
Ziarna: R19_SEEDS (domyslnie 20).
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

SEEDS = list(range(int(os.environ.get("R19_SEEDS", "20"))))
KEEP = ("compa", "compa_w", "tab_ctx", "gnn_temporal", "time_only")


def plan(block):
    out = []
    if block == "B":
        for K in (1, 2, 3, 5, 999):
            for t in ("det", "emp", "emp2"):
                out.append(f"B,{t},{K}")
    elif block == "C":
        for K in (1, 2, 3):
            for split in ("victim", "cascade"):
                for t in ("det", "emp"):
                    out.append(f"C,{split},{t},{K}")
    return out


def run(spec):
    parts = spec.split(",")
    block = parts[0]
    os.environ["R19_EXPSENS"] = "1"
    if block == "B":
        _b, timing, K = parts
        split = "victim"
        os.environ["R19_COMPA_W"] = "1"
        os.environ["R19_SPLIT"] = "victim"
    else:
        _b, split, timing, K = parts
        os.environ["R19_COMPA_W"] = "0"
        os.environ["R19_SPLIT"] = split
    K = int(K)
    import exp_cascade_stealth as ST

    sim = None
    if timing == "emp2":
        import exp_r18_stealth as R18

        sim = lambda s, k, t: R18.simulate(s, k, t, "ratio:3")  # noqa: E731
    rows = []
    for seed in SEEDS:
        res, *_ = ST._eval(seed, K, timing, sim=sim)
        for k, (a, r) in res.items():
            base = k.split("@")[0]
            if base in KEEP:
                rows.append([block, split, timing, K, seed, k, round(a, 4), round(r, 4)])
        print(f"  [r19 {spec}] seed {seed}: "
              + " ".join(f"{m}={res[m][0]:.3f}" for m in KEEP if m in res), flush=True)
    tag = spec.replace(",", "_")
    p = RESULTS / f"r19_stealth_part_{tag}_s{len(SEEDS)}.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)
    print(f"[r19] -> {p}", flush=True)


def merge():
    rows = []
    for p in sorted(RESULTS.glob("r19_stealth_part_*_s20.csv")):
        with p.open(encoding="utf-8") as f:
            rows.extend(csv.reader(f))
    with (RESULTS / "r19_stealth_perseed.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["block", "split", "timing", "K", "seed", "model", "auc", "recall_fpr1"])
        w.writerows(rows)
    print(f"[r19] merge: {len(rows)} wierszy", flush=True)


if __name__ == "__main__":
    from r18_env import ensure_hashseed

    ensure_hashseed()
    torch.set_num_threads(int(os.environ.get("R18_THREADS", "1")))
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", choices=["B", "C"])
    ap.add_argument("--worker")
    ap.add_argument("--merge", action="store_true")
    a = ap.parse_args()
    if a.plan:
        print("\n".join(plan(a.plan)))
    elif a.worker:
        run(a.worker)
    elif a.merge:
        merge()
