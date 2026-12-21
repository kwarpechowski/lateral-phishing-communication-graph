.venv-r18/bin/python experiments/exp_cascade_realgraphs.py --r18 --only email-Eu-core > results/r18_logs/E_email-Eu-core.log 2>&1
rc=$?
echo "[done rc=$rc] 004.sh" >> results/r18_logs/done.txt
