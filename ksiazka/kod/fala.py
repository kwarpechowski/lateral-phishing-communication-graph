"""Ch. 6: two event-causal features on a toy stream -- the sender-side volumetric
count and the recipient-side wave. Events are (sender, recipient, bucket) in a
frozen total order; a feature for event i may only read events before i."""
from collections import defaultdict

# a firm of 6 people who all know each other, plus an outsider x
contacts = defaultdict(set)
firm = ["a", "b", "c", "d", "e", "f"]
for u in firm:
    for v in firm:
        if u != v:
            contacts[u].add(v)
contacts["x"] = {"a"}
contacts["a"].add("x")

# stealthy cascade from compromised 'a': one sending per bucket, each to 2 colleagues;
# infected recipients forward later. Legitimate mail interleaved.
stream = [
    ("x", "a", 0, 0), ("c", "d", 0, 0),                  # legit
    ("a", "b", 1, 1), ("a", "c", 1, 1),                  # attack: a -> b, c
    ("e", "f", 2, 0),                                    # legit
    ("b", "d", 2, 1), ("b", "e", 2, 1),                  # attack: b forwards
    ("c", "f", 3, 1), ("c", "a", 3, 1),                  # attack: c forwards
    ("d", "e", 3, 0),                                    # legit
]


def volumetric(i):
    """How many messages the sender sent in the same bucket before this event."""
    s, _, b, _ = stream[i]
    return sum(1 for j in range(i) if stream[j][0] == s and stream[j][2] == b)


def wave(i, window=1):
    """How many distinct contacts of the recipient received mail in the last
    `window` buckets (or earlier in this bucket) from someone who had just received mail."""
    s, v, b, _ = stream[i]
    recent = [stream[j] for j in range(i) if b - window <= stream[j][2] <= b]
    got_mail = {r for _, r, _, _ in recent}
    return len({r for snd, r, _, _ in recent if r in contacts[v] and snd in got_mail | {s}})


print(f"{'event':<14}{'label':>6}{'volumetric':>12}{'wave':>6}")
for i, (s, v, b, y) in enumerate(stream):
    print(f"{s}->{v} @b{b:<8}{y:>6}{volumetric(i):>12}{wave(i):>6}")
