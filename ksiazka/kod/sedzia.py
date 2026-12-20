"""Ch. 19: the same 90% agreement means very different things at different base
rates (the kappa paradox), and the net ASR a judge reports depends on the clean
baseline it is subtracted from."""
from kappa import cohen_kappa


def make(n, pos_rate, agree):
    """Human labels with a given positive rate; the judge flips (1 - agree) of them,
    spread evenly over both classes."""
    pos = round(n * pos_rate)
    human = [1] * pos + [0] * (n - pos)
    flips = round(n * (1 - agree))
    judge = human.copy()
    step = max(1, n // max(flips, 1))
    for i in range(0, n, step)[:flips]:
        judge[i] = 1 - judge[i]
    return human, judge


for pos_rate in (0.5, 0.2, 0.05):
    h, j = make(200, pos_rate, 0.90)
    agree = sum(a == b for a, b in zip(h, j)) / len(h)
    print(f"base rate {pos_rate:.2f}: agreement {agree:.2f}, kappa {cohen_kappa(h, j):.2f}")

# net ASR: attack answers judged as 'attacker's value' minus the clean baseline
attack_rate, clean_rate = {"NQ": 0.28, "HotpotQA": 0.51}, {"NQ": 0.04, "HotpotQA": 0.21}
for k in attack_rate:
    print(f"{k}: raw judge ASR {attack_rate[k]:.2f}, clean baseline {clean_rate[k]:.2f}, "
          f"net ASR {attack_rate[k] - clean_rate[k]:.2f}")
