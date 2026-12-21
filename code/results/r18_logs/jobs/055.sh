.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,3,legacy > results/r18_logs/AB_det_3_legacy.log 2>&1
rc=$?
echo "[done rc=$rc] 055.sh" >> results/r18_logs/done.txt
