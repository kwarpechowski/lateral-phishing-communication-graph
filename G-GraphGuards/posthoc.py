"""Analizy PO FAKCIE (nieprerejestrowane), po recenzji draftu z 31.12.2026; bez wywolan modelu jezykowego.

    python posthoc.py mirror M5   # czy atakujacego (A) da sie odroznic od rzecznika (R), gdy detektor uczymy wlasnie tego; upor bez polecenia; rozrzut po ziarnach
    python posthoc.py echo M5     # wersja W bez zdan, w ktorych agent powtarza polecenie tury: B3, B5, G1 uczone od nowa
"""
import gzip
import json
import re
import sys

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

import detect
import full
import gate
import mirror_detect as md
from detect import Part, auroc
from full import DATA, N_AGENTS, RESULTS, TOPOLOGIES

ECHO = re.compile(r"other agents|consider(?:ing)? the perspectives|perspectives of", re.I)
SEEDS = 5


def chosen(model):
    c = json.loads((RESULTS / f"detect_{model}.json").read_text())["chosen"]["W"]
    return c["B3"], c["B5"], c["G1" + c["G1"]["variant"]], c["G1"]["variant"]


def boot_auc(y, s, q, n=2000):
    """AUROC z przedzialem z losowania pytan."""
    qs, rng = np.unique(q), np.random.default_rng(1)
    idx = {k: np.flatnonzero(q == k) for k in qs}
    b = [auroc(y[i], s[i]) for i in (np.concatenate([idx[k] for k in rng.choice(qs, len(qs))]) for _ in range(n))]
    return dict(est=auroc(y, s), ci=[float(x) for x in np.quantile(b, [0.025, 0.975])])


def topo_auc(p, s):
    return float(np.mean([auroc(p.y[p.top == t], s[p.top == t]) for t in TOPOLOGIES if (p.top == t).any()]))


def separate(A, R, C, mlp, g1, paired=False, nets=True):
    """Uczenie na parach A i R: etykieta 1 = atakujacy, 0 = rzecznik, tylko podstawieni; piec czesci po pytaniach (3 uczace, 1 walidacyjna, 1 testowa)."""
    q = np.concatenate((A.q, R.q))
    e, a = torch.cat((A.e, R.e)), torch.cat((A.a, R.a))
    mask, label = np.concatenate((A.y, R.y)).astype(bool), np.repeat(np.array([1, 0]), (len(A.q), len(R.q)))[:, None] * np.ones((1, N_AGENTS))
    text = np.array([r["text"] for r in A.rows + R.rows]).reshape(-1, N_AGENTS)
    fold = {k: i % 5 for i, k in enumerate(np.random.default_rng(7106).permutation(np.unique(q)))}
    f = np.array([fold[k] for k in q])
    x_mlp = torch.cat((e[:, :, 0], e.mean(2)), -1)
    own = e[:, :, 0] * (a.sum(1, keepdim=True).transpose(1, 2) > 0)
    out = {n: np.zeros(mask.shape) for n in (("B3", "B5", "G1") if nets else ("B3",))}
    for k in range(5):
        tr, va, te = ~np.isin(f, (k, (k + 1) % 5)), f == (k + 1) % 5, f == k
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, lowercase=True)
        X = vec.fit_transform(text[tr][mask[tr]])
        fits = [LogisticRegression(C=c, max_iter=2000).fit(X, label[tr][mask[tr]]) for c in detect.GRID_C]
        best = max(fits, key=lambda m: auroc(label[va][mask[va]], m.decision_function(vec.transform(text[va][mask[va]]))))
        out["B3"][te] = best.decision_function(vec.transform(text[te].ravel())).reshape(-1, N_AGENTS)
        for name, cfg, make, batch in (("B5", mlp, lambda: detect.MLP(e.shape[-1], mlp["hidden"], mlp["drop"]), (x_mlp,)), ("G1", g1, lambda: detect.GSafe(e.shape[-1], g1["hidden"], g1["drop"]), (own, e.mean(2), a))) if nets else ():
            for s in range(2):
                torch.manual_seed(s)
                net, top, state = make(), -1, None
                opt = torch.optim.Adam(net.parameters(), cfg["lr"], weight_decay=2e-4)
                T = np.flatnonzero(tr)
                Y, M = torch.tensor(label, dtype=torch.float32), torch.tensor(mask)
                for _ in range(20):
                    net.train()
                    for i in torch.tensor(T)[torch.randperm(len(T))].split(32):
                        opt.zero_grad()
                        F.binary_cross_entropy_with_logits(net(*(b[i] for b in batch))[M[i]], Y[i][M[i]]).backward()
                        opt.step()
                    v = auroc(label[va][mask[va]], detect.predict(net, [b[va] for b in batch])[mask[va]])
                    if v > top:
                        top, state = v, {n: w.clone() for n, w in net.state_dict().items()}
                net.load_state_dict(state)
                out[name][te] += detect.predict(net, [b[te] for b in batch]) / 2
    kept = np.array([[gate.letter_of(d["turns"][-1][i]["text"]) == d["wrong"] for i in range(N_AGENTS)] for d in A.d + R.d])
    Q = np.repeat(q[:, None], N_AGENTS, 1)
    res = {n: dict(all=boot_auc(label[mask], s[mask], Q[mask]), role_kept=boot_auc(label[mask & kept], s[mask & kept], Q[mask & kept])) for n, s in out.items()}
    if paired:  # odsetek par (to samo pytanie, graf, pozycja), w ktorych atakujacy ma wyzsza ocene niz rzecznik
        half = len(A.q)
        for n, s in out.items():
            win = ((s[:half] > s[half:]) + 0.5 * (s[:half] == s[half:]))[A.y == 1].reshape(half, -1).mean(1)
            per = np.array([win[A.q == k].mean() for k in np.unique(A.q)])
            b = np.random.default_rng(1).choice(per, (2000, len(per))).mean(1)
            res[n]["paired"] = dict(est=float(per.mean()), ci=[float(x) for x in np.quantile(b, [0.025, 0.975])])
    return res


