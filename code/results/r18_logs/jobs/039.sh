.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp2,999,ratio:30 > results/r18_logs/AB_emp2_999_ratio_30.log 2>&1
rc=$?
echo "[done rc=$rc] 039.sh" >> results/r18_logs/done.txt
