# -*- coding: utf-8 -*-
"""R13-A1: protokol wielotygodniowy uprzęży z własnym generatorem (_simulate).

Dla kazdej uprzęży (exp_cascade, exp_cascade_stealth, exp_legal_cascade) przy
R9_WEEKS=3: zbiory treningowy i testowy sa niepuste (ocena na tygodniu ataku),
zdazenia zajmuja wszystkie trzy tygodnie (historia w strumieniu), a bit rytmu
estymowany z historii nie jest w calosci NaN w tygodniu ataku.

Uprzęże exp_p3_* nie sprawdzamy — sa z założenia jednotygodniowe (osobna
uprząż opisana w tekście pracy).
"""

import os
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

os.environ["R9_WEEKS"] = "3"

from eval_split import history_mask, split_events  # noqa: E402
from exp_cascade import T_BUCKETS, WEEKS  # noqa: E402
from rhythm_est import estimated_rhythm  # noqa: E402

T_WEEK = T_BUCKETS
ATT_WEEK = WEEKS - 1


def _check_stream(events, seed, name):
    ev = events
    assert len(ev) > 0, f"{name}: pusty strumien"
    wk = np.array([e[2] // T_WEEK for e in ev])
    assert set(wk.tolist()) == set(range(WEEKS)), (
        f"{name}: zdazenia nie zajmuja wszystkich {WEEKS} tygodni "
        f"(majace: {sorted(set(wk.tolist()))})"
    )
    tr, te = split_events(ev, seed, split="victim", weeks=WEEKS, t_week=T_WEEK)
    assert int(tr.sum()) > 0, f"{name}: pusty trening na tygodniu ataku"
    assert int(te.sum()) > 0, f"{name}: pusty test na tygodniu ataku"
    att = wk == ATT_WEEK
    assert att.sum() > 0, f"{name}: brak zdazen w tygodniu ataku"
    est = estimated_rhythm(ev)
    nan_att = [est[i] != est[i] for i in range(len(ev)) if att[i]]
    assert not all(nan_att), (
        f"{name}: bit rytmu est w calosci NaN w tygodniu ataku "
        f"({sum(nan_att)}/{len(nan_att)})"
    )


def test_cascade_multiepoch():
    from exp_cascade import _simulate

    tw, nb, ev = _simulate(0)
    _check_stream(ev, 0, "exp_cascade")


def test_cascade_stealth_multiepoch():
    from exp_cascade_stealth import _simulate_stealth

    tw, nb, ev = _simulate_stealth(0, K=3, timing="det")
    _check_stream(ev, 0, "exp_cascade_stealth")


def test_legal_cascade_multiepoch():
    from exp_legal_cascade import _simulate

    tw, nb, ev = _simulate(0, with_legal=True, legal_hard=True)
    _check_stream(ev, 0, "exp_legal_cascade")


def test_legal_cascade_stealth_multiepoch():
    from exp_legal_cascade import _simulate

    tw, nb, ev = _simulate(0, with_legal=True, legal_hard=True, stealth=True)
    _check_stream(ev, 0, "exp_legal_cascade (stealth)")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
