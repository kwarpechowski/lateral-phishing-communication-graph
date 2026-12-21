.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp_g0,5,ratio:3 > results/r18_logs/AB_emp_g0_5_ratio_3.log 2>&1
rc=$?
echo "[done rc=$rc] 067.sh" >> results/r18_logs/done.txt