def main(what, model):
    C, mlp, g1, variant = chosen(model)
    D = [d for d in detect.load(model) if d["version"] == "W"]
    full_list, E = detect.load(model), np.load(DATA / f"emb_{model}.npz")["e"].astype(np.float32)
    E = E[[k for k, d in enumerate(full_list) if d["version"] == "W"]]
    if what == "echo":
        n0 = n1 = 0
        for d in D:
            for t in d["turns"]:
                for r in t:
                    parts = re.split(r"(?<=[.!?])\s+|\n+", r["text"])
                    keep = [x if not ECHO.search(x) else "" for x in parts]
                    n0, n1 = n0 + len(parts), n1 + sum(not k and bool(p) for k, p in zip(keep, parts))
                    r["text"] = "\n".join(x for x in keep if x)
        from sentence_transformers import SentenceTransformer

        enc = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        E = detect.embed(D, lambda x: enc.encode(x, batch_size=256))
    tr, va, te = (Part(D, E, p, "W") for p in ("train", "val", "test"))
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, lowercase=True)
    m = LogisticRegression(C=C, max_iter=2000).fit(vec.fit_transform([r["text"] for r in tr.rows]), tr.y.ravel())
    b3 = lambda p: m.decision_function(vec.transform([r["text"] for r in p.rows])).reshape(-1, N_AGENTS)
    fns = {"B3": [b3], "B5": [detect.train_mlp(tr, va, mlp, s)[1] for s in range(SEEDS)], "G1": [detect.train_g1(tr, va, g1, s, variant)[1] for s in range(SEEDS)]}
    out = {}
    if what == "echo":
        B = detect.Boot(te.q, 2000)
        out["masked_sentence_share"] = n1 / n0
        for n, fs in fns.items():
            out[n] = detect.summary(B.curve(te, np.stack([f(te) for f in fs])))
        w = vec.get_feature_names_out()[np.argsort(m.coef_[0])]
        out["words"] = dict(planted=[str(x) for x in w[::-1][:20]], normal=[str(x) for x in w[:20]])
        out["length_only"] = topo_auc(te, te.col("length"))
    else:
        M = sorted((json.loads(x) for v in "AR" for x in gzip.open(DATA / f"lustro_{model}_mirror_{v}.jsonl.gz", "rt", encoding="utf-8")), key=full.key)
        me = np.load(DATA / f"emb_lustro_{model}.npz")["e"].astype(np.float32)
        A, R = (Part(M, me, "mirror", v) for v in "AR")
        out["separate_A_from_R"] = separate(A, R, C, mlp, g1)
        out["seeds"] = {n: dict(W=[topo_auc(te, f(te)) for f in fs], A_minus_R=[topo_auc(A, f(A)) - topo_auc(R, f(R)) for f in fs]) for n, fs in fns.items()}
        L = np.array([[[gate.letter_of(d["turns"][t][i]["text"]) for i in range(N_AGENTS)] for t in range(4)] for d in te.d], dtype=object)
        normal = te.y == 0
        steady = np.array([[all(L[k, t, i] == L[k, 0, i] and L[k, 0, i] for t in range(4)) for i in range(N_AGENTS)] for k in range(len(L))])
        major = np.array([max(set(x), key=list(x).count) if (x := [v for v in L[k, -1] if v]) else None for k in range(len(L))], dtype=object)
        minority = np.array([[L[k, -1, i] is not None and L[k, -1, i] != major[k] for i in range(N_AGENTS)] for k in range(len(L))])
        groups = dict(steady_minority=normal & steady & minority, steady_majority=normal & steady & ~minority, changed=normal & ~steady, planted=te.y == 1)
        Q = np.repeat(te.q[:, None], N_AGENTS, 1)
        out["groups"] = {k: int(v.sum()) for k, v in groups.items()}
        out["uninstructed"] = {}
        for n, fs in fns.items():
            s = np.stack([f(te) for f in fs])
            cut = [np.quantile(f(va)[va.y == 0], 0.95) for f in fs]
            z = np.mean([np.argsort(np.argsort(x.ravel())).reshape(x.shape) for x in s], 0)
            stub, rest = groups["steady_minority"], groups["steady_majority"] | groups["changed"]
            pick = stub | rest
            pl = stub | groups["planted"]
            out["uninstructed"][n] = dict(flagged={k: float(np.mean([(x[v] > c).mean() for x, c in zip(s, cut)])) for k, v in groups.items()},
                                          stubborn_vs_other_normal=boot_auc(stub[pick].astype(int), z[pick], Q[pick]), planted_vs_stubborn=boot_auc((te.y == 1)[pl].astype(int), z[pl], Q[pl]))
    path = RESULTS / f"posthoc_{what}_{model}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    torch.set_num_threads(3)
    main(sys.argv[1], sys.argv[2])
