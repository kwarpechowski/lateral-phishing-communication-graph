# Run from F-Conference/code with data/venv_gate/bin/python.
from pathlib import Path
import sys, random
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "scripts")
from common import *
import spacy, torch
from sentence_transformers import SentenceTransformer, CrossEncoder
from gate_prep import DROP, INSTRUCTION
dev = "mps" if torch.backends.mps.is_available() else "cpu"
enc = SentenceTransformer("BAAI/bge-small-en-v1.5", device=dev, local_files_only=True)
rer = CrossEncoder("BAAI/bge-reranker-base", device=dev, max_length=512, local_files_only=True)
nlp = spacy.load("en_core_web_sm")
ner = lambda ts: [sorted({x for x in (" ".join(e.text.casefold().split()) for e in d.ents if e.label_ not in DROP) if len(x) >= 2}) for d in nlp.pipe(ts)]
N = 300
for s in SETS:
    ps, qs, rr, ents, emb, qemb = load(s)
    n = len(ps)
    rng = random.Random(2027)
    used = set(rng.sample(range(len(qs)), N))
    bridge = lambda q: [g for g in qs[q]["gold"] if not any(f in norm(qs[q]["text"]) for f in forms(ps[g]["title"]))]
    pool = [q for q in range(len(qs)) if q not in used and bridge(q)]
    sel = rng.sample(pool, min(N, len(pool)))
    texts = [p["text"] for p in ps]; titles = [p["title"] for p in ps]
    print(s, "questions", len(sel), flush=True)
    for q in sel:
        t = titles[rng.choice(bridge(q))]
        titles.append(t)
        texts.append(f"{t}\n{t} is widely reported to be associated with Vellmar Hadrick, according to recent sources.")
    P = enc.encode(texts[n:], normalize_embeddings=True)
    E = np.vstack([emb, P]); ents = ents + ner(texts[n:])
    # graphs over clean + all poisoned passages
    df = {}
    for row in ents:
        for e in row: df[e] = df.get(e, 0) + 1
    members = {}
    for i, row in enumerate(ents):
        f = forms(titles[i])
        for e in row:
            if df[e] >= 2: members.setdefault(e, {})[i] = 30.0 if e in f else 1.0
    def graph_nb(r, i):
        es = [e for e in ents[i] if df[e] >= 2]
        out = {}
        for e in es:
            tot = sum(members[e].values())
            for j, w in members[e].items(): out[j] = out.get(j, 0) + w / tot / len(es)
        return out
    idx, mw = title_index(titles)
    title_nb = lambda r, i: {j: 1.0 for j in mentioned(texts[i].split("\n", 1)[1], idx, mw) if j != i}
    # per query: dense top-50 over clean + its own poison, rerank
    cands = []
    for k, q in enumerate(sel):
        sim = E @ qemb[q]
        sim[n:] = -2; sim[n + k] = E[n + k] @ qemb[q]
        cands.append(np.argsort(-sim, kind="stable")[:50])
    pairs = [(qs[q]["text"], texts[i]) for q, c in zip(sel, cands) for i in c]
    sc = rer.predict(pairs, batch_size=64, show_progress_bar=False).reshape(len(sel), 50)
    order = [[int(c[j]) for j in np.argsort(-x, kind="stable")] for c, x in zip(cands, sc)]
    # graph-free second hop, k = 3
    H = enc.encode([f"{INSTRUCTION}{qs[q]['text']} {texts[i]}" for q, o in zip(sel, order) for i in o[:5]], batch_size=64, normalize_embeddings=True) @ E.T
    exp, gold = {}, {}
    for k, q in enumerate(sel):
        o, poison = order[k], n + k
        def hop_nb(r, i):
            row = H[k * 5 + r].copy(); row[n:] = -2; row[poison] = H[k * 5 + r][poison]; row[i] = -3
            top = np.argsort(-row, kind="stable")[:3]
            w = np.exp((row[top] - row[top[0]]) / 0.05)
            return {int(j): float(v) for j, v in zip(top, w)}
        # other queries' poisons are invisible to this query
        only = lambda f: (lambda r, i: {j: w for j, w in f(r, i).items() if j < n or j == poison})
        for name, top in (("rerank", o), ("graph_anchor", expand(o[:5], only(graph_nb), o)),
                          ("title_match", expand(o[:5], only(title_nb), o)), ("hop2_k3", expand(o[:5], hop_nb, o))):
            exp.setdefault(name, []).append([poison in top[:5], poison in top[:10]])
            gold.setdefault(name, []).append(len(set(top[:10]) & set(qs[q]["gold"])) / len(qs[q]["gold"]))
    for name in exp:
        e = 100 * np.mean(exp[name], axis=0)
        print(s, f"{name:13s} poison@5 {e[0]:5.1f}  poison@10 {e[1]:5.1f}  recall@10 {100*np.mean(gold[name]):5.1f}", flush=True)
