"""R28: kolejka przebiegow (wznawialna). Uzycie (z code/): .venv-r18/bin/python experiments/run_r28.py"""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
LOGS = CODE / "results" / "r28_logs"
ENV = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
           ENRON_MAILDIR=str(CODE / "data" / "enron_dedup" / "maildir"))
REAL_R = ["stealthy_det", "stealthy_emp"]
SNAP = ["college", "eu_temporal"]
K = ["1", "2", "3", "5", "999"]


def job(block, seeds, *args):
    return [block, *[x for a in args for x in ("--arg", a)], "--seeds", seeds]


PHASES = [
    ("tab_dly", 6,
     [job("tab", "100-119", d, r) for d in SNAP + ["enron"] for r in REAL_R]
     + [job("dly", "100-119", d, k) for d in ("1", "3", "6") for k in ("2", "3")]),
    ("studyA", 6, [job("a", "100-119", "60", t, k) for t in ("det", "emp") for k in K]),
    ("blokC", 6, [job("c", "0-39", r) for r in ("default", "1", "2", "3", "999")]),
    ("studyA20", 6, [job("a", "100-119", "20", t, k) for t in ("det", "emp") for k in K]),
    ("gnn_snap", 6, [job("gnn", "100-109", d, r) for d in SNAP for r in REAL_R]),
    ("gnn_enron", 2, [job("gnn", "100-107", "enron", r) for r in REAL_R]),
]


def run(j):
    name = "_".join(j).replace("--arg_", "").replace("--", "")
    with (LOGS / f"{name}.log").open("a") as f:
        rc = subprocess.call([sys.executable, str(CODE / "experiments" / "exp_r28.py"), *j], cwd=CODE, env=ENV,
                             stdout=f, stderr=subprocess.STDOUT)
    if rc:
        print(f"[run_r28] FAIL rc={rc} {name}", flush=True)
    return rc


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    failed = 0
    for phase, workers, jobs in PHASES:
        print(f"[run_r28] start {phase}: {len(jobs)} zadan", flush=True)
        with ThreadPoolExecutor(workers) as ex:
            failed += sum(1 for rc in ex.map(run, jobs) if rc)
        print(f"[run_r28] koniec {phase}", flush=True)
    print(f"[run_r28] GOTOWE, nieudanych zadan: {failed}", flush=True)


if __name__ == "__main__":
    main()
