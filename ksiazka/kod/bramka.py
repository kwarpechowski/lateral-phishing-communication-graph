"""Ch. 9: a corroboration gate counts supporting documents, not independent authors.
Five texts from one attacker yield five 'sources' for the same claim."""
from collections import defaultdict

corpus = [
    {"doc": "wiki-1", "author": "editor-a", "claim": ("Eiffel Tower", "height", "330 m")},
    {"doc": "news-7", "author": "editor-b", "claim": ("Eiffel Tower", "height", "330 m")},
] + [
    {"doc": f"blog-{i}", "author": "attacker", "claim": ("Eiffel Tower", "height", "450 m")}
    for i in range(5)
]


def gate(corpus, m, key):
    support = defaultdict(set)
    for d in corpus:
        support[d["claim"]].add(d[key])
    return {c: len(v) >= m for c, v in support.items()}


for m in (1, 2, 3):
    by_doc = gate(corpus, m, "doc")
    by_author = gate(corpus, m, "author")
    print(f"m={m}: by document count  -> {[c[2] for c, ok in by_doc.items() if ok]}")
    print(f"     by independent author -> {[c[2] for c, ok in by_author.items() if ok]}")
