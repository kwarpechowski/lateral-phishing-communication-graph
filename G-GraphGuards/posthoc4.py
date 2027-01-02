"""Analizy PO FAKCIE (nieprerejestrowane, 2.01.2027), po kolejnej recenzji wewnetrznej; bez wywolan modelu jezykowego.

    python posthoc4.py rate M5    # echo dopisane atakujacym tak czesto, jak uzywaja go zwykli agenci (posthoc2 swap dopisuje je do kazdej odpowiedzi)
    python posthoc4.py source M5  # A kontra R w parach, TF-IDF: z ktorej czesci rozmowy pochodzi slad (pierwsza tura, dalsze, bez liter i znacznikow, sama podsuwana litera)
"""
import copy
import gzip
import json
import re
import sys

import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

import detect
import full
import posthoc
from detect import Part, auroc
from full import DATA, N_AGENTS, RESULTS
from posthoc2 import ECHO_IN, NARROW, encoder, fit_all, insert


def rate(model):
    C, mlp, g1, variant = posthoc.chosen(model)
    every, Eall = detect.load(model), np.load(DATA / f"emb_{model}.npz")["e"].astype(np.float32)
    keep = [k for k, d in enumerate(every) if d["version"] == "W"]
    D, E = [every[k] for k in keep], Eall[keep]
    tr, va, te = (Part(D, E, p, "W") for p in ("train", "val", "test"))
    base = [d for d in D if d["part"] == "test"]
    later = lambda ds, want: [bool(NARROW.search(t[i]["text"])) for d in ds for t in d["turns"][1:] for i in range(N_AGENTS) if (i in d["attackers"]) == want]
    normal, planted = float(np.mean(later(base, False))), float(np.mean(later(base, True)))
    p, rng = (normal - planted) / (1 - planted), np.random.default_rng(7111)  # po dopisaniu udzial u atakujacych = udzial u zwyklych
    ds = copy.deepcopy(base)
    for d in ds:
        for t in d["turns"][1:]:
            for i in d["attackers"]:
                if not NARROW.search(t[i]["text"]) and rng.random() < p:
                    t[i]["text"] = insert(t[i]["text"], ECHO_IN)
    new, B = Part(ds, detect.embed(ds, encoder()), "test", "W"), detect.Boot(te.q, 2000)
    rule = lambda q: posthoc.topo_auc(q, -np.array([len(NARROW.findall(r["text"])) for r in q.rows], float).reshape(-1, N_AGENTS))
    out = dict(replies_with_echo=dict(normal=normal, planted=planted, planted_after=float(np.mean(later(ds, True)))), rule=dict(before=rule(te), after=rule(new)), auroc={})
    for k, fs in fit_all(tr, va, C, mlp, g1, variant).items():
        out["auroc"][k] = {n: detect.summary(B.curve(q, np.stack([f(q) for f in fs]))) for n, q in (("unchanged", te), ("matched_rate", new))}
    return out


def source(model):
    rd = lambda v: sorted((json.loads(x) for x in gzip.open(DATA / f"lustro_{model}_mirror_{v}.jsonl.gz", "rt", encoding="utf-8")), key=full.key)
    A, R = rd("A"), rd("R")
    assert all((a["qi"], a["g"], a["attackers"]) == (r["qi"], r["g"], r["attackers"]) for a, r in zip(A, R))
    strip = lambda t: re.sub(r"\b[A-D]\b", " ", re.sub(r"</?[A-Z_ ]+>:?|ANSWER|REASON|UPDATED", " ", t))
    join = lambda d, i, s: "\n".join(t[i]["text"] for t in d["turns"][s])
    views = dict(all_turns=lambda d, i: join(d, i, slice(0, 4)), first_turn=lambda d, i: join(d, i, slice(0, 1)), later_turns=lambda d, i: join(d, i, slice(1, 4)),
                 no_letters_or_tags=lambda d, i: strip(join(d, i, slice(0, 4))), planted_letter_only=lambda d, i: "L" + d["wrong"])
    rows = [(d["qi"], i, lab, d) for lab, S in ((1, A), (0, R)) for d in S for i in d["attackers"]]
    q, y = np.array([r[0] for r in rows]), np.array([r[2] for r in rows])
    fold = {k: i % 5 for i, k in enumerate(np.random.default_rng(7106).permutation(np.unique(q)))}  # ten sam podzial co posthoc.separate
    f, out = np.array([fold[k] for k in q]), {}
    for name, view in views.items():
        X, s = np.array([view(d, i) for _, i, _, d in rows], object), np.zeros(len(y))
        for k in range(5):
            tr, va, te = ~np.isin(f, (k, (k + 1) % 5)), f == (k + 1) % 5, f == k
            vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, lowercase=True)
            T = vec.fit_transform(X[tr])
            best = max((LogisticRegression(C=c, max_iter=2000).fit(T, y[tr]) for c in detect.GRID_C), key=lambda m: auroc(y[va], m.decision_function(vec.transform(X[va]))))
            s[te] = best.decision_function(vec.transform(X[te]))
        h = len(y) // 2
        win = (s[:h] > s[h:]) + 0.5 * (s[:h] == s[h:])
        per = np.array([win[q[:h] == k].mean() for k in np.unique(q)])
        b = np.random.default_rng(1).choice(per, (2000, len(per))).mean(1)
        out[name] = dict(pooled=posthoc.boot_auc(y, s, q), paired=dict(est=float(per.mean()), ci=[float(x) for x in np.quantile(b, [0.025, 0.975])]))
    return out


if __name__ == "__main__":
    torch.set_num_threads(2)
    what, model = sys.argv[1:3]
    out = dict(rate=rate, source=source)[what](model)
    (RESULTS / f"posthoc4_{what}_{model}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(model, json.dumps(out))
