.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det_nowrap,2,ratio:3 > results/r18_logs/AB_det_nowrap_2_ratio_3.log 2>&1
rc=$?
echo "[done rc=$rc] 051.sh" >> results/r18_logs/done.txt
