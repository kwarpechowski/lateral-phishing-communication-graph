# -*- coding: utf-8 -*-
"""R11-A2/A3: rytm generatora = rytm wyroczni (per-seed) i kubełek
legalnego zdarzenia z rytmu nadawcy (uprząż stealth).

Po R11-A2 generator rozmieszcza legalny ruch wg rytmu biezacego seeda —
wyrocznia is_consistent_abs musi sie z nim zgadzac (85/15). Po R11-A3
kubełek legalnego zdarzenia w uprzęży stealth pochodzi z wylosowanego
raz slotu rytmu nadawcy (bucket = week * T_BUCKETS + slot)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["R9_WEEKS"] = "3"  # PRZED importem exp_cascade (WEEKS czytane z env)

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import exp_cascade as XC  # noqa: E402
import exp_cascade_stealth as XS  # noqa: E402

# Odpornosc na kolejnosc importow w combined run (np. test_smoke importuje
# exp_cascade z WEEKS=1 zanim ten modul ustawi env) — reload przy WEEKS!=3
if XC.WEEKS != 3:
    import importlib

    os.environ["R9_WEEKS"] = "3"
    importlib.reload(XC)
    importlib.reload(XS)

from exp_cascade_stealth import _simulate_stealth  # noqa: E402

SEEDS = range(5)
T = XC.T_BUCKETS


def _in_rhythm_share(events, seed):
    """Udzial zdarzen zgodnych z wyrocznia (is_consistent_abs, rytm seeda)."""
    ok = sum(1 for s, _v, b, _l in events if XC.is_consistent_abs(s, b, T, seed))
    return ok / max(1, len(events))


@pytest.mark.parametrize("seed", SEEDS)
def test_cascade_benign_in_rhythm(seed):
    """R11-A2: benign harnessu kaskady w rytmie wg wyroczni w 0.80-0.90."""
    assert XC.WEEKS == 3, "test wymaga R9_WEEKS=3"
    _twins, _nbr, events = XC._simulate(seed)
    ben = [e for e in events if e[3] == 0]
    att = [e for e in events if e[3] == 1]
    sh = _in_rhythm_share(ben, seed)
    print(
        f"  [cascade seed={seed}] benign in-rhythm={sh:.3f} "
        f"(n={len(ben)}); attacks in-rhythm={_in_rhythm_share(att, seed):.3f} "
        f"(n={len(att)})"
    )
    assert 0.80 <= sh <= 0.90, f"benign poza rytmem: {sh}"


@pytest.mark.parametrize("seed", SEEDS)
def test_stealth_benign_in_rhythm(seed):
    """R11-A2+A3: benign uprzęży stealth w rytmie wg wyroczni w 0.80-0.90."""
    assert XC.WEEKS == 3, "test wymaga R9_WEEKS=3"
    _twins, _nbr, events = _simulate_stealth(seed, K=5, timing="det")
    ben = [e for e in events if e[3] == 0]
    att = [e for e in events if e[3] == 1]
    sh = _in_rhythm_share(ben, seed)
    print(
        f"  [stealth seed={seed}] benign in-rhythm={sh:.3f} "
        f"(n={len(ben)}); attacks in-rhythm={_in_rhythm_share(att, seed):.3f} "
        f"(n={len(att)})"
    )
    assert 0.80 <= sh <= 0.90, f"benign poza rytmem: {sh}"
    # R11-A3: atak mierzymy bez asercji kierunku (ataki naśladują sloty
    # tygodnia — udokumentowane w R11_CHANGES.md)
