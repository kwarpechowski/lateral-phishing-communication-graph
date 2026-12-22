/Users/kamilwarpechowski/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python experiments/exp_r21_stealth.py --worker B,det_nowrap,1,victim > results/r21_logs/B_det_nowrap_1_victim.log 2>&1
rc=$?
echo "[done rc=$rc] 013.sh" >> results/r21_logs/done.txt
