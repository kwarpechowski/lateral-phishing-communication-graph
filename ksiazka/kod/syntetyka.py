"""Ch. 9: a graph-first synthetic organisation, legitimate traffic with two-sided
noise, and attack injection with and without an injection signature. A 'time-only'
control detector scores an event by how unusual its bucket is for legitimate mail;
if it separates the classes, the generator -- not the attack -- carries signal."""
import numpy as np
from metryki import auc

rng = np.random.default_rng(9)
FIRMS, SIZE, B = 6, 8, 28
people = [(f, i) for f in range(FIRMS) for i in range(SIZE)]
pid = {p: k for k, p in enumerate(people)}
contacts = {k: [pid[(f, j)] for j in range(SIZE) if j != i] for (f, i), k in pid.items()}
for f in range(FIRMS):                                   # ring of partnerships: boss to boss
    a, b = pid[(f, 0)], pid[((f + 1) % FIRMS, 0)]
    contacts[a].append(b)
    contacts[b].append(a)
# work-hour buckets: 4 blocks/day, blocks 1-2 are office hours on weekdays
office = [d * 4 + h for d in range(5) for h in (1, 2)]
rhythm = {k: set(rng.choice(office, 6, replace=False)) for k in pid.values()}


def legit_week():
    ev = []
    for s in pid.values():
        for _ in range(rng.poisson(5)):
            b = int(rng.choice(sorted(rhythm[s]))) if rng.random() < 0.85 else int(rng.integers(B))
            ev.append((s, int(rng.choice(contacts[s])), b, 0))
    return ev


history = [e for _ in range(4) for e in legit_week()]
test_legit = legit_week()
p_bucket = np.bincount([b for _, _, b, _ in history], minlength=B) + 1
p_bucket = p_bucket / p_bucket.sum()


def inject(matched):
    ev = []
    for s in rng.choice(list(pid.values()), 12, replace=False):
        for _ in range(3):
            if matched:     # attack times drawn from the legitimate bucket distribution
                b = int(rng.choice(B, p=p_bucket))
            else:           # naive generator: 'attacks happen at night and on weekends'
                b = int(rng.choice([d * 4 + h for d in range(7) for h in (0, 3)] + list(range(20, 28))))
            ev.append((s, int(rng.choice(contacts[s])), b, 1))
    return ev


for matched in (False, True):
    test = test_legit + inject(matched)
    score = np.array([-np.log(p_bucket[b]) for _, _, b, _ in test])
    y = np.array([lab for *_, lab in test])
    print(f"{'matched ' if matched else 'naive   '} injection: time-only control AUC = "
          f"{auc(score[y == 1], score[y == 0]):.3f}")
