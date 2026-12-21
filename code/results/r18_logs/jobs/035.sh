.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,999,ratio:10 > results/r18_logs/AB_det_999_ratio_10.log 2>&1
rc=$?
echo "[done rc=$rc] 035.sh" >> results/r18_logs/done.txt
