"""Supervisor for run_r8_local.py with dataset-tagged command line.

Usage: python -u supervise_r8.py <dataset> <seeds>

The dataset/seeds are passed as argv so a Task Scheduler watchdog can
distinguish running experiments by CommandLine. Restarts the checkpointed
experiment on non-zero exit (transient LLM-endpoint outages).

The child env extends os.environ (SystemRoot etc. are required by winsock;
a stripped env makes asyncio fail with WinError 10106).
"""

import os
import subprocess
import sys
import time

DATASET = sys.argv[1]
SEEDS = sys.argv[2]

MAX_RESTARTS = 100
SLEEP_S = 120

ENV = dict(os.environ, PYTHONUTF8="1", DATASET=DATASET, N_QUESTIONS="100", SEEDS=SEEDS)

for attempt in range(1, MAX_RESTARTS + 1):
    print(f"[supervisor:{DATASET}] attempt {attempt}/{MAX_RESTARTS}", flush=True)
    rc = subprocess.call(
        [sys.executable, "-u", "run_r8_local.py"],
        env=ENV,
        cwd=os.getcwd(),
    )
    if rc == 0:
        print(f"[supervisor:{DATASET}] experiment finished cleanly", flush=True)
        break
    print(
        f"[supervisor:{DATASET}] exit code {rc}, restarting in {SLEEP_S}s", flush=True
    )
    time.sleep(SLEEP_S)
else:
    sys.exit(1)
