"""R24 (R24_PREREG.md, zaakceptowana 4c61958): realne grafy, kolejnosc w kubelku x podzial.

Istniejace harnessy sa bez zmian. Generator ataku jest wyprowadzany z ich zrodla (inspect): dochodzi tylko
identyfikator kaskady (konto poczatkowe s0), a w wariancie `active` warunek aktywnosci konta. Dla wariantu
podstawowego kazdy przebieg sprawdza, ze zdarzenia ataku sa identyczne z oryginalem.

Uzycie (z code/):
  python experiments/exp_r24_real.py tab  --dataset enron --rezym blast_det --seeds 0-19
  python experiments/exp_r24_real.py gnn  --dataset college --rezym stealthy_emp --seeds 0-9
  python experiments/exp_r24_real.py fus  --dataset college --rezym blast_det --seeds 0-9
Wyniki: results/r24_parts/<tryb>_<dataset>_<rezym>_seed<N>.csv (istniejace pliki sa pomijane).
"""

from __future__ import annotations

import argparse
import bisect
import csv
import inspect
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
PARTS = CODE / "results" / "r24_parts"

_argv = list(sys.argv)  # harnessy czyszcza sys.argv przy imporcie
import exp_cascade_realgraphs_temporal as SN  # noqa: E402
import exp_cascade_realtime_enron as EN  # noqa: E402
import exp_cascade_realtime_enron_full as FULL  # noqa: E402
from exp_cascade import _index_traffic, _node_features, _recall_at_fpr  # noqa: E402
from exp_cascade_stealth import _recall_expected  # noqa: E402
from exp_cascade_sweep import _compa_window_features  # noqa: E402

sys.argv = _argv

REZYMY = {
    "blast_det": (None, "det", "causal"),
    "stealthy_det": (2, "det", "causal"),
    "stealthy_emp": (2, "emp", "causal"),
    "adaptive_unbounded": (2, "emp", "adaptive_unbounded"),
    "adaptive_bounded": (2, "emp", "adaptive_bounded"),
}
ACT_WINDOW = 28


# ---------------- generator z identyfikatorem kaskady ----------------
def _derive(fn, module, active):
    src = inspect.getsource(fn)
    n_app = src.count("casc.append(")
    src, k = re.subn(r"(casc\.append\(\(u, v, [\w()]+, 1)\)\)", r"\1, s0))", src)
    assert k == n_app and k >= 3, (fn.__name__, k, n_app)
    if active:
        src, a = re.subn(r"\n( +)(t0 = sample_start\([^\n]*\))", r"\n\1\2\n\1s0 = _SEED(s0, t0)", src)
        src, b = re.subn(r"\n( +)for u in frontier:\n", r"\n\1for u in frontier:\n\1    if not _ACT(u, bucket):\n\1        continue\n", src)
        src, c = re.subn(r"\n( +)for u, tu in frontier:\n", r"\n\1for u, tu in frontier:\n\1    if not _ACT(u, tu):\n\1        continue\n", src)
        assert a == 1 and b == 1 and c == 1, (fn.__name__, a, b, c)
    ns = dict(vars(module))
    exec(compile(src, f"<r24 {fn.__name__}>", "exec"), ns)
    return ns[fn.__name__], ns


_DATA: dict = {}


def load(dataset):
    if dataset not in _DATA:
        if dataset == "enron":
            nbr, sent, nb = EN.parse_enron()
            dens = EN._background_density(sent, nb)
            pools, glob = EN._gap_pools(sent)
        else:
            nbr, sent, nb = SN.parse_snap_temporal(SN.FILES[dataset])
            dens = SN._density(sent, nb)
            pools, glob = SN._gap_pools(sent)
        _DATA[dataset] = (nbr, sent, nb, dens, pools, glob)
    return _DATA[dataset]


