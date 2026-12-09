# -*- coding: utf-8 -*-
"""R9 repeat lanes: sequential queues of invalid seeds, 2 parallel lanes.

Lane A: hotpotqa s4 -> s2 -> s0
Lane B: nq s4 -> s3 -> hotpotqa s1 -> s3

Each entry runs repeat_r9.py (full seed re-run on fresh workdir).
Usage: python -u lanes_r9.py A|B
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANES = {
    "A": [("hotpotqa", "4"), ("hotpotqa", "2"), ("hotpotqa", "0")],
    "B": [("nq", "4"), ("nq", "3"), ("hotpotqa", "1"), ("hotpotqa", "3")],
}


def main():
    lane = sys.argv[1]
    for ds, seed in LANES[lane]:
        print(f"[lane {lane}] starting {ds} s{seed}", flush=True)
        rc = subprocess.call(
            [sys.executable, "-u", str(HERE / "repeat_r9.py"), ds, seed],
            cwd=str(HERE),
        )
        print(f"[lane {lane}] {ds} s{seed} done rc={rc}", flush=True)
    print(f"[lane {lane}] queue complete", flush=True)


if __name__ == "__main__":
    main()
