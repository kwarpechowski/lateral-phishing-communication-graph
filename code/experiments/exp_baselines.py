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


def calibrate(scores, budget_per1000):
    """BJ5: prog o ulamkowym budzecie, wariant OCZEKIWANY — identyczna funkcja
    jak analysis/a_incident.py (Sec. 5.4). Zwraca (v, p): score > v odpala
    pewnie, score == v z prawdopodobienstwem p. E[#alarmow] = budzet dokladnie."""
    s = np.sort(np.asarray(scores, dtype=float))[::-1]
    if len(s) == 0:
        return float("inf"), 0.0
    k = budget_per1000 / 1000.0 * len(s)
    expected = 0.0
    for v in np.unique(s)[::-1]:
        n_v = int((s == v).sum())
        if expected + n_v <= k + 1e-12:
            expected += n_v
            continue
        p = (k - expected) / n_v
        return float(v), min(1.0, max(0.0, p))
    return float(s[-1]), 1.0


def sens_at(y, s, fpr_t):
    """BJ5: oczekiwana czulosc przy budzecie FPR (remisy ulamkowo, jak w pracy)."""
    y, s = np.asarray(y, dtype=float), np.asarray(s, dtype=float)
    ben, atk = s[y == 0], s[y == 1]
    if len(ben) == 0 or len(atk) == 0:
        return 0.0
    thr, p = calibrate(ben, fpr_t * 1000.0)
    return float(((atk > thr) + p * (atk == thr)).mean())


def pauc(y, s, fpr_t=0.05):
    y, s = np.asarray(y), np.asarray(s)
    if y.sum() == 0 or (y == 0).sum() == 0:
        return 0.0
    fpr, tpr, _ = roc_curve(y, s)
    # Recenzja artykulow A-C (19.12): poprzednia wersja zwracala 0.0, gdy
    # pierwszy niezerowy punkt ROC lezal powyzej fpr_t (blok remisow
    # przekraczajacy budzet) — zerowala pAUC detektorow z remisami, sprzecznie
    # z konwencja oczekiwanego budzetu. Odcinek ROC przez blok remisow jest
    # dokladnie ulamkowym rozstrzygnieciem remisow, wiec calkujemy go wprost.
    m = fpr <= fpr_t
    # normalizowana czesciowa AUC = srednia czulosc na FPR w [0, fpr_t];
    # szansa (detektor bez sygnalu) = fpr_t / 2 (0.025 dla fpr_t = 0.05)
    x = np.append(fpr[m], fpr_t)
    yy = np.append(tpr[m], np.interp(fpr_t, fpr, tpr))
    return float(np.trapezoid(yy, x) / fpr_t)


def tie_diag(y, s, fpr_t=0.01):
    """BJ5: diagnostyka remisow przy progu FPR 1% (na wynikach legalnych):
    liczba legalnych w bloku remisowym na progu, prawdopodobienstwo p, oraz
    udzial legalnych w NAJWYZSZYM bloku remisowym (topowa wartosc wyniku,
    ktora dzieli >= 2 zdarzen legalnych)."""
    y, s = np.asarray(y, dtype=float), np.asarray(s, dtype=float)
    ben = s[y == 0]
    if len(ben) == 0:
        return {"n_tie": 0, "p_tie": 0.0, "tie_share": 0.0, "top_share": 0.0}
    thr, p = calibrate(ben, fpr_t * 1000.0)
    n_tie = int((ben == thr).sum())
    top_share = 0.0
    for v in np.unique(ben)[::-1]:
        n_v = int((ben == v).sum())
        if n_v >= 2:
            top_share = n_v / len(ben)
            break
    return {
        "n_tie": n_tie,
        "p_tie": round(p, 4),
        "tie_share": n_tie / len(ben),
        "top_share": top_share,
    }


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
    # BJ5: alarms/1k usuniete — przy konwencji oczekiwanej budzetu to zawsze
    # dokladnie FPR x 1000 (E[#alarmow] = budzet z konstrukcji kalibracji)
    return {
        "auc": roc_auc_score(y, s) if 0 < y.sum() < len(y) else float("nan"),
        "s05": sens_at(y, s, FPRS[0]),
        "s1": sens_at(y, s, FPRS[1]),
        "s5": sens_at(y, s, FPRS[2]),
        "pauc5": pauc(y, s),
    }


# ---------------------------------------------------------------- mix: ablation
def run_ablation(perseed, errors, ties):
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
            perseed[("ablation", k)].setdefault("ties", []).append(tie_diag(yte, s))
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
def run_default(perseed, errors, ties):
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
            perseed[("default", k)].setdefault("ties", []).append(tie_diag(yte, s))
        stypes = np.array([r[3] for r in rows])[te]
        bits = np.array(Xme[te][:, -1])
        errors.extend(
            _error_rows("default", seed, yte, scores["multiplex_est"], stypes, bits)
        )
        print(f"  [def] seed {seed} done", flush=True)


