R19_INSERT=1 /Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_kg_poison_fb15k.py > results/r19_logs/D_fb15k_insert.log 2>&1
rc=$?
echo "[done rc=$rc] 002.sh" >> results/r19_logs/done.txt
