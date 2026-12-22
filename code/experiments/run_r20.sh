#!/bin/sh
# R20: kolejka przebiegow (uruchamiac z katalogu code/). PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r20.sh
set -u
PY=${PY:-python}
NPROC=${NPROC:-8}
LOG=${LOG:-results/r20_logs}
mkdir -p "$LOG/jobs"
export PYTHONHASHSEED=0 R9_WEEKS=3
export R18_THREADS=${R18_THREADS:-1} TORCH_THREADS=${R18_THREADS:-1} OMP_NUM_THREADS=${R18_THREADS:-1}
JOBS="$LOG/jobs.txt"
: > "$JOBS"
echo "R15_SEEDS=20 $PY experiments/exp_cascade.py joint > $LOG/hier_joint.log 2>&1" >> "$JOBS"
for W in $($PY experiments/exp_r20_stealth.py --plan); do
  echo "$PY experiments/exp_r20_stealth.py --worker $W > $LOG/$(echo $W | tr ',' '_').log 2>&1" >> "$JOBS"
done
rm -f "$LOG"/jobs/*.sh
i=0
while IFS= read -r line; do
  i=$((i + 1)); f="$LOG/jobs/$(printf %03d $i).sh"
  printf '%s\nrc=$?\necho "[done rc=$rc] %s" >> %s/done.txt\n' "$line" "$(basename "$f")" "$LOG" > "$f"
done < "$JOBS"
echo "[r20] $(wc -l < "$JOBS") zadan, $NPROC rownolegle; logi: $LOG"
ls "$LOG"/jobs/*.sh | xargs -n 1 -P "$NPROC" sh
$PY experiments/exp_r20_stealth.py --merge > "$LOG/merge.log" 2>&1
echo "[r20] koniec: $(date)" >> "$LOG/done.txt"
