R18_EPOCHS=80 R15_SEEDS=10 .venv-r18/bin/python experiments/exp_cascade.py org > results/r18_logs/C_19_e80.log 2>&1
rc=$?
echo "[done rc=$rc] 009.sh" >> results/r18_logs/done.txt
