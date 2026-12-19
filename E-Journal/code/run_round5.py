"""Run round 5 (PLAN.md Wpis 12): python run_round5.py  ->  results/round5_runs.csv"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e_loop.round5 import FROZEN5, run_round5  # noqa: E402

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

if __name__ == "__main__":
    rows = run_round5(RESULTS)
    print(f"round 5: {len(rows)} runs written (config {FROZEN5})")
