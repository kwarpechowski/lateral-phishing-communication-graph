.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,1,ratio:10 > results/r18_logs/AB_det_1_ratio_10.log 2>&1
rc=$?
echo "[done rc=$rc] 011.sh" >> results/r18_logs/done.txt
