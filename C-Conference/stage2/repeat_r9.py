# -*- coding: utf-8 -*-
"""R9-1.2 repeat launcher: re-run an invalid seed from scratch.

Usage: python -u repeat_r9.py <dataset> <seed>

Per pre-registered criterion (EXPERIMENT_PLAN.md 2026-12-09, R9-C0.2) an
invalid run is repeated with the same seed. States are cumulative and a
rebuilt index changes every state's contexts, so the repeat is a FULL seed
re-run on a fresh workdir:

1. archive the seed's checkpoints to ckpt/r9_backup/ (contexts, indexed,
   det_rows, prov_tables, eval_rows) — the run rewrites them fresh;
2. create r8_work/index_{ds}_s{seed}_r9/ and copy the LLM response cache from
   the old index so entity/relation extraction is cache-hit;
3. run run_r8_local.py with R9_WORK=1 (fresh workdir) under a supervisor
   loop (restart on non-zero exit, as in R8).

The root-cause fix in exp_gate_r8.py (insert validated before state_done)
means a restart now re-inserts and rebuilds contexts instead of caching
poison-free ones.
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
DATASET = sys.argv[1]
SEED = sys.argv[2]
SUFFIX = f"_{DATASET}"

KEY = Path(r"C:\Users\kamilwa_admin\.secrets\nask-api-key-2").read_text().strip()
BASE = "https://api.ai.nask.pl/p/angryglm/tst/glm-5-2/v1"
# R9-1.4: allow endpoint/key override via env (e.g. the global/dev deployment
# with its own rate limit, same glm-5-2 model) so parallel lanes don't
# contend for a single key's quota.
if os.environ.get("R9_LLM_BASE_URL"):
    BASE = os.environ["R9_LLM_BASE_URL"]
if os.environ.get("R9_LLM_KEY_FILE"):
    KEY = Path(os.environ["R9_LLM_KEY_FILE"]).read_text().strip()
MAX_RESTARTS = 100
SLEEP_S = 30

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


def archive():
    bak = CKPT / "r9_backup"
    bak.mkdir(exist_ok=True)
    for name in (
        f"contexts_s{SEED}{SUFFIX}.json",
        f"indexed_s{SEED}{SUFFIX}.json",
        f"det_rows_s{SEED}{SUFFIX}.json",
        f"prov_tables_s{SEED}{SUFFIX}.json",
        f"eval_rows_s{SEED}{SUFFIX}.json",
    ):
        p = CKPT / name
        if p.exists():
            dst = bak / f"{name}.bak"
            if dst.exists():
                dst = bak / f"{name}.bak.{int(time.time())}"
            shutil.move(str(p), str(dst))
            print(f"[repeat] archived {name} -> {dst.name}")
    old = WORK / f"index_{DATASET}_s{SEED}"
    new = WORK / f"index_{DATASET}_s{SEED}_r9"
    if not new.exists():
        new.mkdir(parents=True)
        cache = old / "kv_store_llm_response_cache.json"
        if cache.exists():
            shutil.copy(str(cache), str(new / "kv_store_llm_response_cache.json"))
            print(
                f"[repeat] LLM extraction cache copied ({cache.stat().st_size // 1024} KiB)"
            )
    else:
        print("[repeat] fresh workdir already exists (resume)")


def main():
    archive()
    for attempt in range(1, MAX_RESTARTS + 1):
        print(
            f"[repeat:{DATASET}/s{SEED}] attempt {attempt}/{MAX_RESTARTS}", flush=True
        )
        rc = subprocess.call(
            [sys.executable, "-u", "run_r8_local.py"],
            env=ENV,
            cwd=str(HERE),
        )
        if rc == 0:
            print(f"[repeat:{DATASET}/s{SEED}] experiment finished cleanly", flush=True)
            return 0
        print(
            f"[repeat:{DATASET}/s{SEED}] exit code {rc}, restarting in {SLEEP_S}s",
            flush=True,
        )
        time.sleep(SLEEP_S)
    return 1


if __name__ == "__main__":
    sys.exit(main())
