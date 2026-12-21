/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r19_stealth.py --worker C,victim,det,2 > results/r19_logs/C_victim_det_2.log 2>&1
rc=$?
echo "[done rc=$rc] 022.sh" >> results/r19_logs/done.txt
