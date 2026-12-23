"""R27: kolejka przebiegow (wznawialna). Uzycie (z code/): .venv-r18/bin/python experiments/run_r27.py"""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
LOGS = CODE / "results" / "r27_logs"
ENV = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
           ENRON_MAILDIR=str(CODE / "data" / "enron_dedup" / "maildir"))
ENRON_R = ["blast_det", "stealthy_det", "stealthy_emp", "adaptive_unbounded"]
SNAP_R = ENRON_R + ["adaptive_bounded"]
SNAP = ["college", "eu_temporal"]
REG = ["default", "1", "2", "3", "999"]
SYN = [("cascade", "default")] + [("legal", r) for r in (
    "baseline", "legal-easy", "legal-hard", "stealth", "stealth+legal-hard")] + [("stealth", k) for k in ("1", "2", "3", "5", "999")]


def job(block, seeds, *args):
    return [block, *[x for a in args for x in ("--arg", a)], "--seeds", seeds]


PHASES = [
    ("lekkie", 6,
     [job("dens", "0-19", k) for k in ("2", "3")] + [job("cb", "0-19", k) for k in ("noise", "fanout")]
     + [job("hier", "0-19")] + [job("stealth", "0-19", t, k) for t in ("det", "emp") for k in ("1", "2", "3", "5", "999")]
     + [job("inc", "0-39", r) for r in REG] + [job("tab", "0-19", "enron", r) for r in ENRON_R]),
    ("org_fsyn", 6, [job("org", "0-9", s) for s in ("0", "240", "1600")]
     + [job("fsyn", "0-19", m, g) for m, g in SYN]),
    ("snap", 6, [job("gnn", "0-9", d, r) for d in SNAP for r in SNAP_R]
     + [job("fus", "0-9", d, r) for d in SNAP for r in SNAP_R]),
    ("gnn_enron", 2, [job("gnn", "0-7", "enron", r) for r in ENRON_R]),
]


def run(j):
    name = "_".join(j).replace("--arg_", "").replace("--", "")
    with (LOGS / f"{name}.log").open("a") as f:
        rc = subprocess.call([sys.executable, str(CODE / "experiments" / "exp_r27.py"), *j], cwd=CODE, env=ENV,
                             stdout=f, stderr=subprocess.STDOUT)
    if rc:
        print(f"[run_r27] FAIL rc={rc} {name}", flush=True)
    return rc


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    failed = 0
    for phase, workers, jobs in PHASES:
        print(f"[run_r27] start {phase}: {len(jobs)} zadan", flush=True)
        with ThreadPoolExecutor(workers) as ex:
            failed += sum(1 for rc in ex.map(run, jobs) if rc)
        print(f"[run_r27] koniec {phase}", flush=True)
    print(f"[run_r27] GOTOWE, nieudanych zadan: {failed}", flush=True)


if __name__ == "__main__":
    main()
