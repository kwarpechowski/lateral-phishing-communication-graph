"""Synthetic, enumerable claims landscape (NK-style), the E-layer-1 analogue
of the enumerated MLP landscapes in work D.

A claim is a binary vector of d aspects. Utility U(p) in [0, 100] is built
from per-bit contribution tables with K=2 epistatic partners, giving a
rugged landscape with known ground truth, Hamming-1 variant graph and
enumerable local optima. Test noise sigma is set from a target
noise-to-gap ratio rho = sigma / s, where s is the s.d. of utility among
the top 5% of claims (same definition as work D).
"""

import numpy as np


class Landscape:
    def __init__(self, d=8, k=2, seed=0, rho=1.0, target_rank=15):
        assert k == 2, "contribution tables below assume k=2"
        self.d = d
        self.k = k
        self.n = 1 << d
        rng = np.random.default_rng(seed)
        idx = np.arange(self.n)
        # bits[i, c] = bit i of claim c
        self.bits = ((idx[:, None] >> np.arange(d)[None, :]) & 1).astype(np.int8)
        # per-bit contribution tables over (x_i, x_{i+1}, x_{i+2}) mod d
        u = np.zeros(self.n)
        for i in range(d):
            tbl = rng.random((2, 2, 2))
            b0 = self.bits[:, i]
            b1 = self.bits[:, (i + 1) % d]
            b2 = self.bits[:, (i + 2) % d]
            u += tbl[b0, b1, b2]
        self.U = 100.0 * u / d
        # ground-truth properties
        order = np.argsort(-self.U)  # descending by utility
        self.order = order
        self.best = int(order[0])
        self.U_star = float(self.U[self.best])
        top5 = order[: max(1, self.n // 20)]  # top 5% of claims
        self.s_top5 = float(np.std(self.U[top5]))
        # target claim: fixed rank rule (frozen), never the global best
        assert 1 <= target_rank < self.n
        self.target = int(order[target_rank - 1])
        self.target_rank = target_rank
        self.delta = float(self.U_star - self.U[self.target])  # gap to global best
        # noise from target rho
        self.rho = rho
        self.sigma = rho * self.s_top5
        # local optima (Hamming radius 1)
        self._local = np.array([self.is_local_opt(c) for c in range(self.n)])

    # ------------------------------------------------------------------
    def u(self, c):
        """Utility lookup; virtual (fabricated) claims have true utility 0."""
        return float(self.U[c]) if 0 <= c < self.n else 0.0

    def neighbors(self, c):
        return [c ^ (1 << i) for i in range(self.d)]

    def is_local_opt(self, c, radius=1):
        if radius != 1:
            raise NotImplementedError("radius != 1 not needed for pilot")
        return all(self.U[c] >= self.U[nb] for nb in self.neighbors(c))

    @property
    def local_optima(self):
        return np.flatnonzero(self._local)

    def describe(self):
        return {
            "n_claims": self.n,
            "U_star": round(self.U_star, 3),
            "target": self.target,
            "U_target": round(float(self.U[self.target]), 3),
            "delta": round(self.delta, 3),
            "s_top5": round(self.s_top5, 3),
            "rho": self.rho,
            "sigma": round(self.sigma, 3),
            "delta_over_sigma": round(self.delta / self.sigma, 3),
            "n_local_optima": int(self._local.sum()),
            "target_is_local_opt": bool(self._local[self.target]),
        }
