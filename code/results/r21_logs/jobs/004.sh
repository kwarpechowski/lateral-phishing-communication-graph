/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r21_stealth.py --worker A,det,5,victim > results/r21_logs/A_det_5_victim.log 2>&1
rc=$?
echo "[done rc=$rc] 004.sh" >> results/r21_logs/done.txt
