"""Analiza PO FAKCIE (nieprerejestrowana, 01.01.2027): AUROC przy dopasowanej dlugosci wypowiedzi; bez wywolan modelu jezykowego.

    python posthoc3.py M4    # -> results/posthoc3_length_M4.json

Dopasowanie: agentow zbioru testowego dzielimy na 10 rownolicznych przedzialow wedlug sredniej dlugosci wypowiedzi i porownujemy
atakujacego ze zwyklym agentem tylko w tym samym przedziale (srednia AUROC z przedzialow wazona liczba par). Obie liczby (zwykla i
dopasowana) licza topologie lacznie, wiec zwykla moze sie roznic od tablic glownych (tam srednia po topologiach).
"""
import json
import sys

import numpy as np

import detect
from detect import Part, auroc
from full import DATA, RESULTS

BINS, SEEDS, BOOTS = 10, 5, 2000


def matched(y, s, b):
    num = den = 0.0
    for k in np.unique(b):
        m = b == k
        pairs = y[m].sum() * (~y[m]).sum()
        if pairs:
            num += pairs * auroc(y[m], s[m])
            den += pairs
    return num / den, den


def main(model):
    dialogs = detect.load(model)
    emb = np.load(DATA / f"emb_{model}.npz")["e"].astype(np.float32)
    chosen = json.loads((RESULTS / f"detect_{model}.json").read_text())["chosen"]
    out = dict(model=model, bins=BINS, versions={})
    for v in ("O", "W"):
        tr, va, te = (Part(dialogs, emb, p, v) for p in ("train", "val", "test"))
        fns, _ = detect.simple(tr, va, SEEDS)
        variant = chosen[v]["G1"]["variant"]
        cfg = chosen[v]["G1" + variant]
        fns["G1"] = [detect.train_g1(tr, va, cfg, s, variant)[1] for s in range(SEEDS)]
        y = te.y.ravel().astype(bool)
        length = te.col("length").ravel()
        bins = np.searchsorted(np.quantile(length, np.linspace(0, 1, BINS + 1)[1:-1]), length)
        q = np.repeat(te.q, te.y.shape[1])
        qs, rng = np.unique(q), np.random.default_rng(1)
        idx = {k: np.flatnonzero(q == k) for k in qs}
        draws = [np.concatenate([idx[k] for k in rng.choice(qs, len(qs))]) for _ in range(BOOTS)]
        res = {}
        for name in ("B1", "B2", "B3", "B4", "B5", "G1"):
            s = [f(te).ravel() for f in fns[name]]
            plain = float(np.mean([auroc(y, z) for z in s]))
            m = float(np.mean([matched(y, z, bins)[0] for z in s]))
            z = np.mean(s, 0)  # przedzial z losowania pytan liczony dla sredniego wyniku po ziarnach
            boot = [matched(y[i], z[i], bins[i])[0] for i in draws]
            res[name] = dict(plain=plain, matched=m, matched_ci=[float(x) for x in np.quantile(boot, [0.025, 0.975])])
            print(v, name, f"plain {plain:.3f}  matched {m:.3f}  {res[name]['matched_ci']}", flush=True)
        _, pairs = matched(y, length, bins)
        res["pairs_kept"] = float(pairs / (y.sum() * (~y).sum()))
        res["attacker_share_by_bin"] = [float(y[bins == k].mean()) for k in range(BINS)]
        out["versions"][v] = res
    (RESULTS / f"posthoc3_length_{model}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
