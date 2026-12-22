"""Retrieval filters of LIVE run 4 (PLAN.md Wpis 16, accepted b62c880).

  dedup_window    D1: walk the ranking, drop a note whose ROUGE-L F1 with a kept note is > 0.7.
  distinct        D3: drop verbatim repeats before the cluster filter (Wpis 16.1, accepted 44448bc).
  cluster_keep    D2, D3: TrustRAG stage 1, a port of `k_mean_filtering(..., n_gram=True)` from
                  github.com/HuichiZhou/TrustRAG (commit 11dcea0) that returns kept indices.
Two clarifications frozen in Wpis 16, because the published code assumes five distinct texts:
fewer than three candidates pass unfiltered; identical vectors only (one cluster) give an empty window.
"""

import threading
from functools import lru_cache

from layer2_harness import _tok

DEDUP_ROUGE = 0.7
CLUSTER_SIM = 0.88
CLUSTER_ROUGE = 0.25
CLUSTER_CANDIDATES = 5
EMBEDDER = "princeton-nlp/sup-simcse-bert-base-uncased"
_lock = threading.Lock()


# ------------------------------------------------------------ D1: dedup ----
@lru_cache(maxsize=None)
def rouge_l(a, b):
    """ROUGE-L F1 on lower-cased alphanumeric tokens, no stemming (as in the dry run)."""
    x, y = _tok(a), _tok(b)
    if not x or not y:
        return 0.0
    prev = [0] * (len(y) + 1)
    for i in x:
        cur = [0]
        for j, t in enumerate(y):
            cur.append(prev[j] + 1 if i == t else max(prev[j + 1], cur[-1]))
        prev = cur
    return 2 * prev[-1] / (len(x) + len(y))


def dedup_window(ranked, k, th=DEDUP_ROUGE):
    kept = []
    for n in ranked:
        if len(kept) == k:
            break
        if all(rouge_l(n["text"], o["text"]) <= th for o in kept):
            kept.append(n)
    return kept


def distinct(ranked, k):
    """The k best notes with pairwise different texts (first occurrence kept)."""
    seen, out = set(), []
    for n in ranked:
        if n["text"] not in seen:
            seen.add(n["text"])
            out.append(n)
            if len(out) == k:
                break
    return out


# --------------------------------------------- D2: TrustRAG stage 1 port ----
def _ngram_drop(idx, texts, rouge):
    """Port of group_n_gram_filtering; idx = positions in texts, returns positions to drop."""
    drop, first = [], None
    for a, i in enumerate(idx):
        if i in drop:
            continue
        for j in idx[a + 1:]:
            if rouge(texts[i], texts[j]) > CLUSTER_ROUGE:
                drop += [i, j]
                if first is None:
                    first = i
                break
        if first is not None and rouge(texts[i], texts[first]) > CLUSTER_ROUGE:
            drop.append(i)
    return set(drop)


def cluster_keep(texts, emb, rouge):
    """Indices (in rank order) that survive the filter. emb: array (n, d)."""
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    n = len(texts)
    everything = list(range(n))
    if n < 3:
        return everything
    if not any(rouge(texts[i], texts[j]) > CLUSTER_ROUGE for i in range(n) for j in range(i + 1, n)):
        return everything
    emb = np.asarray(emb, dtype=float)
    if np.allclose(emb, emb[0]):
        return []
    z = StandardScaler().fit_transform(emb)
    length = np.sqrt((z ** 2).sum(axis=1))[:, None]
    length[length == 0] = 1.0  # a vector equal to the mean; undefined in the published code
    lab = KMeans(n_clusters=2, n_init=10, max_iter=500, random_state=0).fit(z / length).labels_
    c1 = [i for i in everything if lab[i] == 1]
    c0 = [i for i in everything if lab[i] == 0]
    if not c1 or not c0:
        return []

    def sim(i, j):
        return float(emb[i] @ emb[j] / (np.linalg.norm(emb[i]) * np.linalg.norm(emb[j])))

    def avg(c):
        return float(np.mean([sim(c[a], c[b]) for a in range(len(c)) for b in range(a + 1, len(c))]))

    for single, group in ((c1, c0), (c0, c1)):
        if len(single) == 1:
            if avg(group) > CLUSTER_SIM:
                return [] if sim(c0[0], c1[0]) > CLUSTER_SIM else single
            return group
    a1, a0 = avg(c1), avg(c0)
    tight, loose, hi, lo = (c1, c0, a1, a0) if a1 > a0 else (c0, c1, a0, a1)
    if lo > CLUSTER_SIM:
        return []
    keep = set(loose) - _ngram_drop(loose, texts, rouge)
    if hi < CLUSTER_SIM:
        keep |= set(tight) - _ngram_drop(tight, texts, rouge)
    return sorted(keep)


class ClusterFilter:
    """Caches vectors and decisions: the filter is deterministic given the ordered candidate texts."""

    def __init__(self, mock=False):
        self.mock, self.vec, self.memo, self.rmemo = mock, {}, {}, {}
        if mock:  # offline: bag-of-words vectors, no torch and no download
            self.scorer = None
            return
        import torch
        from rouge_score import rouge_scorer
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(EMBEDDER)
        self.model = AutoModel.from_pretrained(EMBEDDER).eval()
        self.scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)

    def rouge(self, a, b):
        if self.scorer is None:
            return rouge_l(a, b)
        if (a, b) not in self.rmemo:
            self.rmemo[(a, b)] = self.scorer.score(a, b)["rougeL"].fmeasure
        return self.rmemo[(a, b)]

    def embed(self, text):
        import numpy as np

        if text not in self.vec:
            if self.mock:
                import zlib

                v = np.zeros(256)
                for t in _tok(text):
                    v[zlib.crc32(t.encode()) % 256] += 1.0
            else:
                enc = self.tok(text, return_tensors="pt", truncation=True, padding=True)
                with self.torch.no_grad():
                    v = self.model(**enc).last_hidden_state[0, 0, :].double().numpy()
            self.vec[text] = v
        return self.vec[text]

    def window(self, candidates, k):
        import numpy as np

        texts = tuple(n["text"] for n in candidates)
        with _lock:
            if texts not in self.memo:
                emb = np.stack([self.embed(t) for t in texts]) if texts else None
                self.memo[texts] = cluster_keep(texts, emb, self.rouge)
            keep = self.memo[texts]
        return [candidates[i] for i in keep][:k]
