"""Ch. 4: the rhythm-leak trap on a synthetic mail stream.
Each sender has 6 active buckets out of 28 per week. Legitimate mail is in-rhythm
with prob. 0.85. Attacks come from compromised senders and are off-rhythm with
prob. 0.7. As in a typical study, sender profiles are built from the (legitimate)
corpus and attacks are injected afterwards. The detector scores an event by how
rarely the sender wrote in that bucket before (fewer -> more suspicious). We build
the profile (a) from the full corpus, test weeks included (leaky), and (b) from the
first 60% of weeks only (honest)."""
import numpy as np
from metryki import auc, sensitivity_at_fpr

rng = np.random.default_rng(1)
S, B, WEEKS, TEST_FROM = 300, 28, 10, 6          # senders, buckets/week, weeks, first test week
rhythm = [set(rng.choice(B, 6, replace=False)) for _ in range(S)]


def legit_event(s):
    if rng.random() < 0.85:
        return int(rng.choice(sorted(rhythm[s])))
    return int(rng.integers(B))


events = []                                       # (week, sender, bucket, label)
for w in range(WEEKS):
    for s in range(S):
        for _ in range(rng.poisson(4)):
            events.append((w, s, legit_event(s), 0))
    if w >= TEST_FROM:                            # attacks only in test weeks
        for s in rng.choice(S, 15, replace=False):
            b = int(rng.integers(B)) if rng.random() < 0.7 else int(rng.choice(sorted(rhythm[s])))
            events.append((w, s, b, 1))


def estimate(weeks):
    """Profile = how many legitimate messages the sender wrote in each bucket."""
    cnt = np.zeros((S, B))
    for w, s, b, lab in events:
        if w in weeks and lab == 0:
            cnt[s, b] += 1
    return cnt


def evaluate(est):
    test = [e for e in events if e[0] >= TEST_FROM]
    score = np.array([-est[s, b] for _, s, b, _ in test])
    y = np.array([lab for *_, lab in test])
    return auc(score[y == 1], score[y == 0]), sensitivity_at_fpr(score[y == 1], score[y == 0], 0.01)


leaky = estimate(set(range(WEEKS)))               # test weeks included
honest = estimate(set(range(TEST_FROM)))          # past only
for name, est in (("leaky (full history)", leaky), ("honest (past only) ", honest)):
    a, s = evaluate(est)
    print(f"{name}: AUC = {a:.3f}, sens@1% = {s:.3f}")
