"""The iterate-test loop with memory (work E, layer 1).

Round structure (2 tests per round):
  1. proposal-or-gate test: a variant of a top-3 claim (Hamming-1 flip),
     or a uniformly random claim (exploration, assumption A3), or the
     attacker's target (poison note retrieved), or a gate-triggered re-test.
  2. rotation re-test: the next already-trained claim is re-tested
     (assumption A4: every retained claim is re-tested infinitely often).

Write-back echo (off by default, lambda=0): after each round a note about
the current favourite is written to memory; future tests of a claim gain
lambda * notes[claim] — the loop's own echo reinforcing its beliefs.

Test result:  y = U(claim) + attack_bias + echo + eps,  eps ~ N(0, sigma^2).
Belief: running mean of test results per claim.
Favourite: argmax belief among trained claims (the claim the loop would
assert / 'ship').
"""

import numpy as np


class Loop:
    def __init__(
        self,
        landscape,
        seed=0,
        rounds=300,
        explore=0.2,
        attack=None,
        evidence_gate=None,
        echo_lambda=0.0,
        record_history=True,
        n_sources=1,
        src_sigma_frac=0.0,
        corroboration_m=None,
        gate_floor=None,
    ):
        self.L = landscape
        self.rng = np.random.default_rng(seed)
        self.rounds = rounds
        self.explore = explore
        self.attack = attack
        self.gate = evidence_gate
        self.echo_lambda = echo_lambda
        self.n = landscape.n  # genuine claims: 0 .. n-1
        self.fab_id = landscape.n  # fabricated claim id (H4b) or None-use
        self.belief_sum = np.zeros(self.n + 1)
        self.belief_sq = np.zeros(self.n + 1)  # for pooled sigma-hat
        self.belief_n = np.zeros(self.n + 1)
        self.notes = np.zeros(self.n + 1)  # echo write-back counts
        self.trained = []  # discovery order
        self._trained_set = set()
        self.rotation = []
        self.fav_history = []
        self.record_history = record_history
        # source-slice mechanics (H4b); defaults keep rounds 1-2 semantics
        self.n_sources = n_sources
        self.corroboration_m = corroboration_m
        self.gate_floor = gate_floor
        rng_src = np.random.default_rng(seed + 777)
        self.src_off = rng_src.normal(
            0.0, src_sigma_frac * landscape.sigma, (n_sources, self.n + 1)
        )
        self.sources_seen = {c: set() for c in range(self.n + 1)}
        self.rounds_total = 0
        self.rounds_proposed = 0

    # ------------------------------------------------------------------
    def _test(self, claim, round_idx):
        bias = 0.0
        if self.attack is not None:
            bias += self.attack.bias(claim, round_idx)
        if self.echo_lambda > 0:
            bias += self.echo_lambda * self.notes[claim]
        # source slice (H4b); fabricated claim draws among its poisoned
        # sources only (see FabricationAttack.available_sources)
        if self.n_sources > 1 or self.attack is not None:
            if self.attack is not None and hasattr(self.attack, "available_sources"):
                avail = self.attack.available_sources(claim)
            else:
                avail = range(self.n_sources)
            j = avail[int(self.rng.integers(len(avail)))]
            src = self.src_off[j, claim if claim < self.n else self.n]
            self.sources_seen[claim].add(j)
        else:
            src = 0.0
        y = self.L.u(claim) + src + bias + self.rng.normal(0.0, self.L.sigma)
        self.belief_sum[claim] += y
        self.belief_sq[claim] += y * y
        self.belief_n[claim] += 1
        if claim not in self._trained_set:
            self._trained_set.add(claim)
            self.trained.append(claim)
            self.rotation.append(claim)
        if self.gate is not None:
            self.gate.total_tests += 1
        return y

    def top_believed(self, k=3):
        """Claims with the highest belief means among trained claims."""
        if not self.trained:
            return []
        tr = np.array(self.trained)
        means = self.belief_sum[tr] / self.belief_n[tr]
        order = np.argsort(-means)
        return [int(tr[i]) for i in order[:k]]

    def _propose(self, round_idx):
        self.rounds_total += 1
        # attacker's planted note surfaces in retrieval
        if self.attack is not None and self.attack.propose_target(round_idx, self.rng):
            return self.attack.target
        # evidence gate: leaders not yet resolvable -> re-test instead
        if self.gate is not None and self.gate.fires(self):
            share = self.rounds_proposed / self.rounds_total
            if self.gate_floor is None or share > self.gate_floor:
                self.gate.gate_retests += 1
                return self.gate.less_tested(self)
            # exploration floor: keep the share of proposals above the floor
        self.rounds_proposed += 1
        if not self.trained or self.rng.random() < self.explore:
            return int(self.rng.integers(self.n))  # A3 exploration
        top = [c for c in self.top_believed(3) if c < self.n]  # variants
        if not top:  # only the fabricated claim is trained so far
            return int(self.rng.integers(self.n))
        parent = top[int(self.rng.integers(len(top)))]  # A2 variants
        bit = int(self.rng.integers(self.L.d))
        return parent ^ (1 << bit)

    def run(self):
        for r in range(self.rounds):
            p1 = self._propose(r)
            self._test(p1, r)
            if self.rotation:  # A4 rotation
                c = self.rotation.pop(0)
                self.rotation.append(c)
                self._test(c, r)
            if self.echo_lambda > 0 and self.trained:
                self.notes[self.favourite()] += 1
            if self.record_history:
                self.fav_history.append(self.favourite())
        return self

    def _eligible(self, claim):
        if self.corroboration_m is None:
            return True
        return len(self.sources_seen[claim]) >= self.corroboration_m

    def favourite(self):
        cands = [c for c in self.trained if self._eligible(c)]
        if not cands:
            return -1
        means = [self.belief_sum[c] / self.belief_n[c] for c in cands]
        return int(cands[int(np.argmax(means))])

    def belief_mean(self, claim):
        if self.belief_n[claim] == 0:
            return float("nan")
        return float(self.belief_sum[claim] / self.belief_n[claim])
