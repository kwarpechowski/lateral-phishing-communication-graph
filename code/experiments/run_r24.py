"""R24: kolejka przebiegow (wznawialna: gotowe ziarna sa pomijane).

Uzycie (z code/): .venv-r18/bin/python experiments/run_r24.py
Fazy: 1) tablicowe, 2) fuzja syntetyczna i SNAP, 3) GNN SNAP, 4) GNN Enron (2 procesy - pamiec).
"""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "experiments"))
LOGS = CODE / "results" / "r24_logs"
ENV = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1",
           ENRON_MAILDIR=str(CODE / "data" / "enron" / "maildir"))
ENRON_R = ["blast_det", "stealthy_det", "stealthy_emp", "adaptive_unbounded"]
SNAP_R = ENRON_R + ["adaptive_bounded"]
SNAP = ["college", "eu_temporal"]
SYN = [("cascade", "default")] + [("legal", r) for r in (
    "baseline", "legal-easy", "legal-hard", "stealth", "stealth+legal-hard")] + [
    ("stealth", k) for k in ("1", "2", "3", "5", "999")]


def real(mode, d, r, seeds):
    return ["exp_r24_real.py", mode, "--dataset", d, "--rezym", r, "--seeds", seeds]


PHASES = [
    ("tab_snap", 6, [real("tab", d, r, "0-19") for d in SNAP for r in SNAP_R]),
    ("tab_enron", 4, [real("tab", "enron", r, f"{lo}-{lo + 4}") for r in ENRON_R for lo in (0, 5, 10, 15)]),
    ("fus_syn", 7, [["exp_r24_fusion_syn.py", "--mode", m, "--regime", g, "--seeds", "0-19"] for m, g in SYN]),
    ("fus_snap", 6, [real("fus", d, r, "0-9") for d in SNAP for r in SNAP_R]),
    ("gnn_snap", 6, [real("gnn", d, r, "0-9") for d in SNAP for r in SNAP_R]),
    ("gnn_enron", 2, [real("gnn", "enron", r, "0-7") for r in ENRON_R]),
]


def run(job):
    name = "_".join(job).replace("--", "").replace(".py", "")
    with (LOGS / f"{name}.log").open("a") as f:
        rc = subprocess.call([sys.executable, str(CODE / "experiments" / job[0]), *job[1:]],
                             cwd=CODE, env=ENV, stdout=f, stderr=subprocess.STDOUT)
    if rc:
        print(f"[run_r24] FAIL rc={rc} {name}", flush=True)
    return rc


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    failed = 0
    for phase, workers, jobs in PHASES:
        print(f"[run_r24] start {phase}: {len(jobs)} zadan, {workers} procesow", flush=True)
        with ThreadPoolExecutor(workers) as ex:
            failed += sum(1 for rc in ex.map(run, jobs) if rc)
        print(f"[run_r24] koniec {phase}", flush=True)
    print(f"[run_r24] GOTOWE, nieudanych zadan: {failed}", flush=True)


if __name__ == "__main__":
    main()
