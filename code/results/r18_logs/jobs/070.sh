.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp,999,legacy > results/r18_logs/AB_emp_999_legacy.log 2>&1
rc=$?
echo "[done rc=$rc] 070.sh" >> results/r18_logs/done.txt
