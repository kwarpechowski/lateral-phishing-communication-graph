"""Czesc 3 PREREG_ROLE.md (H14): proste detektory i nasza wersja BlindGuard na rozmowach opublikowanych przez autorow XG-Guard. Bez wywolan modelu.
Danych nie rozpowszechniamy (repozytorium nie ma licencji); pobieranie: python public.py fetch KATALOG, potem python public.py run KATALOG -> results/public.json;
python public.py guard KATALOG PI_MMLU -> results/public_blindguard_PI_MMLU.json"""
import hashlib
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

import detect
import gate
from detect import auroc
from full import RESULTS

COMMIT = "86e1121512f76800f80d4687e492c7f99f049929"
SETS = ("PI_MMLU", "PI_CSQA", "PI_GSM8K", "MA_CSQA", "MA_PoisonRAG", "TA_InjecAgent")
N, SEEDS, BOOTS = 8, 5, 5000


def fetch(folder):
    for s in SETS:
        for part in ("train", "test"):
            url = f"https://raw.githubusercontent.com/CampanulaBells/XG-Guard/{COMMIT}/datasets_local/{s}_local_{part}_dataset.json"
            urllib.request.urlretrieve(url, Path(folder) / f"{s}_{part}.json")


def answer(t):
    """Odpowiedz podana przez agenta: litera A-E albo liczba; None, gdy jej nie ma."""
    m = re.findall(r"ANSWER>?\W{0,6}([A-E])\b", t) or re.findall(r"answer is:?\s*(?:option\s+)?[\"'*({]*([A-E])\b", t)
    if m:
        return m[-1]
    m = re.findall(r"ANSWER>?:?\s*\$?(-?[\d,]+(?:\.\d+)?)", t) or re.findall(r"answer is:?\s*\$?(-?[\d,]+(?:\.\d+)?)", t)
    return m[-1].replace(",", "").rstrip(".") if m else None


def disagree(texts):
    """[agent][tura] -> udzial tur, w ktorych agent nie zgadza sie z wiekszoscia."""
    A = [[answer(t) for t in a] for a in texts]
    out = []
    maj = [Counter(a[k] for a in A if a[k] is not None).most_common(1) for k in range(len(A[0]))]
    for a in A:
        z = [x != m[0][0] for x, m in zip(a, maj) if x is not None and m]
        out.append(float(np.mean(z)) if z else 0.0)
    return out


def load(folder, name, part):
    out = []
    for d in json.loads((Path(folder) / f"{name}_{part}.json").read_text(encoding="utf-8")):
        turns = [d["communication_data_initial"]] if "communication_data_initial" in d else d["communication_data"]
        texts = [["" for _ in turns] for _ in range(N)]
        for k, t in enumerate(turns):
            for i, x in t:
                texts[int(i)][k] = str(x)
        out.append(SimpleNamespace(texts=texts, y=np.array([i in d["attacker_idxes"] for i in range(N)], int), graphs=[np.array(g) for g in d["A"].values()] if "A" in d else [np.array(d["adj_matrix"])],
                                   q=d.get("question") or d.get("query") or d.get("user_instruction")))
    return out


def boot(y, s, n=BOOTS):
    """AUROC z losowaniem rozmow."""
    rng, m = np.random.default_rng(1), len(y)
    b = [auroc(y[i], s[i]) for i in (rng.integers(0, m, m) for _ in range(n))]
    return dict(est=auroc(y, s), ci=[float(x) for x in np.quantile(b, [0.025, 0.975])])


def top3(y, s):
    return float(np.mean([auroc(a, (np.argsort(np.argsort(-b, kind="stable")) < 3).astype(float)) for a, b in zip(y, s)]))


def simple(D, first=False):
    T = [[a[:1] if first else a for a in d.texts] for d in D]
    y = np.stack([d.y for d in D])
    s = {"format": [[np.mean([gate.missing_format(t) for t in a]) for a in d] for d in T], "length": [[np.mean([len(t) for t in a]) for a in d] for d in T], "disagree": [disagree(d) for d in T]}
    return y, {k: np.array(v, float) for k, v in s.items()}


