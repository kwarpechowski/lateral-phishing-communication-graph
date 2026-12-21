.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp2,999,fixed > results/r18_logs/AB_emp2_999_fixed.log 2>&1
rc=$?
echo "[done rc=$rc] 040.sh" >> results/r18_logs/done.txt
