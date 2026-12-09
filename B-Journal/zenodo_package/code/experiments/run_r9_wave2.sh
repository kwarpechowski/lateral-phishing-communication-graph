#!/usr/bin/env bash
# R9 Etap 1 — wave 2: harness 2 (cascadebench) — Tab. 5 + Rigor + label noise + surgical
set -u
cd "$(dirname "$0")/.."
mkdir -p logs_r9
PY="${PY:-py -3.12}"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

launch() {
    local name="$1"; shift
    echo "[wave2] launch $name"
    ( eval "$*" > "logs_r9/$name.log" 2>&1 ) &
}

# Tab. 5 (a): stealth sweep — 10 blokow (det/emp x K=1,2,3,5 + blast)
for timing in det emp; do
  for K in 1 2 3 5; do
    launch "cb_stealth_${timing}_K${K}" "$PY experiments/exp_cb_stealth.py --worker ${timing},K=${K}"
  done
  launch "cb_stealth_${timing}_blast" "$PY experiments/exp_cb_stealth.py --worker ${timing},blast"
done

# Rigor: kontrasty headline_ci — 3 protokoly (det / off_hours 15% / emp)
launch headline_det "$PY -c \"import sys; sys.path.insert(0,'.'); sys.path.insert(0,'experiments'); from cascadebench.experiments import headline_ci; import torch; torch.set_num_threads(2); headline_ci(seeds=20)\""
launch headline_oh  "$PY -c \"import sys; sys.path.insert(0,'.'); sys.path.insert(0,'experiments'); from cascadebench.experiments import headline_ci; import torch; torch.set_num_threads(2); headline_ci(seeds=20, off_hours=0.15, tag='_oh')\""
launch headline_emp "$PY -c \"import sys; sys.path.insert(0,'.'); sys.path.insert(0,'experiments'); from cascadebench.experiments import headline_ci; import torch; torch.set_num_threads(2); headline_ci(seeds=20, timing='emp', tag='_emp')\""

wait
echo "[wave2] DONE (bez labelnoise/surgical — osobno)"
