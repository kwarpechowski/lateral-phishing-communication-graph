for s in 0 1 2 3 4 5 6 7; do .venv-r18/bin/python experiments/exp_cascade_realtime_enron.py --r18 --seed $s; done > results/r18_logs/E_enron.log 2>&1
rc=$?
echo "[done rc=$rc] 003.sh" >> results/r18_logs/done.txt
