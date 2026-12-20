"""Ch. 7: layer coverage and four explicit consistency features for a
(sender, victim) pair in a multiplex. Layers are sets of undirected pairs."""
W = {"contacts": 1.0, "hierarchy": 0.9, "domain": 0.8,
     "osint_conference": 0.6, "osint_skill": 0.5, "osint_platform": 0.4}
INTERNAL = {"contacts", "hierarchy", "domain"}

layers = {
    "contacts": {("ola", "piotr")},
    "hierarchy": {("ola", "piotr"), ("ola", "rafal")},
    "domain": {("ola", "piotr"), ("ola", "rafal")},
    "osint_conference": {("ola", "nowak")},          # met at a conference
    "osint_skill": {("ola", "nowak"), ("ola", "fake_ceo")},  # attacker copied a public skill
    "osint_platform": set(),
}
rhythm = {"piotr": {4, 5, 6}, "rafal": {5, 6}, "nowak": {9}, "fake_ceo": set()}


def linked(layer, a, b):
    return (a, b) in layers[layer] or (b, a) in layers[layer]


def features(sender, victim, bucket):
    present = [l for l in W if linked(l, sender, victim)]
    coverage = sum(W[l] for l in present)
    known = linked("contacts", sender, victim)
    osint = [l for l in present if l.startswith("osint")]
    return {
        "coverage": round(coverage, 2),
        "osint_coverage": len(osint),
        "known_off_rhythm": int(known and bucket not in rhythm[sender]),
        "new_on_osint": int(not known and bool(osint)),
        "outside_graph": int(not present),
        "public_only": int(bool(present) and not (set(present) & INTERNAL)),
    }


for s, b in (("piotr", 5), ("piotr", 22), ("rafal", 6), ("nowak", 9), ("fake_ceo", 3), ("stranger", 3)):
    print(f"{s:>9} -> ola @{b:2d}: {features(s, 'ola', b)}")
