"""Watchdog for the R8 experiments (run by Task Scheduler every 10 min).

Checks whether a supervisor for each dataset is alive; if not, launches one
detached (survives console/VPN deaths). All state via subprocess/JSON - no
encoding pitfalls.
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = Path(r"C:\Users\kamilwa_admin\.secrets\nask-api-key").read_text().strip()
# R9 tory rownolegle per-seed (merge_eval_rows scala eval_rows_s*_{ds}.json)
RUNS = [
    ("nq", "4", HERE / "sup_nq_b.log"),
    ("hotpotqa", "1,2", HERE / "sup_hp_a.log"),
    ("hotpotqa", "3,4", HERE / "sup_hp_b.log"),
]

DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP


def alive_count(dataset, seeds):
    out = subprocess.check_output(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
            "Where-Object {$_.CommandLine -match ('supervise_r8.py ' + '%s ' + '%s')}).Count "
            "| ConvertTo-Json" % (dataset, seeds),
        ],
        text=True,
    )
    return int(json.loads(out.strip() or "0"))


def main():
    for dataset, seeds, log in RUNS:
        try:
            n = alive_count(dataset, seeds)
        except Exception as e:
            print(f"[watchdog] count failed for {dataset}: {e}", flush=True)
            continue
        if n > 0:
            print(f"[watchdog] {dataset}: alive ({n})", flush=True)
            continue
        print(f"[watchdog] {dataset}: dead -> starting supervisor", flush=True)
        import os

        env = dict(
            os.environ,
            PYTHONUTF8="1",
            LLM_BASE_URL="https://api.ai.nask.pl/p/ezd-spinacz/dev/glm-5-2/v1",
            LLM_API_KEY=KEY,
            LLM_MODEL="glm-5-2",
            PR_ROOT=r"C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\pr_data",
        )
        with open(log, "a", encoding="utf-8") as lf:
            lf.write(
                f"[watchdog] {dataset}: (re)starting {__import__('time').ctime()}\n"
            )
            lf.flush()
            subprocess.Popen(
                [
                    r"C:\Users\kamilwa_admin\Desktop\doktorat\venv\Scripts\python.exe",
                    "-u",
                    str(HERE / "supervise_r8.py"),
                    dataset,
                    seeds,
                ],
                cwd=str(HERE),
                env=env,
                stdout=lf,
                stderr=subprocess.STDOUT,
                creationflags=DETACHED,
            )


if __name__ == "__main__":
    main()