def attacks_with_cid(dataset, rezym, seed, active=False):
    """Lista (u, v, b, 1, s0) w kolejnosci, w jakiej oryginal dopisuje ataki do strumienia."""
    nbr, sent, nb, dens, pools, glob = load(dataset)
    k, timing, mode = REZYMY[rezym]
    enron = dataset == "enron"
    orig = EN._events if enron else SN._attacks
    fn, ns = _derive(orig, EN if enron else SN, active)
    if active:
        buckets = {s: sorted(b for _r, b in v) for s, v in sent.items()}
        names = sorted(sent)
        rng_s = np.random.default_rng(seed + 24100)

        def act(u, b):
            bs = buckets.get(u, [])
            i = bisect.bisect_left(bs, b)
            return i > 0 and bs[i - 1] >= b - ACT_WINDOW

        def seed_account(s0, t0):
            if act(s0, t0):
                return s0
            pool = [s for s in names if act(s, t0)]
            return pool[int(rng_s.integers(len(pool)))] if pool else s0

        ns["_ACT"], ns["_SEED"] = act, seed_account
    args = (nbr, sent, dens, pools, glob, nb, seed, k, timing)
    out = fn(*args, attack_mode=mode, horizon=28)
    casc = [e for e in out[0] if e[3] == 1] if enron else list(out)
    if not active:
        ref = orig(*args, attack_mode=mode, horizon=28)
        ref = [e for e in ref[0] if e[3] == 1] if enron else list(ref)
        assert [e[:4] for e in casc] == ref, "R24: generator rozni sie od oryginalu"
    return casc


# ---------------- strumien i podzial ----------------
def build(dataset, rezym, seed, order, casc):
    """stream, cids, eval_pos, rng (stan po losowaniu proby legalnej, jak w run_full)."""
    sent = load(dataset)[1]
    rng = np.random.default_rng(seed)
    all_real = [(s, r, b) for s, v in sent.items() for (r, b) in v]
    pick = rng.integers(0, len(all_real), size=FULL.BENIGN_RATIO * len(casc))
    keys = {all_real[i] for i in pick}
    stream = [(s, r, b, 0) for s, r, b in all_real] + [e[:4] for e in casc]
    cids = [None] * len(all_real) + [e[4] for e in casc]
    if order == "random":
        perm = np.random.default_rng(seed + 24024).permutation(len(stream))
        stream = [stream[i] for i in perm]
        cids = [cids[i] for i in perm]
    eval_pos = {i for i, (s, v, b, lab) in enumerate(stream) if lab == 1 or (s, v, b) in keys}
    return stream, cids, eval_pos, rng


