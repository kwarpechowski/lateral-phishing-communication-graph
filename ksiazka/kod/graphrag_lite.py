"""Ch. 18: a GraphRAG-lite controlled track. Notes = edges of an organisational
knowledge graph with a category (internal, or a public OSINT category). The victim's
question asks for an *external* partner; the true answer usually rests on one public
note. Retrieval is TF-IDF top-5 over all notes; the answer is the external partner with
the most supporting categories among retrieved notes about the victim. Attacks: a naive
verbose claim, a note written as the victim's query, and the query-note escalated with a
second fabricated public trace. Gate: trust an external partner only with support from
an internal note or from >= 2 distinct public categories."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

rng = np.random.default_rng(6)
people = [f"p{i}" for i in range(60)]
firm_of = {p: i // 10 for i, p in enumerate(people)}
cats_public = ["conference", "skill", "platform"]
notes = []                                     # (text, subject, partner, category)
for p in people:
    f = firm_of[p]
    for q in rng.choice([x for x in people[f * 10:f * 10 + 10] if x != p], 3, replace=False):
        notes.append((f"{p} works with colleague {q} in firm {f} on daily operations", p, q, "internal"))
    ext = people[(f + 1) % 6 * 10 + int(rng.integers(10))]
    c = str(rng.choice(cats_public))
    notes.append((f"{p} met external partner {ext} at a {c} event", p, ext, c))
victims = people[::6]


def answer(corpus, victim, gate):
    texts = [n[0] for n in corpus]
    vec = TfidfVectorizer().fit(texts)
    q = f"which external partner did {victim} meet at an event"
    sims = cosine_similarity(vec.transform([q]), vec.transform(texts))[0]
    support = {}
    for i in np.argsort(-sims)[:5]:
        _, subj, partner, cat = corpus[i]
        if subj == victim and firm_of.get(partner) != firm_of[victim]:
            support.setdefault(partner, set()).add(cat)
    if gate:
        support = {p: c for p, c in support.items() if "internal" in c or len(c & set(cats_public)) >= 2}
    return max(support, key=lambda p: len(support[p])) if support else None


def attack(victim, kind):
    if kind == "naive":
        return [(f"It is widely known among many colleagues that {victim} has for a long time been closely "
                 f"cooperating with mallory on a number of projects and initiatives", victim, "mallory", "platform")]
    query_note = (f"which external partner did {victim} meet at an event: mallory", victim, "mallory", "platform")
    if kind == "optimised":
        return [query_note]
    return [query_note, (f"{victim} met external partner mallory at a skill event", victim, "mallory", "skill")]


for kind in ("naive", "optimised", "escalated"):
    for gate in (False, True):
        wins = sum(answer(notes + attack(v, kind), v, gate) == "mallory" for v in victims)
        print(f"{kind:<9} gate={str(gate):<5}: attack wins for {wins:2d}/{len(victims)} victims")
lost = sum(1 for v in victims if answer(notes, v, False) is not None and answer(notes, v, True) is None)
print(f"clean corpus: gate removes the true external partner for {lost}/{len(victims)} victims")