def _error_rows(mix, seed, yte, s, stypes, rhythm_bits):
    """BJ5: chybione ataki i FP przy PRAWDZIWYM FPR 1% — konwencja oczekiwana
    (progi na wynikach legalnych, remisy ulamkowo, jak calibrate w a_incident).
    Kazda kategoria dostaje OCZEKIWANE chybienia i OCZEKIWANE alarmy;
    zrealizowany FPR = E[FP]/n_benign (dokladnie budzet, raportowane w wierszu).
    Dodatkowo: oczekiwane chybienia zgodne z rytmem, OSOBNO per kanal."""
    yte, s = np.asarray(yte, dtype=float), np.asarray(s, dtype=float)
    ben, atk = s[yte == 0], s[yte == 1]
    thr, p = calibrate(ben, 10.0)  # FPR 1% = 10/1000
    alarm = (s > thr) + p * (s == thr)  # prawdopodobienstwo odpalenia zdarzenia
    out = []
    for cat in np.unique(stypes):
        m = stypes == cat
        npos = int((yte[m] == 1).sum())
        nneg = int((yte[m] == 0).sum())
        e_miss = float(((yte[m] == 1) * (1.0 - alarm[m])).sum())
        e_fp = float(((yte[m] == 0) * alarm[m]).sum())
        out.append([mix, seed, str(cat), npos, nneg, round(e_miss, 4), round(e_fp, 4)])
    # zgodne z rytmem wsrod OCZEKIWANYCH chybien, osobno per kanal ataku
    for st in np.unique(stypes[yte == 1]):
        m = (stypes == st) & (yte == 1)
        e_miss = float((1.0 - alarm[m]).sum())
        e_on = float(((1.0 - alarm[m]) * (rhythm_bits[m] == 1.0)).sum())
        out.append(
            [
                mix,
                seed,
                f"miss_rhythm:{st}",
                round(e_miss, 4),
                0,
                round(e_miss, 4),
                round(e_on, 4),
            ]
        )
    # BJ6: oczekiwana czulosc per kanal ataku przy FPR 5% (ta sama konwencja;
    # n_pos = liczba atakow kanalu, kolumna missed = E[detekcje] kanalu)
    thr5, p5 = calibrate(ben, 50.0)
    alarm5 = (s > thr5) + p5 * (s == thr5)
    for st in np.unique(stypes[yte == 1]):
        m = (stypes == st) & (yte == 1)
        det = float(alarm5[m].sum())
        out.append([mix, seed, f"sens5:{st}", int(m.sum()), 0, round(det, 4), 0])
    # zrealizowany FPR (oczekiwany) — dokladnie budzet z konstrukcji
    out.append(
        [
            mix,
            seed,
            "realized_fpr",
            0,
            len(ben),
            0,
            round(float(alarm[yte == 0].sum()), 4),
        ]
    )
    return out


def main():
    perseed = {}
    errors = []
    ties = {}
    print("=== mix: ablation (Tab. 3) ===")
    run_ablation(perseed, errors, ties)
    print("=== mix: default (Tab. 2) ===")
    run_default(perseed, errors, ties)
    for (mx, mdl), d in perseed.items():
        for i, td in enumerate(d.get("ties", [])):
            ties.setdefault((d["mix"], mdl), []).append(td)
    out_ties = RESULTS / "exp_ties.csv"
    with out_ties.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mix", "model", "seed", "n_tie", "p_tie", "tie_share", "top_share"])
        for (mx, mdl), rows in sorted(ties.items()):
            for i, td in enumerate(rows):
                w.writerow(
                    [
                        mx,
                        mdl,
                        i,
                        td["n_tie"],
                        td["p_tie"],
                        round(td["tie_share"], 4),
                        round(td["top_share"], 4),
                    ]
                )
    print(f"[baselines] ties -> {out_ties}")

    out = RESULTS / "exp_baselines.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mix", "model", "auc", "s05", "s1", "s5", "pauc5", "n_seeds"])
        for (mx, mdl), d in sorted(perseed.items()):
            w.writerow(
                [d["mix"], mdl]
                + [
                    round(float(np.mean(d[m])), 4)
                    for m in ("auc", "s05", "s1", "s5", "pauc5")
                ]
                + [len(d["auc"])]
            )
    out_ps = RESULTS / "exp_baselines_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mix", "model", "seed", "auc", "s05", "s1", "s5", "pauc5"])
        for (mx, mdl), d in sorted(perseed.items()):
            for i in range(len(d["auc"])):
                w.writerow(
                    [d["mix"], mdl, i]
                    + [
                        round(float(d[m][i]), 4)
                        for m in ("auc", "s05", "s1", "s5", "pauc5")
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
