/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r21_stealth.py --worker B,det_nowrap,2,victim > results/r21_logs/B_det_nowrap_2_victim.log 2>&1
rc=$?
echo "[done rc=$rc] 014.sh" >> results/r21_logs/done.txt
