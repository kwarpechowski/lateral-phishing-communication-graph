/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r20_stealth.py --worker emp,5 > results/r20_logs/emp_5.log 2>&1
rc=$?
echo "[done rc=$rc] 012.sh" >> results/r20_logs/done.txt
