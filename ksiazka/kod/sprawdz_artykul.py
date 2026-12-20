"""Ch. 26: check a paper with its own numbers. Three quick tests a reader can run
without the data: (1) is a reported proportion possible with the reported n (GRIM-style),
(2) what n does a reported Wilson interval imply, (3) is a claimed AUC gain larger
than its standard error (Hanley-McNeil, ignoring the paired correlation)."""
import math


def possible(p_reported, n, decimals=2):
    """Some k/n rounds to the reported value?"""
    return any(round(k / n, decimals) == p_reported for k in range(n + 1))


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def implied_n(p, lo, hi):
    best = min(range(5, 5000),
               key=lambda n: abs((lambda w: w[1] - w[0])(wilson(round(p * n), n)) - (hi - lo)))
    return best


def hanley_se(auc, n_pos, n_neg):
    q1, q2 = auc / (2 - auc), 2 * auc * auc / (1 + auc)
    return math.sqrt((auc * (1 - auc) + (n_pos - 1) * (q1 - auc ** 2)
                      + (n_neg - 1) * (q2 - auc ** 2)) / (n_pos * n_neg))


print("1) proportion 0.37 with n=19 possible?", possible(0.37, 19),
      "| 0.38 with n=19?", possible(0.38, 19))
print("2) 0.66 [0.55, 0.77] implies n ~", implied_n(0.66, 0.55, 0.77),
      "(nominal 240 runs: clustering by question shrinks the effective n)")
for n_pos in (40, 400):
    se = math.hypot(hanley_se(0.85, n_pos, 5000), hanley_se(0.81, n_pos, 5000))
    print(f"3) AUC 0.85 vs 0.81 with {n_pos} attacks: diff 0.04, SE(diff) ~ {se:.3f}, "
          f"z ~ {0.04 / se:.1f}")
