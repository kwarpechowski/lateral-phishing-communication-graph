R18_EPOCHS=120 R15_SEEDS=10 .venv-r18/bin/python experiments/exp_cascade.py org scaleN=1600 > results/r18_logs/C_1600_e120.log 2>&1
rc=$?
echo "[done rc=$rc] 001.sh" >> results/r18_logs/done.txt
