"""R32 (R32_PREREG.md, zaakceptowana 30.12.2026): powtorzenie bloku A z R31 na grafach realnych, 5 nowych losowan.
Ten sam protokol (exp_r31.run_a_real), inne ziarna.

Uzycie (z code/):
  python experiments/exp_r32.py test                                   zgodnosc z R31
  python experiments/exp_r32.py run --arg <draw 1..5> --arg <dataset> --arg <rezym>
  python experiments/exp_r32.py all
  python experiments/exp_r32.py analyze
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RES = CODE / "results"
PARTS = RES / "r32_parts"
LOGS = RES / "r32_logs"
DETS = ("compa_wv", "compa", "hop1", "ctx")
DRAWS = (1, 2, 3, 4, 5)
GRAPHS = ("eu_temporal", "enron")
REZYMY = ("blast_det", "stealthy_det", "stealthy_emp", "adaptive_bounded")
RUNS = 40


def base(draw):
    return tuple(100000 + 10000 * draw + k for k in (0, 1000, 2000, 3000, 4000))


def run(draw, dataset, rezym):
    import torch

    import exp_r31 as P

    torch.set_num_threads(1)
    for i in range(RUNS):
        out = PARTS / f"d{draw}__{dataset}__{rezym}__seed{i}.csv"
        if out.exists():
            continue
        t0 = time.time()
        df = P.run_a_real(dataset, rezym, i, dets=DETS, base=base(draw))
        df.insert(0, "draw", draw)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".tmp")
        df.to_csv(tmp, index=False)
        tmp.rename(out)
        print(f"[r32] {out.stem} {time.time() - t0:.0f}s", flush=True)


def test():
    """run_a_real z domyslnymi ziarnami R31 i dodatkowym detektorem 1-hop daje wiersze R31."""
    import exp_r31 as P

    ok = 0
    for rz in ("blast_det", "stealthy_det", "adaptive_bounded"):
        for i in (0, 1):
            ref = pd.read_csv(RES / "r31_parts" / f"a_real__eu_temporal__{rz}__seed{i}.csv")
            rows = P.run_a_real("eu_temporal", rz, i, dets=DETS)
            for r in rows[rows.detector != "hop1"].itertuples():
                a = ref[(ref.detector == r.detector) & (ref.calibration == r.calibration)].iloc[0]
                assert abs(a.fpr - r.fpr) < 1e-12 and abs(a.share - r.share) < 1e-9, (rz, i, r.detector)
                ok += 1
    print(f"[r32] test zgodnosci z R31: {ok} wierszy identycznych")


def run_all():
    LOGS.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
               ENRON_MAILDIR=str(CODE / "data" / "enron_dedup" / "maildir"))

    def one(j):
        d, g, r = j
        with (LOGS / f"d{d}_{g}_{r}.log").open("a") as f:
            rc = subprocess.call([sys.executable, __file__, "run", "--arg", str(d), "--arg", g, "--arg", r], cwd=CODE,
                                 env=env, stdout=f, stderr=subprocess.STDOUT)
        print(f"[r32] {'FAIL rc=%d' % rc if rc else 'ok'} d{d} {g} {r}", flush=True)
        return rc

    failed = 0
    for graph, workers in (("eu_temporal", 6), ("enron", 3)):
        with ThreadPoolExecutor(workers) as ex:
            failed += sum(1 for rc in ex.map(one, [(d, graph, r) for d in DRAWS for r in REZYMY]) if rc)
    print(f"[r32] GOTOWE, nieudanych zadan: {failed}", flush=True)


def analyze():
    from r24_analyze import boot

    d = pd.concat([pd.read_csv(f) for f in sorted(PARTS.glob("d*.csv"))], ignore_index=True)
    rows = []
    for key, g in d.groupby(["dataset", "calibration", "detector", "draw", "rezym"]):
        n_rows, g = len(g), g[g.fpr.notna()]
        complete = n_rows == RUNS and len(g) >= 0.75 * RUNS
        f = g.fpr * 1000
        rows.append(dict(zip(["dataset", "calibration", "detector", "draw", "rezym"], key), fpr=float(f.mean()),
                         in_band=float(((f >= 0.5) & (f <= 2)).mean()), share=float(g.share.dropna().mean()),
                         runs=len(g), complete=complete))
    s = pd.DataFrame(rows)
    s.round(4).to_csv(RES / "r32_summary.csv", index=False)

    holds = []
    for (graph, cal, det, draw), g in s.groupby(["dataset", "calibration", "detector", "draw"]):
        ok = len(g) == len(REZYMY) and g.complete.all() and ((g.fpr >= 0.5) & (g.fpr <= 2)).all()
        holds.append(dict(dataset=graph, calibration=cal, detector=det, draw=draw, holds=bool(ok),
                          lo=round(g.fpr.min(), 2), hi=round(g.fpr.max(), 2)))
    h = pd.DataFrame(holds)
    h.to_csv(RES / "r32_holds.csv", index=False)

    pooled = []
    for key, g in d[d.fpr.notna()].groupby(["dataset", "calibration", "detector", "rezym"]):
        m, lo, hi, _p, n = boot(g.fpr * 1000)
        sm, slo, shi, _p2, _n = boot(g.share.dropna())
        pooled.append(dict(zip(["dataset", "calibration", "detector", "rezym"], key), fpr=round(m, 3), fpr_lo=round(lo, 3),
                           fpr_hi=round(hi, 3), share=round(sm, 4), share_lo=round(slo, 4), share_hi=round(shi, 4), runs=n))
    pd.DataFrame(pooled).to_csv(RES / "r32_pooled.csv", index=False)

    r = h[h.calibration == "rolling"]
    print("losowan trzymajacych budzet (prog kroczacy), z 10:")
    print(r.groupby("detector").holds.sum().to_string())
    w = int(r[r.detector == "compa_wv"].holds.sum())
    total = len(r[r.detector == "compa_wv"])
    v = [dict(hipoteza="H32-1", spelniona=("tak" if w == 10 else "NIE") if total == 10 else "nierozstrzygnieta",
              szczegoly=f"{w}/{total}")]

    x = s[(s.calibration == "rolling") & (s.rezym == "stealthy_det")].set_index(["dataset", "draw", "detector"]).share
    margins = []
    for graph in GRAPHS:
        for draw in DRAWS:
            if (graph, draw, "compa_wv") in x.index:
                other = max(x.loc[(graph, draw, k)] for k in ("compa", "hop1", "ctx"))
                margins.append((graph, draw, float(x.loc[(graph, draw, "compa_wv")]), float(other)))
    ok = len(margins) == 10 and all(a - b >= 0.10 for _g, _d, a, b in margins)
    v.append(dict(hipoteza="H32-2", spelniona=("tak" if ok else "NIE") if len(margins) == 10 else "nierozstrzygnieta",
                  szczegoly="; ".join(f"{g} d{dr}: {a:.3f} vs {b:.3f}" for g, dr, a, b in margins)))
    pd.DataFrame(v).to_csv(RES / "r32_verdicts.csv", index=False)
    for row in v:
        print(row["hipoteza"], row["spelniona"], row["szczegoly"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("block", choices=["test", "run", "all", "analyze"])
    ap.add_argument("--arg", action="append", default=[])
    a = ap.parse_args()
    if a.block == "all":
        return run_all()
    if a.block == "analyze":
        return analyze()
    assert os.environ.get("PYTHONHASHSEED") == "0", "ustaw PYTHONHASHSEED=0"
    if a.block == "test":
        return test()
    draw, dataset, rezym = a.arg
    if dataset == "enron":
        assert "enron_dedup" in os.environ.get("ENRON_MAILDIR", ""), "ustaw ENRON_MAILDIR=data/enron_dedup/maildir"
    run(int(draw), dataset, rezym)


if __name__ == "__main__":
    main()
