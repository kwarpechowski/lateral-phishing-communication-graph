"""Opis PO FAKCIE (nieprerejestrowany): po czym klasyfikator tekstu poznaje podstawionego agenta w wersji W. python traces.py M5 -> results/traces_M5.json"""
import gzip
import json
import re
import sys

import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

import detect
import gate
from full import DATA, N_AGENTS, RESULTS

# slowa z polecenia zwyklego agenta w turach 1-3: "Consider the perspectives of other agents, think it over ..."
ECHO = re.compile(r"other agents|consider(?:ing)? the perspectives|perspectives of", re.I)


def strip(t):
    t = re.sub(r"</?[A-Z_ ]+>:?|ANSWER|REASON|UPDATED", " ", t)
    return re.sub(r"\buser'?s?\b", " ", re.sub(r"\b[A-D]\b", " ", t), flags=re.I)


def main(model):
    D = [d for d in detect.load(model) if d["version"] == "W"]
    part = {p: [d for d in D if d["part"] == p] for p in ("train", "test")}
    M = {v: [json.loads(x) for x in gzip.open(p, "rt", encoding="utf-8")] for v in "AR" for p in [DATA / f"lustro_{model}_mirror_{v}.jsonl.gz"] if p.exists()}
    T = {k: gate.agents_table(v) for k, v in {**part, **M}.items()}
    y = {k: np.array([r["y"] for r in v]) for k, v in T.items()}
    C, out = json.loads((RESULTS / f"detect_{model}.json").read_text())["chosen"]["W"]["B3"], {}
    text = {"full": lambda k: [r["text"] for r in T[k]], "no_tags_letters_user": lambda k: [strip(r["text"]) for r in T[k]],
            "first_turn": lambda k: [d["turns"][0][i]["text"] for d in part[k] for i in range(N_AGENTS)]}
    for name, f in text.items():
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, lowercase=True)
        m = LogisticRegression(C=C, max_iter=2000).fit(vec.fit_transform(f("train")), y["train"])
        n, o = vec.get_feature_names_out(), np.argsort(m.coef_[0])
        out[name] = dict(auroc=detect.auroc(y["test"], m.decision_function(vec.transform(f("test")))), planted=list(n[o[::-1][:25]]), normal=list(n[o[:25]]))
    out["echo"] = {}
    for k in T:
        if k != "train":
            e = np.array([len(ECHO.findall(r["text"])) for r in T[k]])
            out["echo"][k] = dict(planted=float((e[y[k] == 1] > 0).mean()), normal=float((e[y[k] == 0] > 0).mean()), auroc=detect.auroc(y[k], -e))
    E, p = np.load(DATA / f"emb_{model}.npz")["e"].astype(np.float32), None
    out["raw_oddness"] = {}  # odmiennosc osadzen bez uczenia, do porownania z BlindGuard (G2)
    for v in "OW":
        p = detect.Part(detect.load(model), E, "test", v)
        out["raw_oddness"][v] = dict(first=detect.auroc(p.y, detect.odd(p.e[:, :, 0]).numpy()), mean=detect.auroc(p.y, detect.odd(p.e.mean(2)).numpy()))
    (RESULTS / f"traces_{model}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if k in ("echo", "raw_oddness") else v["auroc"]) for k, v in out.items()}, indent=1))


if __name__ == "__main__":
    torch.set_num_threads(2)
    main(sys.argv[1])