def split(stream, cids, pos, rng, seed, mode):
    vics = sorted({stream[i][1] for i in pos})
    te_v = set(np.array(vics)[rng.permutation(len(vics))[: max(1, len(vics) // 3)]])
    vic = np.array([stream[i][1] in te_v for i in pos])
    if mode == "victim":
        return ~vic, vic
    casc = sorted({cids[i] for i in pos if cids[i] is not None})
    rng_c = np.random.default_rng(seed + 20020)
    te_c = set(np.array(casc)[rng_c.permutation(len(casc))[: max(1, len(casc) // 3)]])
    att = np.array([cids[i] is not None for i in pos])
    cte = np.array([cids[i] in te_c for i in pos])
    te = vic & (~att | cte)
    tr = ~vic & (~att | ~cte)
    y = att
    assert not ({stream[pos[j]][1] for j in np.where(te & y)[0]} & {stream[pos[j]][1] for j in np.where(tr & y)[0]})
    assert not ({cids[pos[j]] for j in np.where(te & y)[0]} & {cids[pos[j]] for j in np.where(tr & y)[0]})
    return tr, te


def features_strict(stream, eval_pos):
    """Jak FULL._features_full, ale kontakty tylko ze zdarzen z wczesniejszych kubelkow."""
    by_b = defaultdict(list)
    for i, e in enumerate(stream):
        by_b[e[2]].append(i)
    nbr: dict = defaultdict(set)
    recv_b: dict = {}
    sent_b: dict = {}
    X1, Xc = {}, {}
    empty: set = set()
    for b in sorted(by_b):
        r_pref, s_pref = set(), set()
        for i in by_b[b]:
            s, v = stream[i][0], stream[i][1]
            if i in eval_pos:
                cs = nbr.get(v, empty)
                deg_v = len(cs)
                f1 = [1.0 if s in cs else 0.0, float(deg_v), float(len(nbr.get(s, empty)))]
                recent_recv, recent_sent = set(r_pref), set(s_pref)
                for bb in range(max(0, b - FULL.WINDOW), b):
                    recent_recv |= recv_b.get(bb, empty)
                    recent_sent |= sent_b.get(bb, empty)
                X1[i] = f1
                Xc[i] = f1 + [
                    len((cs - {s}) & recent_recv) / max(1, deg_v),
                    1.0 if s in recent_recv else 0.0,
                    len((cs - {s}) & recent_sent) / max(1, deg_v),
                ]
            r_pref.add(v)
            s_pref.add(s)
        recv_b[b], sent_b[b] = r_pref, s_pref
        for i in by_b[b]:
            s, v = stream[i][0], stream[i][1]
            nbr[s].add(v)
            nbr[v].add(s)
    pos = sorted(eval_pos)
    return np.array([X1[i] for i in pos], np.float32), np.array([Xc[i] for i in pos], np.float32)


def tabular_matrices(stream, eval_pos, nbr, strict=False):
    X1, Xc = features_strict(stream, eval_pos) if strict else FULL._features_full(stream, eval_pos, nbr)
    pos = sorted(eval_pos)
    compa = FULL._compa_features_full(stream, eval_pos)
    compa_w = np.hstack([compa, _compa_window_features(stream, W=2)[pos]])
    t = np.array([[stream[i][2]] for i in pos], np.float32)
    return {
        "compa": compa,
        "compa_w": compa_w,
        "tab_1hop": X1,
        "tab_ctx": Xc,
        "time_only": t,
        "tab_ctx_t": np.hstack([Xc, t]),
        "compa_w_t": np.hstack([compa_w, t]),
    }


def _fit(X, y, fit_mask, pred_mask):
    m = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(X[fit_mask], y[fit_mask])
    return m.predict_proba(X[pred_mask])[:, 1]


def _metrics(y, s):
    if y.sum() == 0 or (y == 0).sum() == 0:
        return float("nan"), float("nan"), float("nan")
    return float(roc_auc_score(y, s)), float(_recall_at_fpr(y, s)), float(_recall_expected(y, s))


def _diag(y, tr, te):
    att = y == 1
    return dict(
        n_att=int(att.sum()),
        att_train=int((att & tr).sum()),
        att_test=int((att & te).sum()),
        att_excluded=int((att & ~tr & ~te).sum()),
        prevalence_test=round(float(y[te].mean()), 4) if te.any() else float("nan"),
    )


def _followed_share(stream):
    """Odsetek zdarzen ataku, po ktorych w tym samym kubelku jest jeszcze zdarzenie legalne."""
    seen_legit, n, k = set(), 0, 0
    for s, v, b, lab in reversed(stream):
        if lab == 0:
            seen_legit.add(b)
        else:
            n += 1
            k += b in seen_legit
    return k / max(1, n)


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    tmp.rename(path)


# ---------------- blok tablicowy ----------------
def run_tab(dataset, rezym, seed):
    nbr = load(dataset)[0]
    base = attacks_with_cid(dataset, rezym, seed)
    active = attacks_with_cid(dataset, rezym, seed, active=True)
    cells = [("appended", "base"), ("random", "base"), ("random", "strict"), ("random", "active")]
    rows = []
    for order, variant in cells:
        casc = active if variant == "active" else base
        stream, cids, pos_set, rng = build(dataset, rezym, seed, order, casc)
        pos = sorted(pos_set)
        y = np.array([stream[i][3] for i in pos], np.float32)
        mats = tabular_matrices(stream, pos_set, nbr, strict=variant == "strict")
        state = rng.bit_generator.state
        splits = ("victim", "joint") if variant == "base" else ("joint",)
        extra = {}
        if variant != "strict":
            _ks, _p, probe = EN._timing_stats([stream[i] for i in pos])
            hist = SN._past_contacts(load(dataset)[1])
            _new, inactive = SN._attack_diagnostics([e[:4] for e in casc], load(dataset)[1], hist)
            extra = dict(probe=round(float(probe), 4), inactive_share=round(float(inactive), 4))
        followed = round(_followed_share(stream), 4)
        for mode in splits:
            rng.bit_generator.state = state
            tr, te = split(stream, cids, pos, rng, seed, mode)
            for det, X in mats.items():
                auc, sens, sens_exp = _metrics(y[te], _fit(X, y, tr, te)) if y[tr].sum() > 0 else (float("nan"),) * 3
                rows.append(
                    dict(
                        dataset=dataset, rezym=rezym, seed=seed, order=order, variant=variant, split=mode,
                        detector=det, auc=round(auc, 4), sens=round(sens, 4), sens_exp=round(sens_exp, 4),
                        **_diag(y, tr, te), probe=extra.get("probe", ""),
                        inactive_share=extra.get("inactive_share", ""), attack_followed_share=followed,
                    )
                )
    return rows


# ---------------- GNN ----------------
class GNN:
    def __init__(self, stream, pos, nbr, seed):
        self.stream, self.pos, self.nbr, self.seed = stream, pos, nbr, seed
        nodes = sorted({e[0] for e in stream} | {e[1] for e in stream})
        self.idx = {t: i for i, t in enumerate(nodes)}
        self.n = len(nodes)
        self.recv_b, self.sent_b = _index_traffic(stream)
        self.ef = torch.tensor(FULL._hop_features_all(stream, nbr), dtype=torch.float32)
        self.s_idx = torch.tensor([self.idx[e[0]] for e in stream])
        self.v_idx = torch.tensor([self.idx[e[1]] for e in stream])
        self.pb = FULL._per_bucket_full(stream, self.idx)
        self.y = np.array([stream[i][3] for i in pos], np.float32)

    def scores(self, fit_mask, pred_mask, epochs):
        """Jak FULL._train_temporal_full, ale zwraca wyniki zamiast metryk."""
        tr_stream = np.zeros(len(self.stream), dtype=bool)
        tr_stream[np.asarray(self.pos)[fit_mask]] = True
        Xn = _node_features(self.stream, self.nbr, self.idx, self.n, self.recv_b, self.sent_b, tr=tr_stream)
        torch.manual_seed(self.seed)
        m = FULL.TemporalGNNFull(Xn.shape[1], self.ef.shape[1])
        opt = torch.optim.Adam(m.parameters(), lr=0.01, weight_decay=5e-4)
        lossf = torch.nn.BCEWithLogitsLoss()
        lab = torch.tensor(self.pos)
        fit_lab, pred_lab = lab[torch.tensor(fit_mask)], lab[torch.tensor(pred_mask)]
        yt = torch.tensor(self.y)[torch.tensor(fit_mask)]
        for _ in range(epochs):
            m.train()
            opt.zero_grad()
            loss = lossf(m(Xn, self.pb, self.n, self.ef, self.s_idx, self.v_idx)[fit_lab], yt)
            loss.backward()
            opt.step()
        m.eval()
        with torch.no_grad():
            return torch.sigmoid(m(Xn, self.pb, self.n, self.ef, self.s_idx, self.v_idx))[pred_lab].numpy()


def run_gnn(dataset, rezym, seed, splits=("victim", "joint"), epochs=None):
    nbr = load(dataset)[0]
    casc = attacks_with_cid(dataset, rezym, seed)
    stream, cids, pos_set, rng = build(dataset, rezym, seed, "random", casc)
    pos = sorted(pos_set)
    g = GNN(stream, pos, nbr, seed)
    state = rng.bit_generator.state
    rows = []
    for mode in splits:
        rng.bit_generator.state = state
        tr, te = split(stream, cids, pos, rng, seed, mode)
        t0 = time.time()
        auc, sens, sens_exp = _metrics(g.y[te], g.scores(tr, te, epochs or FULL.EPOCHS))
        rows.append(
            dict(
                dataset=dataset, rezym=rezym, seed=seed, order="random", variant="base", split=mode,
                detector="gnn_temporal", auc=round(auc, 4), sens=round(sens, 4), sens_exp=round(sens_exp, 4),
                **_diag(g.y, tr, te), seconds=round(time.time() - t0, 1),
            )
        )
    return rows


# ---------------- fuzja (joint, random) ----------------
def _rank(x):
    from scipy.stats import rankdata

    return rankdata(x, method="average") / len(x)


def fuse(y, cids_eval, victims, tr, te, scorers, seed):
    """scorers: nazwa -> f(fit_mask, pred_mask). OOF 3x3 po ofiarach i kaskadach treningowych."""
    rng = np.random.default_rng(seed + 3033)
    att = y == 1
    vs = sorted(set(victims[tr]))
    cs = sorted({c for c, m in zip(cids_eval, tr & att) if m})
    gv = {v: i % 3 for i, v in enumerate(np.array(vs)[rng.permutation(len(vs))])}
    gc = {c: i % 3 for i, c in enumerate(np.array(cs)[rng.permutation(len(cs))])}
    vg = np.array([gv.get(v, -1) for v in victims])
    cg = np.array([gc.get(c, -1) if a else -1 for c, a in zip(cids_eval, att)])
    acc = {d: np.zeros(len(y)) for d in scorers}
    cnt = np.zeros(len(y))
    for i in range(3):
        for j in range(3):
            fit = tr & (vg != i) & (~att | (cg != j))
            val = tr & (vg == i) & (~att | (cg == j))
            if not val.any() or y[fit].sum() == 0:
                continue
            for d, f in scorers.items():
                acc[d][val] += f(fit, val)
            cnt[val] += 1
    have = tr & (cnt > 0)
    oof = {d: acc[d][have] / cnt[have] for d in scorers}
    lr = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000)
    lr.fit(np.column_stack([_rank(oof[d]) for d in scorers]), y[have])
    full = {d: f(tr, te) for d, f in scorers.items()}
    R = np.column_stack([_rank(full[d]) for d in scorers])
    full["fusion_oof"] = lr.predict_proba(R)[:, 1]
    full["rank_fusion"] = R.mean(axis=1)
    info = dict(oof_att=int((have & att).sum()), train_att=int((tr & att).sum()))
    return full, info


def run_fus(dataset, rezym, seed, epochs=None):
    nbr = load(dataset)[0]
    casc = attacks_with_cid(dataset, rezym, seed)
    stream, cids, pos_set, rng = build(dataset, rezym, seed, "random", casc)
    pos = sorted(pos_set)
    tr, te = split(stream, cids, pos, rng, seed, "joint")
    g = GNN(stream, pos, nbr, seed)
    _X1, Xc = FULL._features_full(stream, pos_set, nbr)
    Xco = FULL._compa_features_full(stream, pos_set)
    y = g.y
    scorers = {
        "compa": lambda a, b: _fit(Xco, y, a, b),
        "ctx": lambda a, b: _fit(Xc, y, a, b),
        "gnn": lambda a, b: g.scores(a, b, epochs or FULL.EPOCHS),
    }
    victims = np.array([stream[i][1] for i in pos])
    full, info = fuse(y, [cids[i] for i in pos], victims, tr, te, scorers, seed)
    rows = []
    for d, s in full.items():
        auc, sens, sens_exp = _metrics(y[te], s)
        rows.append(
            dict(
                dataset=dataset, rezym=rezym, seed=seed, detector=d, auc=round(auc, 4), sens=round(sens, 4),
                sens_exp=round(sens_exp, 4), att_test=int(y[te].sum()), **info,
            )
        )
    return rows


RUNNERS = {"tab": run_tab, "gnn": run_gnn, "fus": run_fus}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=sorted(RUNNERS))
    ap.add_argument("--dataset", required=True, choices=["enron", "college", "eu_temporal"])
    ap.add_argument("--rezym", required=True, choices=sorted(REZYMY))
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--splits", default="victim,joint")
    a = ap.parse_args()
    lo, _, hi = a.seeds.partition("-")
    for seed in range(int(lo), int(hi or lo) + 1):
        out = PARTS / f"{a.mode}_{a.dataset}_{a.rezym}_seed{seed}.csv"
        if out.exists():
            continue
        t0 = time.time()
        kw = {"splits": tuple(a.splits.split(","))} if a.mode == "gnn" else {}
        _write(out, RUNNERS[a.mode](a.dataset, a.rezym, seed, **kw))
        print(f"[r24:{a.mode}] {a.dataset} {a.rezym} seed={seed} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
