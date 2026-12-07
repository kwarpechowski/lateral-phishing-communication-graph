# -*- coding: utf-8 -*-
"""BJ1/M1: os TRZECH tygodni dla czesci syntetycznej pracy B.

Poprzednia definicja bitu rytmu byla TRANSDUKCYJNA: estymator
(_in_rhythm_stream / _estimated_rhythm_stream) porzadkowal zdarzenia po
SLOCIE tygodnia (0..19, pojedynczy okres), wiec zdarzenie w slocie 3
"wiedzialo" o zdarzeniach nadawcy w slotach 0-2 niezalezenie od ich
czasu absolutnego — takze przyszlych. Praca nazywa to gorna granica
(Sec. 6); tu zastepujemy ja ocena przyczynowa:

  * tydzien 0 i 1 (kubelki absolutne 0..2W-1) = HISTORIA benign rytmu;
  * tydzien 2 (kubelki 2W..3W-1) = zdarzenia do klasyfikacji (eval);
  * rytm estymowany WYLACZNIE z wczesniejszych tygodni nadawcy — tym
    samym estymatorem co w pracy A (rhythm_est.estimated_rhythm,
    week_length=W): 1.0 = nadawca pisal juz w tym slocie tygodnia w
    ktorymkolwiek POPRZEDNIM tygodniu; 0.0 = ma historie, ale nie w tym
    slocie; NaN = brak historii (pierwszy tydzien nie uczy rytmu);
  * ocena TYLKO na tygodniu 2; historia nie wchodzi do klasyfikacji.

Konwencje czasu zachowane z generatora B (build_temporal_overlay):
slot tygodnia = kubelek 0..19 (N_BUCKETS); historia benign: 15% poza
rytmem (off-hours), reszta w slotach aktywnych nadawcy — identycznie
jak mail benign w tygodniu eval.
"""

from __future__ import annotations

import hashlib

WEEK_LENGTH = 20  # slotow tygodnia (= N_BUCKETS build_temporal_overlay)
N_HIST_WEEKS = 2  # tygodnie 0..1 = historia
EVAL_WEEK = 2  # tydzien 2 (trzedy tygodniowy) = klasyfikacja
HIST_EVENTS_PER_WEEK = 6
HIST_OFFHOURS = 0.15  # udzial legalnej historii poza rytmem (jak BENIGN_OFFHOURS)


def _h(*p: str) -> int:
    return int(hashlib.sha256("::".join(p).encode()).hexdigest(), 16)


def eval_abs_bucket(slot: int) -> int:
    """Kubel absolutny zdarzenia eval (tydzien 2) od slotu tygodnia 0..19."""
    return EVAL_WEEK * WEEK_LENGTH + int(slot)


def hist_rows(twins, seed: int):
    """HISTORIA benign rytmu: (sender, abs_kubel) dla tygodni 0..1.

    85% zdarzen historii w slotach aktywnych nadawcy (oracle
    active_buckets), 15% poza (off-hours) — ta sama konwencja
    dwustronnego szumu co mail benign w tygodniu eval."""
    from graph.build_temporal_overlay import in_bucket, off_bucket

    out = []
    for t in sorted(twins):
        for w in range(N_HIST_WEEKS):
            for k in range(HIST_EVENTS_PER_WEEK):
                h = _h(str(seed), t, str(w), str(k))
                salt = f"{t}:{w}:{k}"
                if (h // 7) % 100 < int(HIST_OFFHOURS * 100):
                    slot = off_bucket(t, salt, seed)
                else:
                    slot = in_bucket(t, salt, seed)
                out.append((t, w * WEEK_LENGTH + slot))
    return out


def week_rhythm(hist, eval_rows, bucket_idx: int, sender_idx: int = 0):
    """Bit rytmu per zdarzenie EVAL, liczony estymatorem A z WCZESNIEJSZYCH
    tygodni nadawcy (rhythm_est.estimated_rhythm, week_length=WEEK_LENGTH).

    hist   : sekwencja (sender, abs_kubel) z tygodni 0..1 (hist_rows)
    eval_rows: wiersze zdarzen eval; nadawca na pozycji sender_idx (domyslnie 0),
               kubel absolutny (juz przez eval_abs_bucket) na pozycji bucket_idx
    Zwraca liste float (1.0/0.0/NaN) w kolejnosci eval_rows."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from rhythm_est import estimated_rhythm

    stream = [(s, b) for s, b in hist]
    stream += [(r[sender_idx], r[bucket_idx]) for r in eval_rows]
    bits = estimated_rhythm(stream, bucket_idx=1, week_length=WEEK_LENGTH)
    return bits[len(hist) :]
