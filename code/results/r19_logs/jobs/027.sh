/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r19_stealth.py --worker C,victim,emp,3 > results/r19_logs/C_victim_emp_3.log 2>&1
rc=$?
echo "[done rc=$rc] 027.sh" >> results/r19_logs/done.txt
