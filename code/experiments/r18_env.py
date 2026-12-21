"""R18: wymuszenie PYTHONHASHSEED=0 we wszystkich przebiegach R18.

Generatory zdarzen czesciowo iteruja po zbiorach napisow (np. lista krawedzi
[(u, w) for u in nbr for w in nbr[u]]), ktorych kolejnosc zalezy od losowego
haszowania napisow w kazdym procesie Pythona. Bez ustalonego PYTHONHASHSEED to samo
ziarno daje rozne zdarzenia (stwierdzone 21.12.2026: matched-core SNAP, emp uprzezy
skrytej, srodowisko cb). Funkcja uruchamia biezacy skrypt ponownie z PYTHONHASHSEED=0.
"""

import os
import sys


def ensure_hashseed():
    if os.environ.get("PYTHONHASHSEED") != "0":
        env = dict(os.environ, PYTHONHASHSEED="0")
        os.execve(sys.executable, [sys.executable] + sys.argv, env)
