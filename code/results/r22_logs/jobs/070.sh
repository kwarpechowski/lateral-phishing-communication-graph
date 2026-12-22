/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r22_stealth.py --worker fit,6,8,3 > results/r22_logs/fit_6_8_3.log 2>&1
rc=$?
echo "[done rc=$rc] 070.sh" >> results/r22_logs/done.txt
