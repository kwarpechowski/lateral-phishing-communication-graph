.venv-r18/bin/python experiments/exp_r18_stealth.py --worker emp2,1,ratio:10 > results/r18_logs/AB_emp2_1_ratio_10.log 2>&1
rc=$?
echo "[done rc=$rc] 014.sh" >> results/r18_logs/done.txt
