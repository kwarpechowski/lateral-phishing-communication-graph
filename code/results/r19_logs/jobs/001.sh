R15_SEEDS=20 /Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_cascade.py cascade > results/r19_logs/C_hier_cascade.log 2>&1
rc=$?
echo "[done rc=$rc] 001.sh" >> results/r19_logs/done.txt
