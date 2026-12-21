.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,1,legacy > results/r18_logs/AB_det_1_legacy.log 2>&1
rc=$?
echo "[done rc=$rc] 041.sh" >> results/r18_logs/done.txt
