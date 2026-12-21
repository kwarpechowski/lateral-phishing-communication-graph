.venv-r18/bin/python experiments/exp_cb_stealth.py r18_surgical > results/r18_logs/D.log 2>&1
rc=$?
echo "[done rc=$rc] 010.sh" >> results/r18_logs/done.txt
