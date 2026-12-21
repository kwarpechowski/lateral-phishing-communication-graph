.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp,5,legacy > results/r18_logs/AB_emp_5_legacy.log 2>&1
rc=$?
echo "[done rc=$rc] 063.sh" >> results/r18_logs/done.txt
