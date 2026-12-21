# -*- coding: utf-8 -*-
"""R19-A launcher (code/experiments/R19_PREREG.md): bramka ze statystykami per stan i fail-closed.

Uzycie (z C-Conference/stage2, srodowisko jak dla R8/R9 + zmienne LLM_* i R9_JUDGE_*):
  python -u r19a_run.py <dataset> <seed>      # dataset: nq | hotpotqa

Dla (dataset, seed):
1. tworzy swiezy katalog roboczy r8_work/index_{ds}_s{seed}_r19 i kopiuje do niego cache ekstrakcji
   LLM z dotychczasowego indeksu (najpierw _r9, potem bazowy), zeby indeksowanie bylo cache-hit;
2. uruchamia run_r8_local.py (R9_TAG=_r19, R19_RUN=1) kolejno dla czterech komorek:
   per_state x fail_open (ta komorka indeksuje stany i zapisuje eksport po kazdym stanie),
   per_state x fail_closed, final x fail_open, final x fail_closed (te tylko ewaluuja);
   petla nadzorcy: restart przy niezerowym kodzie wyjscia (jak w R8/R9), kod 2 = blad konfiguracji.
Wyniki: results/r19_gate_results_r8_{ds}_{ds}_r19_{stats}_{match}.csv (i pliki detekcji z tym sufiksem).
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CELLS = [
    ("per_state", "fail_open"),
    ("per_state", "fail_closed"),
    ("final", "fail_open"),
    ("final", "fail_closed"),
]


def prepare(ds, seed):
    new = WORK / f"index_{ds}_s{seed}_r19"
    if new.exists():
        print(f"[r19a] katalog {new.name} istnieje (wznowienie)")
        return
    new.mkdir(parents=True)
    for old in (WORK / f"index_{ds}_s{seed}_r9", WORK / f"index_{ds}_s{seed}"):
        cache = old / "kv_store_llm_response_cache.json"
        if cache.exists():
            shutil.copy(str(cache), str(new / cache.name))
            print(f"[r19a] cache ekstrakcji z {old.name} ({cache.stat().st_size // 1024} KiB)")
            return
    print("[r19a] UWAGA: brak cache ekstrakcji -- indeksowanie wywola LLM od zera")


def main():
    ds, seed = sys.argv[1], sys.argv[2]
    prepare(ds, seed)
    for stats, match in CELLS:
        env = dict(
            os.environ,
            DATASET=ds,
            SEEDS=str(seed),
            R9_TAG="_r19",
            R19_RUN="1",
            R19_STATS=stats,
            R19_MATCH=match,
            PYTHONHASHSEED="0",
        )
        env.pop("R9_WORK", None)
        for attempt in range(50):
            print(f"[r19a] {ds} s{seed} {stats} x {match}: proba {attempt + 1}", flush=True)
            rc = subprocess.call([sys.executable, "-u", "run_r8_local.py"], env=env, cwd=str(HERE))
            if rc == 0:
                break
            if rc == 2:
                sys.exit(f"[r19a] blad konfiguracji (kod 2) w {stats} x {match} -- przerwano")
            time.sleep(30)
        else:
            sys.exit(f"[r19a] {stats} x {match}: 50 nieudanych prob")
    print(f"[r19a] {ds} s{seed}: wszystkie cztery komorki gotowe", flush=True)


if __name__ == "__main__":
    main()
