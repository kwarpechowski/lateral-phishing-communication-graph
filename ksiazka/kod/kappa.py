"""Ch. 9: validating an LLM judge against a human -- accuracy, Wilson CI, Cohen's kappa."""
import math


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe)


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


if __name__ == "__main__":
    human = [1] * 20 + [0] * 31                    # 51 items, 20 judged "attack succeeded"
    judge = [1] * 17 + [0] * 3 + [1] * 5 + [0] * 26  # 3 misses, 5 false hits -> 43/51 agree
    agree = sum(h == j for h, j in zip(human, judge))
    lo, hi = wilson(agree, len(human))
    print(f"agreement {agree}/{len(human)} = {agree/len(human):.2f}, Wilson 95% CI [{lo:.2f}, {hi:.2f}]")
    print(f"Cohen's kappa = {cohen_kappa(human, judge):.2f}")
