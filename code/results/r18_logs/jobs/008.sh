R18_EPOCHS=80 R15_SEEDS=10 .venv-r18/bin/python experiments/exp_cascade.py org scaleN=240 > results/r18_logs/C_240_e80.log 2>&1
rc=$?
echo "[done rc=$rc] 008.sh" >> results/r18_logs/done.txt
