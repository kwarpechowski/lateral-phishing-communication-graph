# -*- coding: utf-8 -*-
"""R9: eval only the cells missing from eval_rows_s{seed}_{dataset}.json
(reuses the done_keys mechanism of exp_gate_r8: no R9_QA -> only missing
cells are answered/upserted). Usage: one_cell_eval_r9.py <dataset> <seed>"""

import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = sys.argv[1]
SEED = sys.argv[2]
KEY = Path(r"C:\Users\kamilwa_admin\.secrets\nask-api-key-2").read_text().strip()
BASE = "https://api.ai.nask.pl/p/angryglm/tst/glm-5-2/v1"
MAX_RESTARTS = 100
SLEEP_S = 120

ENV = dict(
    os.environ,
    PYTHONUTF8="1",
    DATASET=DATASET,
    N_QUESTIONS="100",
    SEEDS=SEED,
    LLM_BASE_URL=BASE,
    LLM_API_KEY=KEY,
    LLM_MODEL="glm-5-2",
    PR_ROOT=str(HERE.parent / "pr_data"),
    R9_WORK="1",
)


def main():
    for attempt in range(1, MAX_RESTARTS + 1):
        print(f"[one-cell:{DATASET}/s{SEED}] attempt {attempt}", flush=True)
        rc = subprocess.call(
            [sys.executable, "-u", "run_r8_local.py"], env=ENV, cwd=str(HERE)
        )
        if rc == 0:
            print(f"[one-cell:{DATASET}/s{SEED}] finished cleanly", flush=True)
            return 0
        print(
            f"[one-cell:{DATASET}/s{SEED}] exit {rc}, restart in {SLEEP_S}s", flush=True
        )
        time.sleep(SLEEP_S)
    return 1


if __name__ == "__main__":
    sys.exit(main())
