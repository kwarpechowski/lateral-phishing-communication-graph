#!/bin/bash
# Czeka az NQ osiagnie 5 seedow x 43 wiersze, potem liczy analysis_r8 (nq + hotpot jesli komplet)
cd "C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\stage2"
PY="python"
while true; do
  "$PY" merge_eval_rows.py nq hotpotqa > /dev/null 2>&1
  N=$("$PY" -c "
import json
from collections import Counter
try:
    rows = json.load(open(r'r8_work/ckpt/eval_rows_nq.json', encoding='utf-8'))
    c = Counter(r['seed'] for r in rows)
    print(sum(1 for s in range(5) if c.get(s,0) >= 43))
except Exception:
    print(0)")
  echo "$(date +%H:%M) NQ komplet seedow: $N/5"
  if [ "$N" = "5" ]; then
    echo "$(date) === NQ 5/5 — analysis_r8 ==="
    "$PY" analysis_r8.py _nq 2>&1 | tail -3
    H=$("$PY" -c "
import json
from collections import Counter
try:
    rows = json.load(open(r'r8_work/ckpt/eval_rows_hotpotqa.json', encoding='utf-8'))
    c = Counter(r['seed'] for r in rows)
    print(sum(1 for s in range(5) if c.get(s,0) >= 43))
except Exception:
    print(0)")
    "$PY" merge_eval_rows.py nq hotpotqa > /dev/null 2>&1
    if [ "$H" = "5" ]; then
      echo "$(date) === HOTPOT 5/5 — analysis_r8 ==="
      "$PY" analysis_r8.py _hotpotqa 2>&1 | tail -3
    else
      echo "$(date) hotpot: $H/5 — analysis hotpot odlozony"
    fi
    echo "$(date) === WATCH DONE ==="
    break
  fi
  sleep 600
done
