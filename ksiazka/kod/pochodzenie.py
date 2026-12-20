"""Ch. 22: a provenance-aware knowledge store. Every document carries an
authenticated inserter, an ingestion path and a timestamp; every extracted fact
links back to its documents. The gate counts independent inserters, and revoking a
document removes the facts that only it supported."""
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Doc:
    doc_id: str
    inserter: str      # authenticated identity, not a name written in the text
    path: str          # ingestion path: crawler, manual, integration
    ts: int            # insertion time


class Store:
    def __init__(self):
        self.docs = {}
        self.facts = defaultdict(set)          # fact -> supporting doc ids

    def add(self, doc, facts):
        self.docs[doc.doc_id] = doc
        for f in facts:
            self.facts[f].add(doc.doc_id)

    def independent_sources(self, fact):
        return {(self.docs[d].inserter, self.docs[d].path) for d in self.facts[fact]}

    def trusted(self, fact, m):
        return len(self.independent_sources(fact)) >= m

    def revoke(self, doc_id):
        gone = []
        for f, ds in list(self.facts.items()):
            ds.discard(doc_id)
            if not ds:
                gone.append(f)
                del self.facts[f]
        del self.docs[doc_id]
        return gone


s = Store()
s.add(Doc("wiki-1", "editor-a", "crawler", 100), [("Eiffel", "height", "330 m")])
s.add(Doc("news-7", "editor-b", "integration", 140), [("Eiffel", "height", "330 m")])
for i in range(5):    # five texts uploaded in one minute through one compromised API key
    s.add(Doc(f"blog-{i}", "api-key-17", "manual", 900 + i), [("Eiffel", "height", "450 m")])
s.add(Doc("blog-5", "api-key-17", "manual", 905), [("Eiffel", "architect", "Mallory")])

for fact in list(s.facts):
    print(f"{fact[2]:>8}: docs={len(s.facts[fact])}, independent={len(s.independent_sources(fact))}, "
          f"trusted@m=2: {s.trusted(fact, 2)}")
burst = [d.doc_id for d in s.docs.values() if d.inserter == "api-key-17" and 895 <= d.ts <= 960]
print("burst from one inserter:", burst)
for d in burst:
    removed = s.revoke(d)
    if removed:
        print(f"revoked {d}: facts removed {[f[2] for f in removed]}")
print("remaining facts:", sorted(f[2] for f in s.facts))
