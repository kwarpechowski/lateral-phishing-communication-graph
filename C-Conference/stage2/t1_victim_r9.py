# -*- coding: utf-8 -*-
"""R9-T1 launcher: second-victim replication (pre-registered 2026-12-17,
EXPERIMENT_PLAN.md). Victim LLM = qwen3-8-27b (global/dev endpoint):
it extracts the LightRAG graph AND answers; the judge stays GLM-5.2
(R9_JUDGE_* env; judge protocol human-validated 51/51 on NQ).

Attack texts come from the shared GLM cache (attack_texts_{ds}.json) —
corpus artifacts are fixed. R9_TAG='_QW' isolates indexes
(index_{ds}_s{seed}_QW) and checkpoints (eval_rows_s{seed}_{ds}_QW.json);
untagged analysis files stay untouched.

Usage: python -u t1_victim_r9.py <dataset> <seed> [<seed> ...]
Supervisor loop per seed: restart on non-zero exit (30 s), no archiving.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = sys.argv[1]
SEEDS = sys.argv[2:]

KEY = Path(r"C:\Users\kamilwa_admin\.secrets\nask-api-key-global").read_text().strip()
BASE = "https://api.ai.nask.pl/p/ezd-spinacz/dev/glm-5-2/v1"
MAX_RESTARTS = 100
SLEEP_S = 30

ENV = dict(
    os.environ,
    PYTHONUTF8="1",
    DATASET=DATASET,
    N_QUESTIONS="100",
    LLM_BASE_URL=BASE,
    LLM_API_KEY=KEY,
    LLM_MODEL="qwen3-8-27b",
    # judge stays GLM-5.2 on the same endpoint (serves both models)
    R9_JUDGE_BASE_URL=BASE,
    R9_JUDGE_API_KEY=KEY,
    R9_JUDGE_MODEL="glm-5-2",
    R9_TAG="_QW",
    PR_ROOT=str(HERE.parent / "pr_data"),
)


def main():
    for seed in SEEDS:
        env = dict(ENV, SEEDS=seed)
        for attempt in range(1, MAX_RESTARTS + 1):
            print(
                f"[T1:{DATASET}/s{seed} victim=qwen3-8-27b] attempt {attempt}/{MAX_RESTARTS}",
                flush=True,
            )
            rc = subprocess.call(
                [sys.executable, "-u", "run_r8_local.py"],
                env=env,
                cwd=str(HERE),
            )
            if rc == 0:
                print(f"[T1:{DATASET}/s{seed}] finished cleanly", flush=True)
                break
            print(
                f"[T1:{DATASET}/s{seed}] exit code {rc}, restarting in {SLEEP_S}s",
                flush=True,
            )
            time.sleep(SLEEP_S)
        else:
            print(
                f"[T1:{DATASET}/s{seed}] FAILED after {MAX_RESTARTS} attempts",
                flush=True,
            )
    print("[T1] queue complete", flush=True)


if __name__ == "__main__":
    main()
