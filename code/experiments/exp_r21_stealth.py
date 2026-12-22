"""R21 (R21_PREREG.md, zaakceptowana c876429): co niesie przewage kontekstu recznego i czy atakujacy
ja omija, opozniajac przekazanie poza okno cech.

Bloki:
  A — ablacja cech kontekstu: harmonogram {det, emp (generator dotychczasowy), emp2 (R18, tlo 3 x atak det)},
      K in {1,2,3,5}, podzial {victim, joint}
  B — atakujacy opozniajacy: {det_nowrap (odniesienie), det_d3, det_d6} z generatora R18 przy tle ratio:3,
      K in {1,2,3}, podzial {victim, joint}
  C — obronca z szerszym oknem: det_d6, K in {2,3}, podzial joint, R21_WINDOW=6

Detektory: compa, compa_w (R19-B), tab_ctx, ctx_nofresh, ctx_nowave, fresh_bit, tab_1hop, gnn_temporal,
time_only; AUC i czulosc@1% w obu konwencjach (model@exp). Diagnostyka na ziarno: odsetek swiezosci
nadawcy w ataku i w tle (tydzien ataku), liczba zdarzen ataku, odrzuconych wysylek (R18), ataki w
treningu/tescie przy podziale joint.

Uzycie (z code/, R9_WEEKS=3):
  python experiments/exp_r21_stealth.py --plan
  python experiments/exp_r21_stealth.py --worker A,det,2,victim
  python experiments/exp_r21_stealth.py --merge   -> results/r21_perseed.csv, results/r21_diag.csv
Ziarna: R21_SEEDS (domyslnie 20).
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

SEEDS = list(range(int(os.environ.get("R21_SEEDS", "20"))))
KEEP = ("compa", "compa_w", "tab_ctx", "ctx_nofresh", "ctx_nowave", "fresh_bit", "tab_1hop",
        "gnn_temporal", "time_only")


def plan():
    out = []
    for split in ("victim", "joint"):
        for t in ("det", "emp", "emp2"):
            for K in (1, 2, 3, 5):
                out.append(f"A,{t},{K},{split}")
        for t in ("det_nowrap", "det_d3", "det_d6"):
            for K in (1, 2, 3):
                out.append(f"B,{t},{K},{split}")
    for K in (2, 3):
        out.append(f"C,det_d6,{K},joint")
    return out


def run(spec):
    block, timing, K, split = spec.split(",")
    K = int(K)
    W = 6 if block == "C" else 2
    os.environ.update(R19_EXPSENS="1", R19_COMPA_W="1", R19_SPLIT=split, R21_ABLATE="1", R21_WINDOW=str(W))
    import eval_split as ES
    import exp_cascade_stealth as ST

    sim = None
    if timing == "emp2" or block in ("B", "C"):
        import exp_r18_stealth as R18

        sim = lambda s, k, t, **kw: R18.simulate(s, k, t, "ratio:3", **kw)  # noqa: E731
    rows, diag = [], []
    for seed in SEEDS:
        res, *_ = ST._eval(seed, K, timing, sim=sim)
        g = dict(R18.DIAG) if sim is not None else dict(ST.GEN_DIAG)
        j = dict(ES.JOINT_DIAG) if split == "joint" else {}
        f = dict(ST.R21_DIAG)
        diag.append([block, timing, K, split, W, seed, round(f["fresh_att"], 4), round(f["fresh_ben"], 4),
                     g.get("n_attack"), g.get("n_dropped", 0), j.get("att_train", ""), j.get("att_test", "")])
        for k, (a, r) in res.items():
            if k.split("@")[0] in KEEP:
                rows.append([block, timing, K, split, W, seed, k, round(a, 4), round(r, 4)])
        print(f"  [r21 {spec}] seed {seed}: "
              + " ".join(f"{m}={res[m][0]:.3f}" for m in KEEP if m in res)
              + f" | fresh att/ben={f['fresh_att']:.2f}/{f['fresh_ben']:.2f}", flush=True)
    tag = spec.replace(",", "_")
    p = RESULTS / f"r21_part_{tag}_s{len(SEEDS)}.csv"
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        for r in rows:
            w.writerow(["row"] + r)
        for r in diag:
            w.writerow(["diag"] + r)
    print(f"[r21] -> {p}", flush=True)


def merge():
    rows, diag = [], []
    for p in sorted(RESULTS.glob("r21_part_*_s20.csv")):
        with p.open(encoding="utf-8") as fh:
            for r in csv.reader(fh):
                (rows if r[0] == "row" else diag).append(r[1:])
    with (RESULTS / "r21_perseed.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["block", "timing", "K", "split", "window", "seed", "model", "auc", "recall_fpr1"])
        w.writerows(rows)
    with (RESULTS / "r21_diag.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["block", "timing", "K", "split", "window", "seed", "fresh_att", "fresh_ben", "n_attack",
                    "n_dropped", "att_train", "att_test"])
        w.writerows(diag)
    print(f"[r21] merge: {len(rows)} wierszy, {len(diag)} diag", flush=True)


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
