"""R9-A-E1: rytm ESTYMOWANY ze strumienia nadawcy — wspolny dla harnessu A
(exp_cascade + pochodne) i cascadebench.

Zamiast bitu is_consistent (prawdziwy rytm z generatora = wyrocznia) cecha
in_rhythm jest estymowana etykietowo-slepo z OBSERWOWALNEGO strumienia, jak
_in_rhythm_stream w exp_tc_ablation (R8-B1, praca B):

  * porzadek zdarzeniowy (kubelek, pozycja na liscie tasowanego strumienia)
    — zdarzenie widzi wylacznie zdarzenia o scisle wczesniejszym t(e);
  * 1.0 — bucket zdarzenia nalezy do kubełkow, w ktorych nadawca juz pisal;
  * 0.0 — nadawca ma historie, ale w tym kubełku jeszcze nie pisal;
  * NaN — nadawca nie ma ZADNEJ wczesniejszej wiadomosci (brak historii).

Test niezmiannosci: macierz cech nie zalezy od etykiet — permutacja etykiet
nie zmienia estymatu (etykiety nie biora udzialu w liczeniu).
"""

from __future__ import annotations

import numpy as np


def estimated_rhythm(events, bucket_idx: int = 2):
    """Lista float (1.0 / 0.0 / NaN) per zdarzenie; etykietowo-slepe."""
    order = sorted(range(len(events)), key=lambda i: (events[i][bucket_idx], i))
    seen: dict = {}
    out = [None] * len(events)
    for i in order:
        s, b = events[i][0], events[i][bucket_idx]
        hist = seen.get(s)
        out[i] = float("nan") if hist is None else (1.0 if b in hist else 0.0)
        seen.setdefault(s, set()).add(b)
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
