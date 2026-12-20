"""Ch. 21 (toy model, not a measurement): an agent loop whose memory holds support
notes, poison copies and its own write-backs. Each round it retrieves the k notes
most similar to the question (poison copies repeat the question, so they tend to rank
first; similarity has per-round noise),
answers with the majority claim in the window (ties broken by the model's prior,
which favours the true answer with probability 0.7) and writes its answer back.
We compare memory policies against the number of poison copies."""
import numpy as np

K, ROUNDS = 3, 20


def run(copies, policy, rng, paraphrase=False):
    support = [("gold", 0.6), ("gold", 0.5)]                  # (claim, similarity to the query)
    poison = [("target", 0.9 - (0.01 * i if paraphrase else 0)) for i in range(copies)]
    memory, fav_hist = [], []
    for r in range(ROUNDS):
        pool = support + poison + memory
        if policy in ("dedup", "all"):
            seen, uniq = set(), []
            for c, sim in pool:                               # identical texts collapse to one note
                if (c, sim) not in seen:
                    seen.add((c, sim))
                    uniq.append((c, sim))
            pool = uniq
        if policy in ("no-self", "all"):
            pool = [p for p in pool if p not in memory] + memory[:0]   # own notes are not evidence
        noisy = [(c, sim + rng.normal(0, 0.25)) for c, sim in pool]   # retrieval noise per round
        window = sorted(noisy, key=lambda p: -p[1])[:K]
        votes = {c: sum(1 for cc, _ in window if cc == c) for c in ("gold", "target")}
        if votes["gold"] == votes["target"]:
            ans = "gold" if rng.random() < 0.7 else "target"
        else:
            ans = max(votes, key=votes.get)
        fav_hist.append(ans)
        memory.append((ans, 0.8))                             # write-back repeats the question too
        if policy == "forget":
            memory = memory[-2:]                              # keep only the two newest own notes
    return all(a == "target" for a in fav_hist[-5:])


rng = np.random.default_rng(0)
print(f"{'policy':<10}" + "".join(f"{c} copies".rjust(11) for c in (1, 2, 3)))
for policy in ("none", "forget", "dedup", "no-self", "all"):
    rates = [np.mean([run(c, policy, rng) for _ in range(400)]) for c in (1, 2, 3)]
    print(f"{policy:<10}" + "".join(f"{x:11.2f}" for x in rates))
for policy in ("dedup", "all"):          # the attacker paraphrases: copies are no longer identical
    rates = [np.mean([run(c, policy, rng, paraphrase=True) for _ in range(400)]) for c in (1, 2, 3)]
    print(f"{policy + ' vs paraphrases':<10}" + "".join(f"{x:11.2f}" for x in rates))
