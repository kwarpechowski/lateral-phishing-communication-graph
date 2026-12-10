# -*- coding: utf-8 -*-
"""R9-C4 ablation launcher: gate-scope ablation (E/W) with supervisor restarts.
Usage: python -u run_ablation_r9.py <dataset> <seeds-comma>"""

import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = sys.argv[1]
SEEDS = sys.argv[2]

KEY = Path(r"C:\Users\kamilwa_admin\.secrets\nask-api-key-2").read_text().strip()
BASE = "https://api.ai.nask.pl/p/angryglm/tst/glm-5-2/v1"
MAX_RESTARTS = 100
SLEEP_S = 120

ENV = dict(
    os.environ,
    PYTHONUTF8="1",
    DATASET=DATASET,
    SEEDS=SEEDS,
    N_QUESTIONS="100",
    LLM_BASE_URL=BASE,
    LLM_API_KEY=KEY,
    LLM_MODEL="glm-5-2",
    PR_ROOT=str(HERE.parent / "pr_data"),
)


def main():
    for attempt in range(1, MAX_RESTARTS + 1):
        print(
            f"[ablation:{DATASET}/{SEEDS}] attempt {attempt}/{MAX_RESTARTS}", flush=True
        )
        rc = subprocess.call(
            [sys.executable, "-u", "ablation_gate_r9.py"],
            env=ENV,
            cwd=str(HERE),
        )
        if rc == 0:
            print(f"[ablation:{DATASET}/{SEEDS}] finished cleanly", flush=True)
            return 0
        print(
            f"[ablation:{DATASET}/{SEEDS}] exit {rc}, restart in {SLEEP_S}s", flush=True
        )
        time.sleep(SLEEP_S)
    return 1


if __name__ == "__main__":
    sys.exit(main())
