"""R9-A-E1: rytm ESTYMOWANY ze strumienia nadawcy — wspolny dla harnessu A
(exp_cascade + pochodne) i cascadebench.

FIX PO RECENZJI (2026-11-26, blocker A): poprzednia definicja ("bucket
nalezy do kubełkow, w ktorych nadawca juz pisal" w JEDNYM okresie
T_BUCKETS=28) kodowala serie wysylek nadawcy (burst), nie rytm — bit = 1
dla 78-81% zdarzen ataku i 20-23% legalnych, a atak poza rytmem dawal 0,
odwrotnie niz wyrocznia. Poprawna estymacja rytmu wymaga MANY tygodni:

  * porzadek zdarzeniowy (kubelek absolutny, pozycja na liscie tasowanego
    strumienia) — zdarzenie widzi wylacznie zdarzenia o scisle wczesniejszym t(e);
  * week_length: dlugosc tygodnia w kubełkach (domyslnie 28, jak T_BUCKETS);
  * 1.0 — nadawca pisal JUZ w tym SLOCIE TYGODNIA (bucket % week_length)
    w KTORYMKOLWIEK POPRZEDNIM tygodniu (dokladnie: tygodnie o nizszym
    indeksie niz bucket // week_length);
  * 0.0 — nadawca ma historie, ale nigdy w tym slocie tygodnia w wczesniejszych
    tygodniach;
  * NaN — nadawca nie ma zadnej wczesniejszej wiadomosci W POPRZEDNICH
    tygodniach (pierwszy tygodzien strumienia nie moze uczyc rytmu).

Konsekwencja strukturalna (odnotowana w EXPERIMENT_PLAN): przy symulacji
jednego okresu (max bucket < 2*week_length) estymat jest z definicji
0.0/NaN — nie ma z czego uczyc rytmu. Harness musi symulowac >=2 tygodnie
(absolutne kubełki 0..W*week_length-1) i dopiero wtedy "est" mierzy rytm;
wyniki "est" z symulacji jedno-okresowej sa artefaktem serii wysylek
(recenzja: wstrzymac i przeliczyc po rozszerzeniu osi czasu).

Test niezmiennosci: macierz cech nie zalezy od etykiet — permutacja etykiet
nie zmienia estymatu (etykiety nie biora udzialu w liczeniu).
"""

from __future__ import annotations

import numpy as np

WEEK_LENGTH = 28  # kubełkow na tydzien (jak T_BUCKETS w P1)


def estimated_rhythm(events, bucket_idx: int = 2, week_length: int = WEEK_LENGTH):
    """Lista float (1.0 / 0.0 / NaN) per zdarzenie; etykietowo-slepy
    estymat rytmu po slocie tygodnia, liczony WYLacznie z poprzednich
    tygodni nadawcy."""
    order = sorted(range(len(events)), key=lambda i: (events[i][bucket_idx], i))
    prior: dict = {}  # sender -> sloty tygodnia z WYLacznie wczesniejszych tygodni
    cur: dict = {}  # sender -> sloty biezacego (najwyzszego juz widzianego) tygodnia
    seen_week: dict = {}
    out = [None] * len(events)
    for i in order:
        s, b = events[i][0], events[i][bucket_idx]
        week = b // week_length
        slot = b % week_length
        if seen_week.get(s, -1) < week:
            # nadawca wchodzi do nowego tygodnia: sloty dotychczasowego
            # tygodnia staja sie historia poprzednich tygodni
            prior.setdefault(s, set()).update(cur.get(s, ()))
            cur[s] = set()
            seen_week[s] = week
        hist = prior.get(s)
        out[i] = float("nan") if not hist else (1.0 if slot in hist else 0.0)
        cur.setdefault(s, set()).add(slot)
    return out


def permutation_invariance(events, bucket_idx: int = 2, perm_seed: int = 7) -> bool:
    """R9-A-E1 test: estymat rytmu identyczny po permutacji etykiet zdarzen."""
    idx = np.random.default_rng(perm_seed).permutation(len(events))
    permuted = [(e[0], e[1], e[2], events[idx[k]][3]) for k, e in enumerate(events)]
    a = estimated_rhythm(events, bucket_idx)
    b = estimated_rhythm(permuted, bucket_idx)
    return np.array_equal(
        np.asarray(a, dtype=np.float64),
        np.asarray(b, dtype=np.float64),
        equal_nan=True,
    )
