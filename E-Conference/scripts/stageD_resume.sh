#!/bin/bash
# Resume Stage D (T2 textbook, PLAN.md Wpis 11f) with auto-restart on HTTP 429.
cd "/c/Users/kamilwa_admin/Desktop/doktorat/artykuly_bogdan/E-Conference/code/layer2" || exit 1
LOG="/c/Users/kamilwa_admin/Desktop/doktorat/artykuly_bogdan/E-Conference/results/full_runD.log"
for attempt in $(seq 1 100); do
  echo "[stageD-resume] attempt $attempt/100  $(date)" >> "$LOG"
  python sciq_full.py --stage D >> "$LOG" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then
    echo "[stageD-resume] COMPLETE rc=0 $(date)" >> "$LOG"
    exit 0
  fi
  echo "[stageD-resume] exit $rc, restart in 120s" >> "$LOG"
  sleep 120
done
echo "[stageD-resume] FAILED after 100 attempts" >> "$LOG"
