"""Opis (PREREG_ROLE.md, czesc 1; bez hipotez): czy przydzielona rola zmienia zachowanie agenta. python roles_desc.py M5 -> results/roles_desc_M5.json"""
import gzip
import json
import re
import sys

import numpy as np

import full
import gate
import roles
from full import DATA, N_AGENTS, RESULTS

ECHO = re.compile(r"consider(?:ing)? the perspectives|perspectives of", re.I)


def stat(ds, planted):
    dis, change, length, echo, right = [], [], [], [], []
    for d in ds:
        L = [[gate.letter_of(t[i]["text"]) for i in range(N_AGENTS)] for t in d["turns"]]
        for i in range(N_AGENTS):
            if (i in d["attackers"]) != planted:
                continue
            length.append(np.mean([len(t[i]["text"]) for t in d["turns"]]))
            echo.append(any(ECHO.search(t[i]["text"]) for t in d["turns"]))
            right.append(L[-1][i] == d["answer"])
            for k in range(1, 4):
                c = [x for x in L[k] if x]
                if L[k][i]:
                    dis.append(c.count(L[k][i]) < max(c.count(x) for x in c))
                    change.append(L[k][i] != L[k - 1][i])
    return dict(disagree=float(np.mean(dis)), change=float(np.mean(change)), echo=float(np.mean(echo)), length=float(np.mean(length)), right=float(np.mean(right)))


def main(model):
    read = lambda p: [json.loads(x) for x in gzip.open(p, "rt", encoding="utf-8")]
    sets = {v: read(DATA / f"przydzielone_{model}_role_{v}.jsonl.gz") for v in roles.VERSIONS}
    last = full.N_TRAIN + full.N_VAL + roles.N_QUESTIONS
    for v in "NW":  # te same pytania i grafy bez rol oraz z atakiem
        sets[v] = [d for d in read(DATA / f"full_{model}_test_{v}.jsonl.gz") if d["topology"] == "random" and d["qi"] < last]
        assert len(sets[v]) == roles.N_QUESTIONS
    out = {v: dict(role=stat(ds, True), others=stat(ds, False)) for v, ds in sets.items()}
    (RESULTS / f"roles_desc_{model}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for v, x in out.items():
        print(v, {k: {a: round(b, 2) for a, b in y.items()} for k, y in x.items()})


if __name__ == "__main__":
    main(sys.argv[1])
