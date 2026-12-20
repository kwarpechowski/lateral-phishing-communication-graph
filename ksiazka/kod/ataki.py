"""Ch. 3: four attack schedules on one small organisation -- how the same
compromise looks to a per-bucket counter on the sender side.
Each schedule returns events (sender, recipient, bucket)."""
import random

random.seed(4)
firm = [f"u{i}" for i in range(8)]
contacts = {u: [v for v in firm if v != u] for u in firm}
active = {u: sorted(random.sample(range(28), 6)) for u in firm}   # each account's rhythm
past_recipients = {u: random.sample(contacts[u], 3) for u in firm}


def blast(seed="u0", fanout=4):
    """Naive cascade: every carrier writes to `fanout` contacts in the same bucket."""
    ev, frontier, b = [], [seed], 10
    for depth in range(3):
        nxt = []
        for c in frontier:
            for r in random.sample(contacts[c], fanout):
                ev.append((c, r, b))
                nxt.append(r)
        frontier, b = nxt[:3], b + 1
    return ev


def stealthy(seed="u0", carriers=1, fanout=2, buckets=range(8, 28)):
    """K carriers, one sending per bucket, each sending to `fanout` recipients."""
    ev, carriers_list = [], [seed] + random.sample(contacts[seed], carriers - 1)
    for i, b in enumerate(buckets):
        c = carriers_list[i % len(carriers_list)]
        for r in random.sample(contacts[c], fanout):
            ev.append((c, r, b))
    return ev


def adaptive(seed="u0", fanout=2):
    """Insider: writes only in its own active buckets and only to past recipients."""
    return [(seed, r, b) for b in active[seed] for r in random.sample(past_recipients[seed], fanout)]


def surgical(seed="u0"):
    """One message to one recipient: the CEO-to-CFO transfer request."""
    return [(seed, "u7", 13)]


def max_per_bucket(ev):
    per = {}
    for s, _, b in ev:
        per[(s, b)] = per.get((s, b), 0) + 1
    return max(per.values())


for name, ev in (("blast", blast()), ("stealthy K=1", stealthy()), ("adaptive", adaptive()),
                 ("surgical", surgical())):
    recips = {r for _, r, _ in ev}
    off = sum(b not in active[s] for s, _, b in ev)
    print(f"{name:<13} events={len(ev):3d}  distinct recipients={len(recips)}  "
          f"max sends per sender-bucket={max_per_bucket(ev)}  off-rhythm={off}/{len(ev)}")