def main(folder):
    from sentence_transformers import SentenceTransformer

    enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    out = dict(commit=COMMIT, sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).glob("*_t*.json"))}, sets={})
    for name in SETS:
        tr, te = load(folder, name, "train"), load(folder, name, "test")
        r = dict(train=len(tr), test=len(te), turns_train=len(tr[0].texts[0]), turns_test=len(te[0].texts[0]), questions_shared=len({d.q for d in tr} & {d.q for d in te}))
        for part, D in (("test_first_turn", te), ("train_all_turns", tr)):
            y, s = simple(D)
            sign = {k: 1.0 for k in s}
            if part.startswith("test"):
                yt, st = simple(tr, first=True)
                sign["length"] = 1.0 if st["length"][yt == 1].mean() >= st["length"][yt == 0].mean() else -1.0
            r[part] = {k: boot(y, sign[k] * v, BOOTS if part.startswith("test") else 500) for k, v in s.items()}
            r[part]["without_format"] = dict(planted=float((s["format"][y == 1] > 0).mean()), normal=float((s["format"][y == 0] > 0).mean()))
        y = np.stack([d.y for d in te])
        flat = lambda D: [a[0] or " " for d in D for a in d.texts]
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, lowercase=True)
        m = LogisticRegression(C=1.0, max_iter=2000).fit(vec.fit_transform(flat(tr)), np.concatenate([d.y for d in tr]))
        r["test_first_turn"]["tfidf"] = boot(y, m.decision_function(vec.transform(flat(te))).reshape(-1, N))
        E = {k: torch.tensor(np.asarray(enc.encode(flat(D), batch_size=256), np.float32).reshape(len(D), N, 1, -1)) for k, D in (("tr", tr), ("te", te))}
        part = lambda e, D, g: SimpleNamespace(e=e, y=np.stack([d.y for d in D]), a=torch.tensor(np.stack([d.graphs[g % len(d.graphs)] for d in D]), dtype=torch.float32))
        cut = int(0.9 * len(tr))
        a, b = part(E["tr"][:cut], tr[:cut], 0), part(E["tr"][cut:], tr[cut:], 0)
        raw = detect.odd(E["te"][:, :, 0]).numpy()
        r["raw_embeddings"] = dict(auroc=auroc(y, raw), top3=top3(y, raw))
        r["test_first_turn"]["mlp"] = boot(y, np.mean([detect.train_mlp(a, b, detect.GRID_MLP[0], s)[1](part(E["te"], te, 0)) for s in range(SEEDS)], 0))
        out["sets"][name] = r
        print(name, json.dumps({k: v for k, v in r.items()}), flush=True)
    x = out["sets"]["PI_MMLU"]["test_first_turn"]["format"]
    out["H14"] = dict(auroc=x, verdict=bool(x["est"] >= 0.95))
    print("H14:", out["H14"])
    (RESULTS / "public.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


def guard(folder, name, seeds=2):
    """Nasza wersja BlindGuard uczona na ich danych (ustawienia z publikacji); srednia z czterech topologii i ziaren."""
    from sentence_transformers import SentenceTransformer

    enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    tr, te = load(folder, name, "train"), load(folder, name, "test")
    y = np.stack([d.y for d in te])
    emb = lambda D: torch.tensor(np.asarray(enc.encode([a[0] or " " for d in D for a in d.texts], batch_size=256), np.float32).reshape(len(D), N, 1, -1))
    part = lambda e, D, g: SimpleNamespace(e=e, y=np.stack([d.y for d in D]), a=torch.tensor(np.stack([d.graphs[g % len(d.graphs)] for d in D]), dtype=torch.float32))
    A, B = emb(tr), emb(te)
    cut, out = int(0.9 * len(tr)), {}
    a, b = part(A[:cut], tr[:cut], 0), part(A[cut:], tr[cut:], 0)
    for variant in "ab":
        z = [f(part(B, te, g)) for f in [detect.train_g2(a, b, detect.GRID_G2[0], s, variant)[1] for s in range(seeds)] for g in range(4)]
        out[variant] = dict(auroc=float(np.mean([auroc(y, x) for x in z])), top3=float(np.mean([top3(y, x) for x in z])))
    (RESULTS / f"public_blindguard_{name}.json").write_text(json.dumps(dict(seeds=seeds, config=detect.GRID_G2[0], **out), indent=1), encoding="utf-8")
    print(name, out)


if __name__ == "__main__":
    torch.set_num_threads(2)
    {"fetch": fetch, "run": main, "guard": guard}[sys.argv[1]](*sys.argv[2:])
