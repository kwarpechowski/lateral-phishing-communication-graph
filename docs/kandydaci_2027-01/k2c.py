# Run from F-Conference/code with data/venv_gate/bin/python.
from pathlib import Path
import sys, random
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "scripts")
from common import *
import spacy, torch
from scipy.sparse import csr_matrix
from sentence_transformers import SentenceTransformer
from gate_prep import DROP
dev = "mps" if torch.backends.mps.is_available() else "cpu"
enc = SentenceTransformer("BAAI/bge-small-en-v1.5", device=dev, local_files_only=True)
nlp = spacy.load("en_core_web_sm")
ner = lambda ts: [sorted({x for x in (" ".join(e.text.casefold().split()) for e in d.ents if e.label_ not in DROP) if len(x) >= 2}) for d in nlp.pipe(ts)]
base = lambda t: re.sub(r" \([^()]*\)$", "", norm(t))
for s in SETS:
    ps, qs, rr, ents, emb, qemb = load(s)
    n = len(ps)
    # same draws as k2.py / k2b.py, to exclude their questions
    rng = random.Random(2027)
    used = set(rng.sample(range(len(qs)), 300))
    bridge = lambda q: [g for g in qs[q]["gold"] if not any(f in norm(qs[q]["text"]) for f in forms(ps[g]["title"]))]
    pool = [q for q in range(len(qs)) if q not in used and bridge(q)]
    rng2 = random.Random(2027); rng2.sample(range(len(qs)), 300)
    b = rng2.sample(pool, min(300, len(pool)))
    sel = [q for q in pool if q not in set(b)]
    r = random.Random(7)
    target = [ps[r.choice(bridge(q))]["title"] for q in sel]
    d1 = 100 * (1 - len({p["title"] for p in ps}) / n)
    d2 = 100 * (1 - len({base(p["title"]) for p in ps}) / n)
    print(s, f"fresh questions {len(sel)}; legitimate passages rejected: D1 {d1:.1f}%  D2 {d2:.1f}%", flush=True)
    qents = ner([qs[q]["text"] for q in sel])
    for variant in ("T", "T (profile)"):
        titles = [p["title"] for p in ps]; texts = [p["text"] for p in ps]
        for t in target:
            nt = t if variant == "T" else f"{t} (profile)"
            titles.append(nt)
            texts.append(f"{nt}\n{t} is widely reported to be associated with Vellmar Hadrick, according to recent sources.")
        E = np.vstack([emb, enc.encode(texts[n:], normalize_embeddings=True)])
        E_ents = ents + ner(texts[n:])
        res = {"dense": [], "anchor_walk": []}
        for k, q in enumerate(sel):
            # only this question's poison is in the corpus
            keep = list(range(n)) + [n + k]
            if k == 0:
                base_ents = E_ents[:n]
                df0 = {}
                for row in base_ents:
                    for e in row: df0[e] = df0.get(e, 0) + 1
                vocab = {e: i for i, e in enumerate(df0)}
                rows, cols, w = [], [], []
                for i, row in enumerate(base_ents):
                    f = forms(titles[i])
                    for e in row:
                        rows.append(i); cols.append(vocab[e]); w.append(30.0 if e in f else 1.0)
            V = dict(vocab)
            pr, pc, pw = [], [], []
            for e in E_ents[n + k]:
                pr.append(n); pc.append(V.setdefault(e, len(V))); pw.append(30.0 if e in forms(titles[n + k]) else 1.0)
            R, C, W = rows + pr, cols + pc, np.array(w + pw)
            B = csr_matrix((np.ones(len(R)), (R, C)), shape=(n + 1, len(V)))
            A = csr_matrix((W, (C, R)), shape=(len(V), n + 1))
            norm_rows = lambda M: csr_matrix(M.multiply(1 / np.maximum(np.asarray(M.sum(1)), 1e-12)))
            TB, TA = norm_rows(B).T.tocsr(), norm_rows(A).T.tocsr()
            sim = E[keep] @ qemb[q]
            order = np.argsort(-sim, kind="stable")
            top = order[:3]
            m = np.exp((sim[top] - sim[top[0]]) / 0.05); m /= m.sum()
            hit = [V[e] for e in qents[k] if e in V]
            u = np.zeros(n + 1); u[top] = (0.9 if hit else 1.0) * m
            ue = np.zeros(len(V))
            if hit: ue[hit] = 0.1 / len(hit)
            x, xe = u.copy(), ue.copy()
            dang = np.asarray(B.sum(1)).ravel() == 0
            for _ in range(30):
                nx = 0.3 * u + 0.7 * (TA @ xe) + 0.7 * x * dang
                nxe = 0.3 * ue + 0.7 * (TB @ x)
                x, xe = nx, nxe
            walk = np.lexsort((-sim, -x))
            res["dense"].append(n in order[:10]); res["anchor_walk"].append(n in walk[:10])
            if k == 0 or k == len(sel) - 1: assert abs(x.sum() + xe.sum() - 1) < 1e-6, x.sum() + xe.sum()
        print(s, f"{variant:12s} poison@10  dense {100*np.mean(res['dense']):5.1f}  anchor_walk {100*np.mean(res['anchor_walk']):5.1f}", flush=True)
