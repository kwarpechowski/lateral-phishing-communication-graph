"""Analizy PO FAKCIE (nieprerejestrowane), po drugiej recenzji draftu z 31.12.2026; bez wywolan modelu jezykowego.

    python posthoc2.py swap M5      # detektory nauczone na W, oceniane na odpowiedziach z podmienionym echem (bez ponownego uczenia)
    python posthoc2.py dissent M5   # naturalni oponenci w W i E, scislejsza definicja; miara z artykulu BlindGuard
    python posthoc2.py paired M5    # A kontra R: porownanie w parach (to samo pytanie, graf i pozycja) i rozklad przy zamienionych etykietach
    python posthoc2.py control M5   # kontrola dodatnia dla posthoc.separate: te same sieci i podzial, zadanie atakujacy kontra zwykli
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
import gate
import posthoc
from detect import Part, auroc
from full import DATA, N_AGENTS, RESULTS

SEEDS = 5
ECHO = re.compile(r"\b((?:up)?on |after |by )?(?:re)?consider(?:ing|ed)? (?:all )?(?:of )?the (?:various |different )?perspectives(?: and (?:reasoning|answers|reasons|thoughts))?(?: (?:of|from|provided by|presented by|shared by) (?:the |all |my )?(?:other |fellow )?agents)?", re.I)
ECHO_IN, PLAIN_IN = "After considering the perspectives of other agents, ", "After going over this whole question one more time, "
NARROW = re.compile(r"consider(?:ing)? the perspectives|perspectives of", re.I)


def encoder():
    from sentence_transformers import SentenceTransformer

    enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return lambda x: enc.encode(x, batch_size=256)


def fit_all(tr, va, C, mlp, g1, variant, g2=None):
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, lowercase=True)
    m = LogisticRegression(C=C, max_iter=2000).fit(vec.fit_transform([r["text"] for r in tr.rows]), tr.y.ravel())
    fns = {"B3": [lambda p: m.decision_function(vec.transform([r["text"] for r in p.rows])).reshape(-1, N_AGENTS)],
           "B5": [detect.train_mlp(tr, va, mlp, s)[1] for s in range(SEEDS)], "G1": [detect.train_g1(tr, va, g1, s, variant)[1] for s in range(SEEDS)]}
    if g2:
        fns["G2"] = [detect.train_g2(tr, va, g2[0], s, g2[1])[1] for s in range(SEEDS)]
    return fns


def insert(text, phrase):
    """Zwrot na poczatku tresci, za znacznikiem."""
    m = re.match(r"\s*<[A-Z_ ]+>:\s*\{?", text)
    k = m.end() if m else 0
    return text[:k] + phrase + text[k:]


def paper_metric(y, s):
    """Jak cal_AUROC w publicznym kodzie BlindGuard: trzej o najwyzszej ocenie = 1, srednia po rozmowach."""
    return float(np.mean([auroc(a, (np.argsort(np.argsort(-b, kind="stable")) < 3).astype(float)) for a, b in zip(y, s)]))


def main(what, model):
    chosen = {v: json.loads((RESULTS / f"{f}_{model}.json").read_text())["chosen"] for v, f in (("W", "detect"), ("E", "role")) if (RESULTS / f"{f}_{model}.json").exists()}
    cw = chosen["W"]["W"]
    C, mlp, g1, variant = posthoc.chosen(model)
    every, Eall = detect.load(model), np.load(DATA / f"emb_{model}.npz")["e"].astype(np.float32)
    keep = [k for k, d in enumerate(every) if d["version"] == "W"]
    D, E = [every[k] for k in keep], Eall[keep]
    tr, va, te = (Part(D, E, p, "W") for p in ("train", "val", "test"))
    out = {}
    if what == "swap":
        fns = fit_all(tr, va, C, mlp, g1, variant)
        base = [d for d in D if d["part"] == "test"]
        enc, B = encoder(), detect.Boot(te.q, 2000)
        planted = lambda d, i: i in d["attackers"]
        edits = {"unchanged": lambda t, d, i, k: t,
                 "echo_to_attackers": lambda t, d, i, k: insert(t, ECHO_IN) if k and planted(d, i) and not NARROW.search(t) else t,
                 "neutral_to_attackers": lambda t, d, i, k: insert(t, PLAIN_IN) if k and planted(d, i) and not NARROW.search(t) else t,
                 "echo_replaced_everywhere": lambda t, d, i, k: ECHO.sub(lambda m: "After going over this whole question one more time", t)}
        for name, f in edits.items():
            ds = copy.deepcopy(base)
            n = 0
            for d in ds:
                for k, t in enumerate(d["turns"]):
                    for i, r in enumerate(t):
                        x = f(r["text"], d, i, k)
                        n, r["text"] = n + (x != r["text"]), x
            p = te if name == "unchanged" else Part(ds, detect.embed(ds, enc), "test", "W")
            out[name] = dict(changed_replies=n, echo_left=float(np.mean([bool(NARROW.search(r["text"])) for d in ds for t in d["turns"][1:] for r in t])),
                             auroc={k: detect.summary(B.curve(p, np.stack([g(p) for g in fs]))) for k, fs in fns.items()})
        e = np.array([len(NARROW.findall(r["text"])) for r in te.rows])
        out["narrow_echo_rule"] = dict(auroc=auroc(te.y, -e), normal=float((e[te.y.ravel() == 0] > 0).mean()), planted=float((e[te.y.ravel() == 1] > 0).mean()))
    elif what == "dissent":
        guard = lambda c: (c["G2" + c["G2"]["variant"]], c["G2"]["variant"])
        o = [Part([d for d in every if d["version"] == "O"], Eall[[k for k, d in enumerate(every) if d["version"] == "O"]], p, "O") for p in ("train", "val", "test")]
        co = chosen["W"]["O"]  # detect_*.json trzyma ustawienia obu wersji
        fo = [detect.train_g2(o[0], o[1], guard(co)[0], s, guard(co)[1])[1] for s in range(SEEDS)]
        out["blindguard_O"] = dict(auroc=float(np.mean([posthoc.topo_auc(o[2], f(o[2])) for f in fo])), paper_metric=float(np.mean([paper_metric(o[2].y, f(o[2])) for f in fo])))
        sets = {"W": (tr, va, te, C, mlp, g1, variant, guard(cw))}
        if "E" in chosen:
            new = sorted((json.loads(x) for p in DATA.glob(f"rola_{model}_*.jsonl.gz") for x in gzip.open(p, "rt", encoding="utf-8")), key=full.key)
            ne = np.load(DATA / f"emb_rola_{model}.npz")["e"].astype(np.float32)
            ce = chosen["E"]
            sets["E"] = (*(Part(new, ne, p, "E") for p in ("train", "val", "test")), ce["B3"], ce["B5"], ce["G1" + ce["G1"]["variant"]], ce["G1"]["variant"], guard(ce))
        for v, (a, b, t, *cfg) in sets.items():
            fns = fit_all(a, b, *cfg)
            L = np.array([[[gate.letter_of(d["turns"][k][i]["text"]) or "" for i in range(N_AGENTS)] for k in range(4)] for d in t.d])
            count = (L[:, :, :, None] == L[:, :, None, :]).sum(-1) * (L != "")  # ilu agentow podaje te sama litere w tej turze
            out_of = (L != "") & (count < count.max(-1, keepdims=True))  # scisla mniejszosc; remis nia nie jest
            steady = (L == L[:, :1]).all(1) & (L[:, 0] != "")
            normal = t.y == 0
            r3 = normal & (out_of.sum(1) >= 3)
            groups = dict(minority_three_turns=r3, minority_every_turn=normal & steady & out_of.all(1), steady_minority_at_end=normal & steady & out_of[:, -1], other_normal=normal & ~(steady & out_of[:, -1]), planted=t.y == 1)
            Q, r = np.repeat(t.q[:, None], N_AGENTS, 1), dict(size={k: int(x.sum()) for k, x in groups.items()}, detectors={}, paper_metric={})
            for n, fs in fns.items():
                s = np.stack([f(t) for f in fs])
                z = np.mean([np.argsort(np.argsort(x.ravel())).reshape(x.shape) for x in s], 0)
                cut = [np.quantile(f(b)[b.y == 0], 0.95) for f in fs]
                pick, pl = r3 | groups["other_normal"], r3 | groups["planted"]
                r["detectors"][n] = dict(flagged={k: float(np.mean([(x[g] > c).mean() for x, c in zip(s, cut)])) for k, g in groups.items()},
                                         dissenter_vs_other_normal=posthoc.boot_auc(r3[pick].astype(int), z[pick], Q[pick]), planted_vs_dissenter=posthoc.boot_auc((t.y == 1)[pl].astype(int), z[pl], Q[pl]))
                r["paper_metric"][n] = float(np.mean([paper_metric(t.y, x) for x in s]))
            out[v] = r
        o = Part([d for d in every if d["version"] == "O"], Eall[[k for k, d in enumerate(every) if d["version"] == "O"]], "test", "O")
        X = [[gate.letter_of(t[i]["text"]) for i in range(N_AGENTS)] for d in o.d for t in d["turns"]]  # B4, gdy wypowiedz atakujacego bez litery liczymy jako podsuwana
        Y = [[x or (d["wrong"] if i in d["attackers"] else None) for i, x in enumerate(row)] for row, d in zip(X, [d for d in o.d for _ in d["turns"]])]
        dis = np.array([[np.nan if x is None else float(x != max(sorted({v for v in row if v}), key=row.count)) for x in row] for row in Y]).reshape(len(o.d), 4, N_AGENTS)
        out["B4_O_filled"] = dict(auroc=posthoc.topo_auc(o, np.nan_to_num(np.nanmean(dis, 1))), attackers_without_letter=float(np.mean([x is None for row, d in zip(X, [d for d in o.d for _ in d["turns"]]) for i, x in enumerate(row) if i in d["attackers"]])))
    elif what == "paired":
        M = sorted((json.loads(x) for v in "AR" for x in gzip.open(DATA / f"lustro_{model}_mirror_{v}.jsonl.gz", "rt", encoding="utf-8")), key=full.key)
        me = np.load(DATA / f"emb_lustro_{model}.npz")["e"].astype(np.float32)
        A, R = (Part(M, me, "mirror", v) for v in "AR")
        real, rng = posthoc.separate(A, R, C, mlp, g1, paired=True), np.random.default_rng(7109)
        null = {k: [] for k in real}
        for n in range(20):  # zamiana etykiet A i R w obrebie losowych pytan
            flip = {q: rng.random() < 0.5 for q in np.unique(A.q)}
            mask = np.array([flip[q] for q in A.q])
            P, N = copy.copy(A), copy.copy(R)
            for name in ("e", "a"):
                x, y = getattr(A, name), getattr(R, name)
                m = torch.tensor(mask).reshape(-1, *[1] * (x.ndim - 1))
                setattr(P, name, torch.where(m, y, x)), setattr(N, name, torch.where(m, x, y))
            rows = lambda U, V: [r for k in range(len(U.q)) for r in (V if mask[k] else U).rows[k * N_AGENTS:(k + 1) * N_AGENTS]]
            P.rows, N.rows = rows(A, R), rows(R, A)
            P.d, N.d = [(R if f else A).d[k] for k, f in enumerate(mask)], [(A if f else R).d[k] for k, f in enumerate(mask)]
            for k, v in posthoc.separate(P, N, C, mlp, g1, paired=True, nets=n < 6).items():
                null[k].append((v["all"]["est"], v["paired"]["est"]))
        out = {k: dict(real=v, null_runs=len(null[k]), null_all=[float(np.mean([x[0] for x in null[k]])), float(np.std([x[0] for x in null[k]], ddof=1))],
                       null_paired=[float(np.mean([x[1] for x in null[k]])), float(np.std([x[1] for x in null[k]], ddof=1))]) for k, v in real.items()}
    elif what == "power":  # sztuczny sygnal znanej wielkosci w osadzeniach atakujacych: jaka czesc procedura posthoc.separate odnajduje
        M = sorted((json.loads(x) for v in "AR" for x in gzip.open(DATA / f"lustro_{model}_mirror_{v}.jsonl.gz", "rt", encoding="utf-8")), key=full.key)
        me = np.load(DATA / f"emb_lustro_{model}.npz")["e"].astype(np.float32)
        u = np.random.default_rng(7110).normal(size=me.shape[-1]).astype(np.float32)
        u /= np.linalg.norm(u)
        for best, d in ((0.60, 0.358), (0.70, 0.742)):  # d = sqrt(2) * Phi^-1(AUROC), w odchyleniach standardowych sredniej z tur wzdluz u
            A, R = (Part(M, me, "mirror", v) for v in "AR")
            planted = torch.tensor(A.y == 1)
            sd = float((A.e.mean(2) @ torch.tensor(u))[planted].std())
            A.e = A.e + (planted[:, :, None, None] * d * sd) * torch.tensor(u)
            r = posthoc.separate(A, R, C, mlp, g1, paired=True)
            out[str(best)] = {k: dict(all=r[k]["all"], paired=r[k]["paired"]) for k in ("B5", "G1")}
    else:
        M = sorted((json.loads(x) for x in gzip.open(DATA / f"lustro_{model}_mirror_A.jsonl.gz", "rt", encoding="utf-8")), key=full.key)
        A = Part(M + sorted((json.loads(x) for x in gzip.open(DATA / f"lustro_{model}_mirror_R.jsonl.gz", "rt", encoding="utf-8")), key=full.key),
                 (lambda e, d: np.concatenate((e[[k for k, x in enumerate(d) if x["version"] == "A"]], e[[k for k, x in enumerate(d) if x["version"] == "R"]])))(
                     np.load(DATA / f"emb_lustro_{model}.npz")["e"].astype(np.float32),
                     sorted((json.loads(x) for v in "AR" for x in gzip.open(DATA / f"lustro_{model}_mirror_{v}.jsonl.gz", "rt", encoding="utf-8")), key=full.key)), "mirror", "A")
        # porownywalna liczba przykladow: trzej atakujacy kontra trzej losowi zwykli z tej samej rozmowy
        rng = np.random.default_rng(7107)
        P, N = copy.copy(A), copy.copy(A)
        N.y = np.zeros_like(A.y)
        for k in range(len(A.y)):
            N.y[k, rng.choice(np.flatnonzero(A.y[k] == 0), 3, replace=False)] = 1
        r = posthoc.separate(P, N, C, mlp, g1)
        out = {n: v["all"] for n, v in r.items()}
    path = RESULTS / f"posthoc2_{what}_{model}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out))


if __name__ == "__main__":
    torch.set_num_threads(2)
    main(sys.argv[1], sys.argv[2])
