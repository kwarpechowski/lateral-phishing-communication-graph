.venv-r18/bin/python experiments/exp_r18_stealth.py --worker det,2,fixed > results/r18_logs/AB_det_2_fixed.log 2>&1
rc=$?
echo "[done rc=$rc] 019.sh" >> results/r18_logs/done.txt
