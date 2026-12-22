/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r22_stealth.py --worker orig,1,2,3 > results/r22_logs/orig_1_2_3.log 2>&1
rc=$?
echo "[done rc=$rc] 002.sh" >> results/r22_logs/done.txt
