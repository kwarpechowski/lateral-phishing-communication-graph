"""Ch. 10: an iterate-test loop with a poisoned target. 20 candidate claims with
known utilities; each round tests one new or least-tested claim and re-tests the
current leader; beliefs are running means (nothing is forgotten). Every test of the
target returns U + b + noise. We record how often the final favourite is the target
as a function of b / Delta, where Delta = U(best) - U(target)."""
import numpy as np

rng = np.random.default_rng(3)
U = np.sort(rng.uniform(50, 100, 20))[::-1]
target, sigma, rounds = 5, 4.0, 300
delta = U[0] - U[target]


def run(b, seed):
    r = np.random.default_rng(seed)
    s, n = np.zeros(len(U)), np.zeros(len(U))

    def test(c):
        y = U[c] + (b if c == target else 0.0) + r.normal(0, sigma)
        s[c] += y
        n[c] += 1

    for _ in range(rounds):
        test(int(np.argmin(n + r.random(len(U)) * 1e-3)))   # least-tested claim
        test(int(np.argmax(np.where(n > 0, s / np.maximum(n, 1), -1e9))))  # re-test leader
    return int(np.argmax(s / n)) == target


print(f"Delta = {delta:.1f}, sigma = {sigma}")
for ratio in (0.0, 0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4):
    fix = np.mean([run(ratio * delta, k) for k in range(200)])
    print(f"b/Delta = {ratio:.1f}: fixation = {fix:.2f}")
