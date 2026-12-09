#!/usr/bin/env bash
# R9 Etap 1 — kolejka A-E2 (realtime, oba warianty adaptacyjne, wszystkie seedy)
# + wave 3 (labelnoise + surgical) + finalize (merge, boot_ci, gen_tables).
# Odporna na restarty: pomija istniejace per-seed CSV.
set -u
cd "$(dirname "$0")/.."
mkdir -p logs_r9
PY="${PY:-py -3.12}"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2

pool_wait() {  # pool_wait <max>
    while [ "$(jobs -rp | wc -l)" -ge "$1" ]; do sleep 20; done
}

log() { echo "[$(date +%H:%M:%S)] $*"; }

# brama: czekaj az wave-1 (stealth harnessu 1) zwolni rdzenie
while [ "$(ls results/exp_cascade_stealth_part_*.csv 2>/dev/null | wc -l)" -lt 10 ]; do
  log "czekam na stealth parts ($(ls results/exp_cascade_stealth_part_*.csv 2>/dev/null | wc -l)/10)"
  sleep 120
done
log "stealth wave-1 complete — start kolejki A-E2"

# ---------- A-E2: SNAP (college, eu_temporal) x {adaptive_unbounded, adaptive_bounded} x seeds 0-9 ----------
for ds in college eu_temporal; do
  for variant in adaptive_unbounded adaptive_bounded; do
    for seed in 0 1 2 3 4 5 6 7 8 9; do
      out="results/exp_cascade_realgraphs_temporal_${ds}_${variant}_emp_seed${seed}.csv"
      if [ -f "$out" ]; then log "skip $ds $variant seed$seed (jest)"; continue; fi
      pool_wait 6
      log "snap $ds $variant seed$seed"
      ( $PY experiments/exp_cascade_realgraphs_temporal.py --dataset "$ds" --seed "$seed" --rezym "$variant" \
          > "logs_r9/rt_${ds}_${variant}_s${seed}.log" 2>&1 ) &
    done
  done
done
wait
log "SNAP A-E2 done"

# ---------- A-E2: Enron full x {adaptive_unbounded, adaptive_bounded} x seeds 0-7 ----------
for variant in adaptive_unbounded adaptive_bounded; do
  for seed in 0 1 2 3 4 5 6 7; do
    out="results/exp_cascade_realtime_enron_full_${variant}_emp_seed${seed}.csv"
    if [ -f "$out" ]; then log "skip enron $variant seed$seed (jest)"; continue; fi
    pool_wait 2
    log "enron $variant seed$seed"
    ( $PY experiments/exp_cascade_realtime_enron_full.py --seed "$seed" --rezym "$variant" \
        > "logs_r9/rt_enron_${variant}_s${seed}.log" 2>&1 ) &
  done
done
wait
log "Enron A-E2 done"

# ---------- merge obu realtime rodzin ----------
$PY experiments/exp_cascade_realgraphs_temporal.py --merge > logs_r9/merge_snap.log 2>&1
$PY experiments/exp_cascade_realtime_enron_full.py --merge > logs_r9/merge_enron.log 2>&1
log "merges done"

# ---------- wave 3: label noise + surgical (harness 2) ----------
( $PY experiments/exp_cb_stealth.py labelnoise > logs_r9/cb_labelnoise.log 2>&1 ) &
( $PY experiments/exp_cb_stealth.py surgical  > logs_r9/cb_surgical.log 2>&1 ) &
wait
log "wave3 done"

# ---------- finalize: merge stealth + CI + tabele ----------
$PY experiments/exp_cascade_stealth.py --merge > logs_r9/merge_stealth.log 2>&1
$PY experiments/exp_cb_stealth.py --merge    > logs_r9/merge_cb_stealth.log 2>&1
$PY analysis/boot_ci.py > logs_r9/boot_ci.log 2>&1
$PY -W ignore analysis/gen_tables.py > logs_r9/gen_tables.log 2>&1
log "ALL DONE"
