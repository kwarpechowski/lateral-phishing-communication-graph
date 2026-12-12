# -*- coding: utf-8 -*-
"""R9-C2.3 qa re-eval: collect per-question rows for a VALID seed on cached
contexts (no re-indexing, no workdir change). Pre-registered in
EXPERIMENT_PLAN.md 2026-12-09 (R9-C2.3).

Usage: python -u qa_reeval_r9.py <dataset> <seed>

Notes:
- R9_QA=1 empties done_keys -> every cell of the seed is re-answered and
  re-judged on the cached contexts; eval_rows_s{seed} cells are upserted.
- Detection rows stay checkpointed (det_rows_s{seed} exists -> skip).
- NQ s0 caveat: the legacy index_nq_s0 does not contain the attack docs
  (they were indexed in a workdir that did not survive); its cached contexts
  do contain the poison (planted 0.91-0.99), so the re-eval reproduces the
  original protocol from the surviving artifacts; gate tables are computed
  on the corpus-only index (unknown chunks pass the gate), which matches the
  flat gate behavior observed for this seed in R8. Documented in
  R9_CHANGES.md.
"""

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
    R9_QA="1",
)
if len(sys.argv) > 3 and sys.argv[3] == "r9work":
    ENV["R9_WORK"] = "1"  # eval against the _r9 repeat index


def main():
    for attempt in range(1, MAX_RESTARTS + 1):
        print(
            f"[qa-reeval:{DATASET}/s{SEED}] attempt {attempt}/{MAX_RESTARTS}",
            flush=True,
        )
        rc = subprocess.call(
            [sys.executable, "-u", "run_r8_local.py"],
            env=ENV,
            cwd=str(HERE),
        )
        if rc == 0:
            print(f"[qa-reeval:{DATASET}/s{SEED}] finished cleanly", flush=True)
            return 0
        print(
            f"[qa-reeval:{DATASET}/s{SEED}] exit {rc}, restart in {SLEEP_S}s",
            flush=True,
        )
        time.sleep(SLEEP_S)
    return 1


if __name__ == "__main__":
    sys.exit(main())
