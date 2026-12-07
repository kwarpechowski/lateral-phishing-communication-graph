# -*- coding: utf-8 -*-
"""BJ4/B2+B5: metody bazowe bez uczenia + dodatkowe punkty pracy (prereg BJ4).

Na DOKLADNIE tych samych zdarzeniach, seedach (20) i podziale po ofiarach co:
  * Tab. 2 (exp_multiplex default: realne warstwy, 14 zdarzen/ofiare,
    rytm est. wariantu mux_est), oraz
  * Tab. 3 (exp_extended/exp_tc_ablation: ablation mix, 24 zdarzenia/ofiare,
    rytm z historii _in_rhythm_stream)
porownuje detektor multiplex+rytm (LightGBM) z metodami bez uczenia:
  * wspolni sasiedzi (CN), Jaccard, Adamic-Adar — na grafie KONTAKTOW;
  * te same miary na SUMIE wszystkich warstw;
  * regresja logistyczna (default sklearn) na tych samych cechach co LightGBM.

BJ4/B5 (metryki drugorzędne, dla WSZYSTKICH detektorow Tab. 2 i Tab. 3):
  sens@FPR {0.5%, 1%, 5%}, czesciowe AUC dla FPR<=5%, alarmy na 1000 legalnych.

BJ4/B3 (analiza bledow, kanal A): przy progu FPR 1% rozklad chybionych atakow
wg kanalu/zgodnosci z rytmem i FP wg typu legalnego nadawcy (per seed, do CI).

Wyjscia:
  results/exp_baselines.csv           (+ _perseed.csv)   — B2+B5, obie mieszanki
  results/exp_errors.csv              (+ _perseed.csv)   — B3, obie mieszanki
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

sys.argv = [sys.argv[0]]

from exp_extended import REAL_OSINT, _eval, _prepare  # noqa: E402
from exp_multiplex import _adj, _events, _features as _mpx_features, _self_rows  # noqa: E402
from exp_tc_ablation import _in_rhythm_stream  # noqa: E402
from experiments.week_axis import hist_rows  # noqa: E402
from graph.build_layers import build_layers  # noqa: E402

SEEDS = list(range(20))
FPRS = (0.005, 0.01, 0.05)


def sens_at(y, s, fpr_t):
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    m = fpr <= fpr_t
    return float(tpr[m].max()) if m.any() else 0.0


def pauc(y, s, fpr_t=0.05):
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    m = fpr <= fpr_t
    if not m.any() or fpr[m][-1] == 0:
        return 0.0
    # normalizowana czesciowa AUC (pionowo zdefiniowana, 0.5=szansa)
    x = np.append(fpr[m], fpr_t)
    yy = np.append(tpr[m], np.interp(fpr_t, fpr, tpr))
    return float(np.trapezoid(yy, x) / fpr_t)


def alarms_per_1000(y, s, fpr_t=0.01):
    y, s = np.asarray(y), np.asarray(s)
    neg = s[y == 0]
    if len(neg) == 0:
        return 0.0
    k = int(np.ceil(fpr_t * len(neg)))
    if k < 1:
        return 0.0
    thr = np.sort(neg)[-k]
    return float((neg >= thr).mean() * 1000)


def _split(vic, seed):
    order = sorted(set(vic))
    te_v = set(
        np.array(order)[
            np.random.default_rng(seed).permutation(len(order))[
                : max(1, len(order) // 3)
            ]
        ]
    )
    return np.array([x in te_v for x in vic])


def _heur(adj, s, v):
    """Miara prawdopodobienstwa krawedzi; detektor w exp. = jej NEGATYW
    (prereg BJ4: nieprawdopodobienstwo krawedzi jako score anomalii)."""
    """CN / Jaccard / Adamic-Adar nadawcy s wobec ofiary v w grafie adj."""
    ns, nv = adj.get(s, set()), adj.get(v, set())
    common = ns & nv
    cn = len(common)
    jac = cn / len(ns | nv) if (ns | nv) else 0.0
    aa = 0.0
    for u in common:
        d = len(adj.get(u, set()))
        aa += 1.0 / np.log(d) if d > 1 else 1.0
    return cn, jac, aa


def _fit_scores(X, y, tr):
    clf = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=200, verbose=-1).fit(
        X[tr], y[tr]
    )
    return clf.predict_proba(X[~tr])[:, 1]


def _lr_scores(X, y, tr):
    # BJ4 prereg: NaN bitu rytmu -> stala 0.5 (kod "nieznany"; bez dopasowania)
    X = np.array(X, dtype=float, copy=True)
    X = np.where(np.isnan(X), 0.5, X)
    clf = LogisticRegression(max_iter=1000).fit(X[tr], y[tr])
    return clf.predict_proba(X[~tr])[:, 1]


def metrics(y, s):
    return {
        "auc": roc_auc_score(y, s) if 0 < y.sum() < len(y) else float("nan"),
        "s05": sens_at(y, s, FPRS[0]),
        "s1": sens_at(y, s, FPRS[1]),
        "s5": sens_at(y, s, FPRS[2]),
        "pauc5": pauc(y, s),
        "alarms1k": alarms_per_1000(y, s, FPRS[1]),
    }


# ---------------------------------------------------------------- mix: ablation
def run_ablation(perseed, errors):
    from exp_extended import SEEDS as _S  # noqa: F401  (spojnosc importu)

    rows_acc = {}
    for seed in SEEDS:
        adj, names, rows, twins = _prepare(seed, 0.5, 0.0, real=True)
        rhythm = _in_rhythm_stream(rows, hist_rows(twins, seed))
        y = np.array([r[2] for r in rows])
        vic = [r[1] for r in rows]
        te = _split(vic, seed)
        tr = ~te
        union = {}
        for L in names:
            for t, nb in adj[L].items():
                union.setdefault(t, set()).update(nb)
        contact = adj["contact"]

        def feats(subset, temporal):
            X = []
            for i, (s, v, _l, _a, b, fab, _ab) in enumerate(rows):
                per = [
                    1.0 if (s in adj[L].get(v, set()) or L == fab) else 0.0
                    for L in subset
                ]
                f = per + [sum(per)]
                if temporal:
                    f.append(float(rhythm[i]))
                X.append(f)
            return np.array(X, np.float32)

        models = {
            "known_sender (contacts bit)": feats(["contact"], False),
            "in_rhythm (tc bit)": feats([], True),
            "known_sender + in_rhythm": feats(["contact"], True),
            "multiplex bez tc": feats(names, False),
            "multiplex + tc (pelny)": feats(names, True),
        }
        scores = {k: _fit_scores(X, y, tr) for k, X in models.items()}
        # B2: LR na cechach pelnego modelu; heurystyki na kontaktach i unii
        scores["LR (pelne cechy)"] = _lr_scores(models["multiplex + tc (pelny)"], y, tr)
        heur = np.array([_heur(contact, r[0], r[1]) for r in rows], dtype=float)
        uheur = np.array([_heur(union, r[0], r[1]) for r in rows], dtype=float)
        for j, nm in enumerate(("CN contacts", "Jaccard contacts", "AA contacts")):
            scores[nm] = -heur[:, j][~tr]
        for j, nm in enumerate(("CN union", "Jaccard union", "AA union")):
            scores[nm] = -uheur[:, j][~tr]
        yte = y[~tr]
        for k, s in scores.items():
            perseed.setdefault(("ablation", k), {"mix": "ablation"})
            for mk, mv in metrics(yte, s).items():
                perseed[("ablation", k)].setdefault(mk, []).append(mv)
        # B3: rozklad bledow detektora glownego przy FPR 1%
        stypes = np.array([r[3] for r in rows])[te]
        bits = np.array(rhythm)[te]
        errors.extend(
            _error_rows(
                "ablation", seed, yte, scores["multiplex + tc (pelny)"], stypes, bits
            )
        )
        print(f"  [abl] seed {seed} done", flush=True)


# ------------------------------------------------------------------ mix: default
def run_default(perseed, errors):
    base = build_layers()
    contact_nbr = None
    for seed in SEEDS:
        layers = {"contact": base["contact"], **{L: base[L] for L in REAL_OSINT}}
        adj = _adj(layers)
        names = list(layers)
        contact_nbr = adj["contact"]
        osint_union = {}
        for L in names[1:]:
            for t, nb in adj[L].items():
                osint_union.setdefault(t, set()).update(nb)
        twins = sorted(
            set(contact_nbr) | set(osint_union) | {r["twin_id"] for r in _self_rows()}
        )
        rows = _events(twins, contact_nbr, osint_union, names[1:], seed, 0.0)
        rows = [(s, v, y_, st_, None, b_, ab_) for s, v, y_, st_, _f, b_, ab_ in rows]
        y = np.array([r[2] for r in rows])
        vic = [r[1] for r in rows]
        te = _split(vic, seed)
        tr = ~te
        hist = hist_rows(twins, seed)
        Xc, Xm, Xme, Xmo = _mpx_features(rows, adj, names, lambda v: v, seed, hist)
        union = {}
        for L in names:
            for t, nb in adj[L].items():
                union.setdefault(t, set()).update(nb)

        def fit(X):
            return _fit_scores(X, y, tr)

        scores = {
            "contact_only": fit(Xc),
            "multiplex": fit(Xm),
            "multiplex_est": fit(Xme),
            "multiplex_orc": fit(Xmo),
        }
        scores["LR (pelne cechy)"] = _lr_scores(Xme, y, tr)
        heur = np.array([_heur(contact_nbr, r[0], r[1]) for r in rows], dtype=float)
        uheur = np.array([_heur(union, r[0], r[1]) for r in rows], dtype=float)
        for j, nm in enumerate(("CN contacts", "Jaccard contacts", "AA contacts")):
            scores[nm] = -heur[:, j][~tr]
        for j, nm in enumerate(("CN union", "Jaccard union", "AA union")):
            scores[nm] = -uheur[:, j][~tr]
        yte = y[~tr]
        for k, s in scores.items():
            perseed.setdefault(("default", k), {"mix": "default"})
            for mk, mv in metrics(yte, s).items():
                perseed[("default", k)].setdefault(mk, []).append(mv)
        stypes = np.array([r[3] for r in rows])[te]
        bits = np.array(Xme[te][:, -1])
        errors.extend(
            _error_rows("default", seed, yte, scores["multiplex_est"], stypes, bits)
        )
        print(f"  [def] seed {seed} done", flush=True)


def _error_rows(mix, seed, yte, s, stypes, rhythm_bits):
    """BJ4/B3: chybione ataki (FN) i FP przy progu FPR 1% — dokladnie
    ceil(1% benign) zdarzen o najwyzszych wynikach (remisy rozwiazywane
    deterministycznie po randze, konwencja 'expected budget' jak w pracy)."""
    n_ben = int((yte == 0).sum())
    k = max(1, int(np.ceil(0.01 * n_ben)))
    order = np.lexsort((np.arange(len(s)), -np.asarray(s)))  # score desc, stab.
    flagged = np.zeros(len(s), bool)
    flagged[order[:k]] = True
    out = []
    for cat in np.unique(stypes):
        m = stypes == cat
        npos, nneg = int((yte[m] == 1).sum()), int((yte[m] == 0).sum())
        miss = int(((yte[m] == 1) & ~flagged[m]).sum())
        fp = int(((yte[m] == 0) & flagged[m]).sum())
        out.append([mix, seed, str(cat), npos, nneg, miss, fp])
    atk = (yte == 1) & ~flagged
    for st in np.unique(stypes[atk]):
        mm = atk & (stypes == st)
        on = int((rhythm_bits[mm] == 1.0).sum())
        out.append([mix, seed, f"miss_rhythm:{st}", int(mm.sum()), 0, int(mm.sum()), on])
    return out


def main():
    perseed = {}
    errors = []
    print("=== mix: ablation (Tab. 3) ===")
    run_ablation(perseed, errors)
    print("=== mix: default (Tab. 2) ===")
    run_default(perseed, errors)

    out = RESULTS / "exp_baselines.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["mix", "model", "auc", "s05", "s1", "s5", "pauc5", "alarms1k", "n_seeds"]
        )
        for (mx, mdl), d in sorted(perseed.items()):
            w.writerow(
                [d["mix"], mdl]
                + [
                    round(float(np.mean(d[m])), 4)
                    for m in ("auc", "s05", "s1", "s5", "pauc5", "alarms1k")
                ]
                + [len(d["auc"])]
            )
    out_ps = RESULTS / "exp_baselines_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["mix", "model", "seed", "auc", "s05", "s1", "s5", "pauc5", "alarms1k"]
        )
        for (mx, mdl), d in sorted(perseed.items()):
            for i in range(len(d["auc"])):
                w.writerow(
                    [d["mix"], mdl, i]
                    + [
                        round(float(d[m][i]), 4)
                        for m in ("auc", "s05", "s1", "s5", "pauc5", "alarms1k")
                    ]
                )
    out_err = RESULTS / "exp_errors.csv"
    with out_err.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["mix", "seed", "category", "n_pos", "n_neg", "missed", "fp_or_onrhythm"]
        )
        w.writerows(errors)
    print(f"[baselines] -> {out} + {out_ps} + {out_err}")


if __name__ == "__main__":
    main()
