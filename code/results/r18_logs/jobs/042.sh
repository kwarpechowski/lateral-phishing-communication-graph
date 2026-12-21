.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp,1,legacy > results/r18_logs/AB_emp_1_legacy.log 2>&1
rc=$?
echo "[done rc=$rc] 042.sh" >> results/r18_logs/done.txt
