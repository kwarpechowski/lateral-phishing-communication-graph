# -*- coding: utf-8 -*-
"""R11-A1: test uczciwego podzialu na tygodniu ataku.

Przy WEEKS=3 kazde zdarzenie w tr i te musi byc z tygodnia ataku (tydzien 2),
maski tr/te rozlaczne, a podzial po ofiarach nie moze dzielic tej samej
ofiary miedzy trening a test (analogicznie po organizacjach)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

from eval_split import history_mask, split_events  # noqa: E402

WEEKS, TW = 3, 28


def _events():
    """Syntetyczny strumien: 10 ofiar x 3 nadawcow, zdarzenia we wszystkich
    3 tygodniach; bucket absolutny = tydzien * 28 + slot."""
    ev = []
    for vi in range(10):
        v = f"victim{vi}"
        for wk in range(WEEKS):
            for si in range(3):
                s = f"sender{(vi + si) % 7}"
                b = wk * TW + (si * 9 + vi) % TW
                ev.append((s, v, b, 1 if wk == WEEKS - 1 else 0))
    return ev


def test_attack_week_only():
    ev = _events()
    tr, te = split_events(ev, seed=0, split="victim", weeks=WEEKS, t_week=TW)
    for m in (tr, te):
        assert m.sum() > 0
        for i in np.where(m)[0]:
            assert ev[i][2] // TW == WEEKS - 1, "przyklad poza tygodniem ataku"


def test_masks_disjoint():
    ev = _events()
    tr, te = split_events(ev, seed=0, split="victim", weeks=WEEKS, t_week=TW)
    assert not (tr & te).any()


def test_victim_split_no_overlap():
    ev = _events()
    tr, te = split_events(ev, seed=0, split="victim", weeks=WEEKS, t_week=TW)
    tr_v = {ev[i][1] for i in np.where(tr)[0]}
    te_v = {ev[i][1] for i in np.where(te)[0]}
    assert tr_v and te_v
    assert not (tr_v & te_v), "ofiara w obu zbiorach"
    all_v = {e[1] for e in ev}
    # proporcja ~1/3 ofiar w testach (10 ofiar -> 3)
    assert len(te_v) == max(1, len(all_v) // 3)


def test_org_split_no_overlap(monkeypatch):
    import exp_cascade as XC

    omap = {f"victim{vi}": f"org{vi % 3}" for vi in range(10)}
    monkeypatch.setattr(XC, "_org_map", lambda: omap)
    ev = _events()
    twins = sorted({x for e in ev for x in (e[0], e[1])})
    tr, te = split_events(ev, seed=0, split="org", weeks=WEEKS, t_week=TW, twins=twins)
    assert not (tr & te).any()
    for m in (tr, te):
        for i in np.where(m)[0]:
            assert ev[i][2] // TW == WEEKS - 1
    tr_o = {omap[ev[i][1]] for i in np.where(tr)[0]}
    te_o = {omap[ev[i][1]] for i in np.where(te)[0]}
    assert not (tr_o & te_o), "organizacja w obu zbiorach"


def test_history_mask():
    ev = _events()
    h = history_mask(ev, weeks=WEEKS, t_week=TW)
    assert h.sum() > 0
    for i in np.where(h)[0]:
        assert ev[i][2] // TW < WEEKS - 1
    # tygodnia ataku NIE ma w historii
    assert not any(ev[i][2] // TW == WEEKS - 1 for i in np.where(h)[0])
    # weeks=1: brak historii (zachowanie jednotygodniowe)
    h1 = history_mask(ev, weeks=1, t_week=TW)
    assert h1.sum() == 0
    # weeks=1: podzial bez maski tygodnia (kazde zdarzenie moze byc przykladem)
    tr, te = split_events(ev, seed=0, split="victim", weeks=1, t_week=TW)
    assert (tr | te).all()
