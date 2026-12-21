#!/bin/sh
# R19: bloki lokalne B, C, D z R19_PREREG.md jako jedna kolejka (uruchamiac z katalogu code/).
# R19-E liczy osobno experiments/exp_r19_enron.py; R19-A (bramka) wymaga LLM i ma osobna instrukcje.
# Uzycie: PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r19.sh
set -u
PY=${PY:-python}
NPROC=${NPROC:-8}
LOG=${LOG:-results/r19_logs}
mkdir -p "$LOG/jobs"
export PYTHONHASHSEED=0 R9_WEEKS=3
export R18_THREADS=${R18_THREADS:-1} TORCH_THREADS=${R18_THREADS:-1} OMP_NUM_THREADS=${R18_THREADS:-1}
JOBS="$LOG/jobs.txt"
: > "$JOBS"
echo "R15_SEEDS=20 $PY experiments/exp_cascade.py cascade > $LOG/C_hier_cascade.log 2>&1" >> "$JOBS"
if [ -f data/fb15k237/train.txt ]; then
  echo "R19_INSERT=1 $PY experiments/exp_kg_poison_fb15k.py > $LOG/D_fb15k_insert.log 2>&1" >> "$JOBS"
else
  echo "[r19] brak data/fb15k237/train.txt — R19-D pominiety (pobierz FB15k-237)" >&2
fi
for W in $($PY experiments/exp_r19_stealth.py --plan B) $($PY experiments/exp_r19_stealth.py --plan C); do
  echo "$PY experiments/exp_r19_stealth.py --worker $W > $LOG/$(echo $W | tr ',' '_').log 2>&1" >> "$JOBS"
done
rm -f "$LOG"/jobs/*.sh
i=0
while IFS= read -r line; do
  i=$((i + 1)); f="$LOG/jobs/$(printf %03d $i).sh"
  printf '%s\nrc=$?\necho "[done rc=$rc] %s" >> %s/done.txt\n' "$line" "$(basename "$f")" "$LOG" > "$f"
done < "$JOBS"
echo "[r19] $(wc -l < "$JOBS") zadan, $NPROC rownolegle; logi: $LOG"
ls "$LOG"/jobs/*.sh | xargs -n 1 -P "$NPROC" sh
$PY experiments/exp_r19_stealth.py --merge > "$LOG/merge.log" 2>&1
echo "[r19] koniec: $(date)" >> "$LOG/done.txt"
