"""Auto-queue: waits for the NQ pipeline-1 run to finish, then starts HotpotQA.

Completion signal: stage2/results/gate_results_r8_nq.csv exists (written at the
end of exp_gate_r8.main()). If no run_r8/supervise process is alive and the
CSV is missing (crashed run), an alert file is written and the watcher keeps
waiting rather than starting a second dataset on a broken state.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV = HERE / "results" / "gate_results_r8_nq.csv"
ALERT = HERE / "r8_work" / "hotpot_queue_alert.txt"
POLL_S = 300


def run_alive():
    try:
        out = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
                "Where-Object {$_.CommandLine -match 'run_r8|supervise_r8'}).Count",
            ],
            text=True,
        )
        return int(out.strip() or "0") > 0
    except Exception:
        return True  # assume alive on check failure


def main():
    dead_streak = 0
    while True:
        if CSV.exists():
            print("[queue] NQ pipeline-1 complete -> starting HotpotQA", flush=True)
            break
        if run_alive():
            dead_streak = 0
        else:
            dead_streak += 1
            ALERT.write_text(
                f"run dead without CSV at {time.ctime()} (streak {dead_streak}); "
                "hotpot not started - investigate NQ run\n",
                encoding="utf-8",
            )
        time.sleep(POLL_S)

    cmd = [sys.executable, "-u", "supervise_r8.py"]
    env = dict(
        os.environ,
        PYTHONUTF8="1",
        LLM_BASE_URL=os.environ["LLM_BASE_URL"],
        LLM_API_KEY=os.environ["LLM_API_KEY"],
        LLM_MODEL=os.environ["LLM_MODEL"],
        PR_ROOT=os.environ["PR_ROOT"],
        DATASET="hotpotqa",
        N_QUESTIONS="100",
        SEEDS="0,1,2,3,4",
    )
    with open(HERE / "r8_hotpotqa.log", "w", encoding="utf-8") as log:
        rc = subprocess.call(
            cmd, cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT
        )
    print(f"[queue] hotpotqa supervisor exited rc={rc}", flush=True)


if __name__ == "__main__":
    main()
