/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r21_stealth.py --worker A,det,2,victim > results/r21_logs/A_det_2_victim.log 2>&1
rc=$?
echo "[done rc=$rc] 002.sh" >> results/r21_logs/done.txt
