# BJ1 full recompute (M1+M2), 20 seeds, all patched synthetic scripts.
# Runs sequentially; logs to bj1_run.log. GNN last (CPU, slowest).
import sys, time, traceback, io

sys.path.insert(0, ".")
sys.path.insert(0, "experiments")


def run(name, fn):
    t0 = time.time()
    try:
        fn()
        print(f"[BJ1] DONE {name} ({time.time() - t0:.0f}s)", flush=True)
        return True
    except Exception as e:
        print(f"[BJ1] FAIL {name}: {type(e).__name__} {e}", flush=True)
        traceback.print_exc()
        return False


import exp_multiplex

run("exp_multiplex", exp_multiplex.main)

import exp_tc_ablation

run("exp_tc_ablation", exp_tc_ablation.main)

import exp_tc_split

run("exp_tc_split", exp_tc_split.main)

import exp_layer_selection

run("exp_layer_selection", exp_layer_selection.main)

import exp_layer_by_threat

run("exp_layer_by_threat", exp_layer_by_threat.main)

import exp_osint_shuffle

run("exp_osint_shuffle", exp_osint_shuffle.main)

import exp_susceptibility

run("exp_susceptibility", exp_susceptibility.main)

import exp_extended

run("exp_extended", exp_extended.main)

import exp_sensitivity

run("exp_sensitivity", exp_sensitivity.main)

import exp_consistency

run("exp_consistency", exp_consistency.main)

import exp_content_fusion

run("exp_content_fusion", exp_content_fusion.main)

import exp_gnn_consistency

run("exp_gnn_consistency", exp_gnn_consistency.main)

print("[BJ1] ALL DONE", flush=True)
