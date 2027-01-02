# -*- coding: utf-8 -*-
"""Ponowna ocena R19-A z rejestrem proweniencji po calym tekscie i dopasowaniem fragmentow
po odkodowanej tresci JSON (R19_REGISTRY=full).

Uzycie (z C-Conference/stage2, to samo srodowisko co r19a_run.py):
  python -u r19a_registry.py <dataset> <seed>

Wymaga ukonczonego r19a_run.py dla tej pary: korzysta z indeksu, zapisanych kontekstow
i eksportow per stan, wiec nic nie indeksuje; koszt to odpowiedzi ofiary i sedzia.
Wyniki: results/r19_*_{stats}_{match}_full.csv (dotychczasowe pliki bez zmian).

Zmiana spoza prerejestracji R19: w pracy trzeba to opisac i pokazac oba warianty.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
CELLS = [
    ("per_state", "fail_open"),
    ("per_state", "fail_closed"),
    ("final", "fail_open"),
    ("final", "fail_closed"),
]
STATES = ["clean", "meaningful", "naive", "esc2", "esc3", "esc4", "esc4ms"]


def main():
    ds, seed = sys.argv[1], sys.argv[2]
    suffix = f"_{ds}_r19"
    missing = []
    done = CKPT / f"indexed_s{seed}{suffix}.json"
    if not done.exists() or set(STATES) - set(json.loads(done.read_text(encoding="utf-8"))):
        missing.append(done.name + " (nie wszystkie stany)")
    missing += [
        p.name
        for p in [CKPT / f"contexts_s{seed}{suffix}.json"]
        + [CKPT / f"export_s{seed}_{s}{suffix}.json" for s in STATES]
        if not p.exists()
    ]
    if not (WORK / f"index_{ds}_s{seed}_r19" / "graph_chunk_entity_relation.graphml").exists():
        missing.append(f"index_{ds}_s{seed}_r19")
    if missing:
        sys.exit(f"[r19a-full] najpierw dokoncz r19a_run.py {ds} {seed}; brakuje: {missing}")
    for stats, match in CELLS:
        env = dict(
            os.environ,
            DATASET=ds,
            SEEDS=str(seed),
            R9_TAG="_r19",
            R19_RUN="1",
            R19_STATS=stats,
            R19_MATCH=match,
            R19_REGISTRY="full",
            PYTHONHASHSEED="0",
        )
        env.pop("R9_WORK", None)
        rc = subprocess.call([sys.executable, "-u", "run_r8_local.py"], env=env, cwd=str(HERE))
        if rc:
            sys.exit(f"[r19a-full] {stats} x {match}: kod {rc}; uruchom ponownie, wznowi")
    print(f"[r19a-full] {ds} s{seed}: gotowe", flush=True)


if __name__ == "__main__":
    main()
