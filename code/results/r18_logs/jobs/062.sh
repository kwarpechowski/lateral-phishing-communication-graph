.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,5,legacy > results/r18_logs/AB_det_5_legacy.log 2>&1
rc=$?
echo "[done rc=$rc] 062.sh" >> results/r18_logs/done.txt
