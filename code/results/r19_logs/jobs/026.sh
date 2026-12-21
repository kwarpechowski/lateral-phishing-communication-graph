/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r19_stealth.py --worker C,victim,det,3 > results/r19_logs/C_victim_det_3.log 2>&1
rc=$?
echo "[done rc=$rc] 026.sh" >> results/r19_logs/done.txt
