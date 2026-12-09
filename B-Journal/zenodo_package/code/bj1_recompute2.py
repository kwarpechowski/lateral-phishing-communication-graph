import sys, time, traceback
sys.path.insert(0, '.'); sys.path.insert(0, 'experiments')

def run(name, fn):
    t0 = time.time()
    try:
        fn(); print(f"[BJ1] DONE {name} ({time.time()-t0:.0f}s)", flush=True); return True
    except Exception as e:
        print(f"[BJ1] FAIL {name}: {type(e).__name__} {e}", flush=True); traceback.print_exc(); return False

import exp_tc_split
run('exp_tc_split', exp_tc_split.main)
import exp_sensitivity
run('exp_sensitivity', exp_sensitivity.main)
print("[BJ1] ROUND2 DONE", flush=True)
