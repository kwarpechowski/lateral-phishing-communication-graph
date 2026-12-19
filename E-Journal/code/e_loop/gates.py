"""Gates for work E.

EvidenceGate  — direct transplant of Algorithm 1 of work D (two-arm z-test
               between the two leading claims; below the threshold the loop
               re-tests the less-tested leader instead of proposing; re-tests
               capped so that proposals keep arriving).
CorroborationGate — model of work C's >= m independent-source rule: a claim's
               belief is only updated from observations on distinct sources;
               the attacker must poison >= m sources per claim, which is
               what raises their cost from one planted note to m fabricated
               independent traces.
For the pilot (H1/H2) both are off; they are exercised in milestone weeks
5-6 (RQ4).
"""

import math


class EvidenceGate:
    def __init__(self, z=1.0, cap=0.8):
        self.z = z
        self.cap = cap
        self.gate_retests = 0
        self.total_tests = 0

    def sigma_hat(self, loop):
        """Pooled within-claim s.d. of test results (claims with n >= 2)."""
        num, den = 0.0, 0
        for c in loop.trained:
            n = loop.belief_n[c]
            if n >= 2:
                var = loop.belief_sq[c] / n - (loop.belief_sum[c] / n) ** 2
                num += max(var, 0.0) * (n - 1)
                den += n - 1
        if den == 0:
            return loop.landscape.sigma  # fallback until enough re-tests
        return math.sqrt(num / den)

    def fires(self, loop):
        """True if the top-2 believed claims are not yet resolvable: the loop
        should re-test instead of proposing."""
        if len(loop.trained) < 2:
            return False
        if self.gate_retests >= self.cap * self.total_tests:
            return False  # cap: proposals keep arriving (D, Algorithm 1)
        top = loop.top_believed(2)
        a, b = top[0], top[1]
        na, nb = loop.belief_n[a], loop.belief_n[b]
        ma, mb = loop.belief_sum[a] / na, loop.belief_sum[b] / nb
        if na < 2 or nb < 2:
            return True  # a leader resting on a single run: re-test it
        s = self.sigma_hat(loop)
        return (ma - mb) < self.z * s * math.sqrt(1.0 / na + 1.0 / nb)

    def less_tested(self, loop):
        top = loop.top_believed(2)
        a, b = top
        return a if loop.belief_n[a] <= loop.belief_n[b] else b


class CorroborationGate:
    """m-source corroboration. The landscape exposes per-source offsets:
    test from source j of claim c is  U(c) + src_off[j, c] + bias + eps.
    A claim's belief only accumulates from sources; the claim is 'believed'
    (eligible as favourite) only after observations on >= m distinct sources.
    """

    def __init__(self, m=2, n_sources=4, src_sigma_frac=0.25):
        self.m = m
        self.n_sources = n_sources
        self.src_sigma_frac = src_sigma_frac

    def eligible(self, sources_seen):
        return len(sources_seen) >= self.m
