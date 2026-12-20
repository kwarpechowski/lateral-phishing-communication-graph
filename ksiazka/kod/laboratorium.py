"""Ch. 20: an end-to-end mini-laboratory. A graph-first organisation, five weeks of
legitimate mail with two-sided noise, a stealthy cascade in week 6 with matched timing,
event-causal features, four detectors plus a time-only control, metrics over seeds and
one deliberate leak for comparison. Everything numpy; about a second per seed."""
import numpy as np
from metryki import auc, sensitivity_at_fpr

B, WEEKS = 28, 6
OFFICE = [d * 4 + h for d in range(5) for h in (1, 2)]


def organisation(rng, firms=5, size=10):
    n = firms * size
    contacts = [[] for _ in range(n)]
    for f in range(firms):
        members = list(range(f * size, (f + 1) * size))
        for u in members:                                  # each knows ~5 colleagues
            for v in rng.choice([m for m in members if m != u], 5, replace=False):
                if v not in contacts[u]:
                    contacts[u].append(int(v))
                    contacts[int(v)].append(u)
        a, b = f * size, ((f + 1) % firms) * size          # partnership ring between bosses
        contacts[a].append(b)
        contacts[b].append(a)
    rhythm = [set(rng.choice(OFFICE, 5, replace=False).tolist()) for _ in range(n)]
    return n, contacts, rhythm


def legit_week(rng, w, n, contacts, rhythm):
    ev = []
    for s in range(n):
        for _ in range(rng.poisson(6)):
            b = int(rng.choice(sorted(rhythm[s]))) if rng.random() < 0.85 else int(rng.integers(B))
            ev.append((w * B + b, s, int(rng.choice(contacts[s])), 0))
    return ev


def stealthy_cascade(rng, w, contacts, bucket_dist, carriers=2, fanout=3, hops=3):
    """One sending per carrier per bucket; times drawn from the legitimate bucket distribution."""
    ev, frontier = [], [int(rng.integers(len(contacts)))]
    for _ in range(hops):
        nxt = []
        for c in frontier[:carriers]:
            b = int(rng.choice(B, p=bucket_dist))
            for r in rng.choice(contacts[c], min(fanout, len(contacts[c])), replace=False):
                ev.append((w * B + b, c, int(r), 1))
                nxt.append(int(r))
        frontier = nxt
    return ev


def features(stream, n, contacts, profile_weeks, test_week):
    """Event-causal features for events of the test week. `profile_weeks` defines the
    rhythm profile window -- passing the test week in it is the deliberate leak."""
    prof = np.zeros((n, B))
    for t, s, r, y in stream:
        if t // B in profile_weeks and y == 0:
            prof[s, t % B] += 1
    sent_hist = np.zeros(n)
    for t, s, r, y in stream:
        if t // B < test_week:
            sent_hist[s] += 1
    rows, recv_recent, sent_bucket = [], {}, {}
    for t, s, r, y in sorted(stream):
        if t // B != test_week:
            continue
        vol = sent_bucket.get((s, t), 0) - sent_hist[s] / (test_week * B)
        off = -prof[s, t % B]
        nb = set(contacts[r])
        wave = sum(1 for (v, tt) in recv_recent.items() if v in nb and t - tt <= 2)
        rows.append((vol, off, wave, t % B, y))
        sent_bucket[(s, t)] = sent_bucket.get((s, t), 0) + 1          # update after scoring
        recv_recent[r] = t
    return np.array(rows, dtype=float)


def rank(x):
    return np.argsort(np.argsort(x)) / len(x)


def run(seed, leak=False):
    rng = np.random.default_rng(seed)
    n, contacts, rhythm = organisation(rng)
    stream = [e for w in range(WEEKS) for e in legit_week(rng, w, n, contacts, rhythm)]
    hist = np.bincount([t % B for t, *_ in stream if t // B < WEEKS - 1], minlength=B) + 1.0
    for _ in range(4):
        stream += stealthy_cascade(rng, WEEKS - 1, contacts, hist / hist.sum())
    weeks = set(range(WEEKS)) if leak else set(range(WEEKS - 1))
    F = features(stream, n, contacts, weeks, WEEKS - 1)
    y = F[:, 4].astype(bool)
    det = {"volumetric": F[:, 0], "rhythm": F[:, 1], "wave": F[:, 2],
           "fusion (mean rank)": rank(F[:, 0]) + rank(F[:, 1]) + rank(F[:, 2]),
           "control: bucket only": -np.log(hist[F[:, 3].astype(int)])}
    return {k: (auc(v[y], v[~y]), sensitivity_at_fpr(v[y], v[~y], 0.01)) for k, v in det.items()}


seeds = range(8)
honest = [run(s) for s in seeds]
leaky = [run(s, leak=True) for s in seeds]
print(f"{'detector':<22}{'AUC':>14}{'sens@1%':>12}")
for k in honest[0]:
    a = np.array([r[k][0] for r in honest])
    s = np.array([r[k][1] for r in honest])
    print(f"{k:<22}{a.mean():>8.3f} ±{a.std():.3f}{s.mean():>9.3f}")
a = np.array([r["rhythm"][0] for r in leaky])
s = np.array([r["rhythm"][1] for r in leaky])
print(f"{'rhythm, LEAKY profile':<22}{a.mean():>8.3f} ±{a.std():.3f}{s.mean():>9.3f}")
d = np.array([h["wave"][0] - h["volumetric"][0] for h in honest])
print(f"paired AUC difference wave - volumetric: {d.mean():+.3f} (positive in {int((d > 0).sum())}/{len(d)} seeds)")
