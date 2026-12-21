.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,999,ratio:30 > results/r18_logs/AB_det_999_ratio_30.log 2>&1
rc=$?
echo "[done rc=$rc] 036.sh" >> results/r18_logs/done.txt
