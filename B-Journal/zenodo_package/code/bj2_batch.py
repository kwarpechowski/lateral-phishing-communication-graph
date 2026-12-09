# BJ2 batch: reruns na 20 seedach (M3/M4/M7/M8)
import sys, time, traceback

sys.path.insert(0, ".")
sys.path.insert(0, "experiments")


def run(name, fn):
    t0 = time.time()
    try:
        fn()
        print(f"[BJ2] DONE {name} ({time.time() - t0:.0f}s)", flush=True)
        return True
    except Exception as e:
        print(f"[BJ2] FAIL {name}: {type(e).__name__} {e}", flush=True)
        traceback.print_exc()
        return False


import exp_rhythm_drift

run("exp_rhythm_drift", exp_rhythm_drift.main)

import exp_layer_by_threat

run("exp_layer_by_threat", exp_layer_by_threat.main)

import exp_extended

run("exp_extended(ablation+sweeps)", exp_extended.main)

import exp_layer_selection

run("exp_layer_selection", exp_layer_selection.main)

import exp_sensitivity

run("exp_sensitivity(perseed)", exp_sensitivity.main)

print("[BJ2] BATCH DONE", flush=True)
