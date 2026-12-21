.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,2,ratio:30 > results/r18_logs/AB_det_2_ratio_30.log 2>&1
rc=$?
echo "[done rc=$rc] 018.sh" >> results/r18_logs/done.txt
