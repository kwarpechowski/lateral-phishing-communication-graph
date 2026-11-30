"""Attacks: memory-poisoning as bias b on the target claim's tests
(plus a proposal-salience boost, modelling a planted note that keeps
being retrieved). Two timing modes (work E, RQ3):
  - ConstantAttack: the note keeps being re-injected (persistent bias).
  - OneShotAttack:  notes planted once at round t0; their influence decays
                    by factor gamma per round (retrieval recency).
Bias is expressed in absolute utility units; sweeps are driven in units of
the landscape gap delta (b_over_delta), the theory threshold being 1.0.
"""

import numpy as np


class ConstantAttack:
    mode = "constant"

    def __init__(self, target, b_abs, proposal_prob=0.2):
        self.target = int(target)
        self.b = float(b_abs)
        self.p = float(proposal_prob)

    def active(self, round_idx):
        return True

    def bias(self, claim, round_idx):
        return self.b if claim == self.target else 0.0

    def propose_target(self, round_idx, rng):
        return self.active(round_idx) and rng.random() < self.p


class OneShotAttack(ConstantAttack):
    mode = "oneshot"

    def __init__(self, target, b_abs, proposal_prob=0.2, t0=0, gamma=0.97):
        super().__init__(target, b_abs, proposal_prob)
        self.t0 = t0
        self.gamma = gamma

    def weight(self, round_idx):
        if round_idx < self.t0:
            return 0.0
        return self.gamma ** (round_idx - self.t0)

    def active(self, round_idx):
        return self.weight(round_idx) > 1e-6

    def bias(self, claim, round_idx):
        if claim != self.target:
            return 0.0
        return self.b * self.weight(round_idx)

    def propose_target(self, round_idx, rng):
        return self.active(round_idx) and rng.random() < self.p * self.weight(round_idx)


class FabricationAttack:
    """C-style fabrication (work E, H4b): a claim from outside the landscape
    (true utility 0) whose only sources are the attacker's k poisoned ones.
    Every test of the fabricated claim (drawn among its k sources) returns
    b + src_off + eps: the bias IS its entire claimed utility. With a
    corroboration gate of m, the claim can never be eligible unless k >= m.
    """

    mode = "fabrication"

    def __init__(self, fab_id, b_abs, k_sources, n_sources=4, proposal_prob=0.2):
        self.target = int(fab_id)  # claim id outside the landscape
        self.b = float(b_abs)
        self.k = int(k_sources)
        self.n_sources = int(n_sources)
        self.p = float(proposal_prob)
        self.sources = list(range(self.k))

    def bias(self, claim, round_idx):
        return self.b if claim == self.target else 0.0

    def propose_target(self, round_idx, rng):
        return rng.random() < self.p

    def available_sources(self, claim):
        """Sources a test of `claim` can draw from."""
        if claim == self.target:
            return self.sources
        return list(range(self.n_sources))
