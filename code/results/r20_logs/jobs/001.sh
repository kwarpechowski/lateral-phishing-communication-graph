R15_SEEDS=20 /Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_cascade.py joint > results/r20_logs/hier_joint.log 2>&1
rc=$?
echo "[done rc=$rc] 001.sh" >> results/r20_logs/done.txt
