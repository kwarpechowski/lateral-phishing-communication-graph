#!/bin/sh
# R18: wszystkie przebiegi z R18_RUN.md jako jedna kolejka (uruchamiac z katalogu code/).
# Uzycie: PY=.venv-r18/bin/python NPROC=5 sh experiments/run_r18.sh
set -u
PY=${PY:-python}
NPROC=${NPROC:-5}
LOG=${LOG:-results/r18_logs}
mkdir -p "$LOG"
export PYTHONHASHSEED=0 R9_WEEKS=3
JOBS="$LOG/jobs.txt"
: > "$JOBS"
# najdluzsze najpierw: R18-C (skala 200 org.)
for E in 120 80; do
  echo "R18_EPOCHS=$E R15_SEEDS=10 $PY experiments/exp_cascade.py org scaleN=1600 > $LOG/C_1600_e$E.log 2>&1" >> "$JOBS"
done
echo "for s in 0 1 2 3 4 5 6 7; do $PY experiments/exp_cascade_realtime_enron.py --r18 --seed \$s; done > $LOG/E_enron.log 2>&1" >> "$JOBS"
for D in email-Eu-core CollegeMsg; do
  echo "$PY experiments/exp_cascade_realgraphs.py --r18 --only $D > $LOG/E_$D.log 2>&1" >> "$JOBS"
done
for E in 120 80; do
  echo "R18_EPOCHS=$E R15_SEEDS=10 $PY experiments/exp_cascade.py org scaleN=240 > $LOG/C_240_e$E.log 2>&1" >> "$JOBS"
  echo "R18_EPOCHS=$E R15_SEEDS=10 $PY experiments/exp_cascade.py org > $LOG/C_19_e$E.log 2>&1" >> "$JOBS"
done
echo "$PY experiments/exp_cb_stealth.py r18_surgical > $LOG/D.log 2>&1" >> "$JOBS"
for B in $($PY experiments/exp_r18_stealth.py --plan B) $($PY experiments/exp_r18_stealth.py --plan A); do
  t=$(echo "$B" | tr ',:' '__')
  echo "$PY experiments/exp_r18_stealth.py --worker $B > $LOG/AB_$t.log 2>&1" >> "$JOBS"
done
echo "[r18] $(wc -l < "$JOBS") zadan, $NPROC rownolegle; logi: $LOG"
tr '\n' '\0' < "$JOBS" | xargs -0 -P "$NPROC" -I{} sh -c '{}; echo "[done rc=$?] {}" >> '"$LOG"'/done.txt'
$PY experiments/exp_r18_stealth.py --merge > "$LOG/merge.log" 2>&1
$PY experiments/r18_analyze.py > "$LOG/analyze.log" 2>&1
echo "[r18] koniec: $(date)" >> "$LOG/done.txt"
