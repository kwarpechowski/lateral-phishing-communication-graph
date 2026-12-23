"""R25: kolejka przebiegow (wznawialna). Uzycie (z code/): .venv-r18/bin/python experiments/run_r25.py"""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
LOGS = CODE / "results" / "r25_logs"
ENV = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1")

JOBS = (
    [["A", "--regime", r, "--seeds", "0-19"] for r in ("default", "1", "2", "3", "999")]
    + [["B", "--seeds", f"{lo}-{lo + 4}"] for lo in (0, 5, 10, 15)]
    + [["C", "--seeds", f"{lo}-{lo + 4}"] for lo in (0, 5, 10, 15)]
    + [["D", "--scale", s, "--seeds", "0-9"] for s in ("0", "240", "1600")]
)


def run(job):
    name = "_".join(job).replace("--", "")
    with (LOGS / f"{name}.log").open("a") as f:
        rc = subprocess.call([sys.executable, str(CODE / "experiments" / "exp_r25.py"), *job], cwd=CODE, env=ENV,
                             stdout=f, stderr=subprocess.STDOUT)
    print(f"[run_r25] {'OK' if not rc else 'FAIL rc=' + str(rc)} {name}", flush=True)
    return rc


def main():
    LOGS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        failed = sum(1 for rc in ex.map(run, JOBS) if rc)
    print(f"[run_r25] GOTOWE, nieudanych zadan: {failed}", flush=True)


if __name__ == "__main__":
    main()
