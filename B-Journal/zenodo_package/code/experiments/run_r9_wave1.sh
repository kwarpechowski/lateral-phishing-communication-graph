#!/usr/bin/env bash
# R9 Etap 1 — wave 1: harness 1 (exp_cascade + pochodne), stealth workers (A-E1), B (multiplex, rhythm_audit)
# Uruchamiac z katalogu code/:  bash experiments/run_r9_wave1.sh
set -u
cd "$(dirname "$0")/.."
mkdir -p logs_r9
PY="${PY:-py -3.12}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

launch() {  # launch <name> <cmd...>
    local name="$1"; shift
    echo "[wave1] launch $name"
    ( eval "$*" > "logs_r9/$name.log" 2>&1 ) &
}

# --- harness 1: Tab. 3 (detectors), inductive (org + skale), sweep (S2) ---
launch cascade     "$PY experiments/exp_cascade.py"
launch cascade_org "$PY experiments/exp_cascade.py org"
launch scale240    "$PY experiments/exp_cascade.py scaleN=240 org"
launch scale1600   "$PY experiments/exp_cascade.py scaleN=1600 org"
launch sweep       "$PY experiments/exp_cascade_sweep.py"
launch fpr         "$PY experiments/exp_cascade_fpr.py"
launch legal       "$PY experiments/exp_legal_cascade.py"
launch tgn         "$PY experiments/exp_cascade_tgn.py"

# --- Tab. 4: stealth workers (det/emp x K in {1,2,3,5,999}) ---
for timing in det emp; do
  for K in 1 2 3 5 999; do
    launch "stealth_${timing}_${K}" "$PY experiments/exp_cascade_stealth.py --worker ${timing},${K}"
  done
done

# --- B ---
launch multiplex   "$PY experiments/exp_multiplex.py"
launch rhythm_audit "$PY experiments/exp_enron_rhythm_audit.py"

wait
echo "[wave1] DONE"
