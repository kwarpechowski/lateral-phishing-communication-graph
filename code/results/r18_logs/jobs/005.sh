.venv-r18/bin/python experiments/exp_cascade_realgraphs.py --r18 --only CollegeMsg > results/r18_logs/E_CollegeMsg.log 2>&1
rc=$?
echo "[done rc=$rc] 005.sh" >> results/r18_logs/done.txt
