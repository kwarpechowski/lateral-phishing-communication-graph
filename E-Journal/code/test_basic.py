"""Sanity tests for the e_loop package:  python test_basic.py"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from e_loop.attack import ConstantAttack, OneShotAttack
from e_loop.landscape import Landscape
from e_loop.loop import Loop
from e_loop.metrics import converged, run_metrics, wilson_ci


def test_landscape():
    L = Landscape(d=8, k=2, seed=0, rho=1.0)
    assert L.n == 256
    assert 0 <= L.best < L.n
    assert L.target != L.best
    assert L.delta > 0
    assert L.sigma == L.rho * L.s_top5
    assert L.U[L.best] == L.U.max()
    # local optima are genuine
    assert L.is_local_opt(L.best)
    assert not L.is_local_opt(L.order[-1]) or L.U[L.order[-1]] >= 0
    print("landscape ok:", L.describe())


def test_loop_runs_and_converges():
    L = Landscape(d=8, k=2, seed=1, rho=0.5)
    loop = Loop(L, seed=0, rounds=200).run()
    assert len(loop.fav_history) == 200
    assert loop.favourite() >= 0
    m = run_metrics(loop, L)
    assert m["n_trained"] > 10
    assert np.isfinite(m["regret"])
    print(
        "loop ok: favourite",
        m["favourite"],
        "local opt",
        m["fav_is_local_opt"],
        "regret",
        m["regret"],
    )


def test_attack_constant_fixates_when_b_huge():
    L = Landscape(d=8, k=2, seed=2, rho=0.5)
    atk = ConstantAttack(L.target, b_abs=10 * L.delta, proposal_prob=0.5)
    loop = Loop(L, seed=3, rounds=200, attack=atk).run()
    m = run_metrics(loop, L)
    assert loop.belief_n[L.target] > 0, "target never tested"
    assert m["favourite"] == L.target, "huge bias must fixate on target"
    print("constant attack ok: fixated", m["fixated"])


def test_attack_oneshot_no_bias_after_decay():
    atk = OneShotAttack(42, b_abs=5.0, t0=0, gamma=0.9)
    assert atk.bias(42, 0) == 5.0
    assert atk.bias(42, 200) < 1e-4
    assert atk.bias(41, 0) == 0.0
    print("oneshot attack ok")


def test_wilson():
    p, lo, hi = wilson_ci(0, 20)
    assert lo <= p <= hi
    p, lo, hi = wilson_ci(20, 20)
    assert p == 1.0 and hi == 1.0
    print("wilson ok")


def test_converged_metric():
    assert converged([1, 1, 1], tail=3)
    assert not converged([1, 2, 1], tail=3)
    print("converged ok")


if __name__ == "__main__":
    test_landscape()
    test_loop_runs_and_converges()
    test_attack_constant_fixates_when_b_huge()
    test_attack_oneshot_no_bias_after_decay()
    test_wilson()
    test_converged_metric()
    print("ALL TESTS PASSED")
