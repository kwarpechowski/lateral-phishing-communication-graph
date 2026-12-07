# -*- coding: utf-8 -*-
"""R9-B-E2: audyt off-hours i wiersz 'both' Tab. IV — JEDNA funkcja z jawnymi
parametrami.

Stan przed R9: liczby audytu (exp_enron_leak_audit.py) i wiersze Tab. IV
(exp_enron_temporal_split.py) pochodzily z dwoch niemal identycznych kopii
rozniacych sie ukrytymi wyborami (okno oceny: cala historia vs pozne 40%;
warstwy strukturalne: wczesne 60% w audycie vs full/early w Tab. IV;
MAX_USERS w audycie ustawiany na 40, ale bez efektu — parse_split czyta
wlasne MAX_USERS=60, wiec audyt faktycznie liczyl 60 uzytkownikow).
Tu obie rodziny liczb liczy JEDNA funkcja:

    run_cell(rhythm_window, layer_window, off_rate, eval_window, seed)

  * rhythm_window  "full"|"early"  — rytm (zbior aktywnych kubełkow) z calego
    korpusu nadawcy albo z wczesnych 60% jego historii (bit tc);
  * layer_window   "full"|"early"  — warstwy strukturalne (kontakty,
    wspolodbiorcy) z calego korpusu albo z wczesnych 60%;
  * off_rate       float           — odsetek benign przeniesiony poza rytm
    (events_offhours; mieszanka zdarzen w obu przypadkach ta sama);
  * eval_window    "full"|"late"   — zdarzenia benign/eval z calej historii
    (protokol audytu) albo wylacznie z poznych 40% (protokol Tab. IV);
  * seed           — podzial po nadawcach + determinizm generatora.

Domene (statyczna, tozsamosc) liczona zawsze z calego korpusu. Ataki nigdy
nie biora udzialu w estymacji rytmu ani warstw.

Reprodukowane komorki:
  AUDYT  = rhythm in {full, early} x off in {0,.1,.2,.3}, layer=early, eval=full
            -> results/exp_enron_leak_audit.csv (+ kolumny diagnostyczne)
  TAB IV = leaky    (rhythm full,  layer full,  off 0,     eval late)
           split    (rhythm early, layer early, off 0,     eval late)
           both     (rhythm early, layer early, off 0.175, eval late)
            -> results/exp_enron_temporal_split.csv (+ perseed)

Diagnostyka R9-B-E2 (wyjasnienie stalej czulosci 0.1358 w audycie early):
dla kazdej komorki zapisujemy prog przy FPR<=1%, liczbe benign i atakow
nad progiem oraz (dla seed 0) pelne rozklady scorow do pliku
results/exp_enron_rhythm_audit_diag.json.

Uruchomienie: py -3 experiments/exp_enron_rhythm_audit.py  (z katalogu code/)
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

from exp_enron_events import events_offhours  # noqa: E402
from exp_enron_temporal_split import (  # noqa: E402
    N_BUCKETS,
    SEEDS,
    SPLIT_FRAC,
    parse,
)

FPRS = (0.01, 0.02, 0.05)
OFF_GRID = (0.0, 0.1, 0.2, 0.3)
OFF_BOTH = 0.175  # jak w protokole Tab. IV ("srodek przedzialu 15-20%")


def _recall_at_fpr(y, s, t):
    """BJ5: czulosc w konwencji oczekiwanej (remisy ulamkowo, prog na wynikach
    legalnych — jak calibrate w analysis/a_incident.py); zwraca (recall, prog)."""
    y, s = np.asarray(y, dtype=float), np.asarray(s, dtype=float)
    ben, atk = s[y == 0], s[y == 1]
    if len(ben) == 0 or len(atk) == 0:
        return 0.0, float("nan")
    sv = np.sort(ben)[::-1]
    k = t * 1000.0 / 1000.0 * len(sv)
    expected = 0.0
    thr, p = float(sv[-1]), 1.0
    for v in np.unique(sv)[::-1]:
        n_v = int((sv == v).sum())
        if expected + n_v <= k + 1e-12:
            expected += n_v
            continue
        thr, p = float(v), min(1.0, max(0.0, (k - expected) / n_v))
        break
    recall = float(((atk > thr) + p * (atk == thr)).mean())
    return recall, thr


def roc_curve_points(y, s):
    from sklearn.metrics import roc_curve

    fpr, tpr, thr = roc_curve(y, s)
    return fpr, tpr, thr


def run_cell(
    rhythm_window,
    layer_window,
    off_rate,
    eval_window,
    seed,
    data=None,
    diag=None,
):
    """Jedna funkcja audytu/Tab. IV. Zwraca metryki {temporal_*, full_*} dla
    jednego ziarna + diagnostyke progu FPR 1%."""
    if data is None:
        raise ValueError("data context required")
    (
        sent,
        eval_msgs,
        active_full,
        active_early,
        contact,
        corecip,
        domain,
        contact_early,
        corecip_early,
    ) = data
    act = active_full if rhythm_window == "full" else active_early
    cl = contact if layer_window == "full" else contact_early
    cc = corecip if layer_window == "full" else corecip_early
    if eval_window == "full":
        msgs = {s: [(r, b) for r, b, _e in v] for s, v in sent.items()}
    else:  # "late"
        msgs = {s: [(r, b) for r, b, _e in v] for s, v in eval_msgs.items()}
    rows = events_offhours(msgs, act, contact, seed, off_rate, N_BUCKETS)
    y = np.array([r[2] for r in rows])
    snd = [r[0] for r in rows]
    order = sorted(set(snd))
    te_s = set(
        np.array(order)[
            np.random.default_rng(seed).permutation(len(order))[
                : max(1, len(order) // 3)
            ]
        ]
    )
    te = np.array([x in te_s for x in snd])
    tr = ~te
    # temporal layer = sam bit tc (czulo binarna); full = c, cc, dm, tc, c+cc+dm
    Xt = np.array(
        [[1.0 if b in act.get(s, set()) else 0.0] for s, _v, _l, b in rows],
        np.float32,
    )
    Xf = []
    for s, v, _l, b in rows:
        c = 1.0 if (v in cl.get(s, set()) or s in cl.get(v, set())) else 0.0
        ccr = 1.0 if v in cc.get(s, set()) else 0.0
        dm = 1.0 if domain.get(s) and domain.get(s) == domain.get(v) else 0.0
        tc = 1.0 if b in act.get(s, set()) else 0.0
        Xf.append([c, ccr, dm, tc, c + ccr + dm])
    Xf = np.array(Xf, np.float32)
    out = {}
    for tag, X in (("temporal", Xt), ("full", Xf)):
        clf = LGBMClassifier(
            n_jobs=1, random_state=42, n_estimators=150, verbose=-1
        ).fit(X[tr], y[tr])
        sc = clf.predict_proba(X[te])[:, 1]
        yte = y[te]
        out[f"{tag}_auc"] = roc_auc_score(yte, sc)
        for t in FPRS:
            out[f"{tag}_r{int(t * 100)}"] = _recall_at_fpr(yte, sc, t)[0]
        # diagnostyka progu FPR 1%
        fpr, tpr, thr = roc_curve_points(yte, sc)
        m = fpr <= 0.01
        k = int(np.argmax(np.where(m, tpr, -1.0))) if m.any() else -1
        thr1 = float(thr[k]) if k >= 0 else float("nan")
        n_ben_ab = int(((yte == 0) & (sc >= thr1)).sum()) if k >= 0 else -1
        n_att_ab = int(((yte == 1) & (sc >= thr1)).sum()) if k >= 0 else -1
        out[f"{tag}_thr_fpr1"] = thr1
        out[f"{tag}_n_ben_above"] = n_ben_ab
        out[f"{tag}_n_att_above"] = n_att_ab
        if diag is not None:
            diag.setdefault(f"{tag}_score_seed0", []).append(
                {
                    "scores": [round(float(v), 5) for v in sc[:2000]],
                    "y": [int(v) for v in yte[:2000]],
                }
            )
    return out


def main():
    print("[rhythm-audit] parsowanie Enrona (chronologicznie)...", flush=True)
    data = parse()
    (
        sent,
        eval_msgs,
        active_full,
        active_early,
        contact,
        corecip,
        domain,
        contact_early,
        corecip_early,
    ) = data
    print(f"[rhythm-audit] nadawcow={len(sent)} (SPLIT_FRAC={SPLIT_FRAC})", flush=True)

    # ---------- AUDYT: layer=early, eval=full, sweep off ----------
    audit_rows = []
    for rhythm_window in ("full", "early"):
        for off in OFF_GRID:
            acc = defaultdict(lambda: defaultdict(list))
            for seed in SEEDS:
                diag = {} if seed == 0 else None
                r = run_cell(
                    rhythm_window, "early", off, "full", seed, data=data, diag=diag
                )
                for k, v in r.items():
                    acc[rhythm_window][k].append(v)
                if diag is not None:
                    _dump_diag("audit", rhythm_window, "early", off, "full", diag)
            m = {k: float(np.mean(v)) for k, v in acc[rhythm_window].items()}
            audit_rows.append([rhythm_window, off, m])
            print(
                f"  [audit rytm:{rhythm_window}] off={off:.0%}: "
                f"tc auc={m['temporal_auc']:.3f} r1={m['temporal_r1']:.3f} | "
                f"full auc={m['full_auc']:.3f} r1={m['full_r1']:.3f} "
                f"(thr={m['full_thr_fpr1']:.4f}, ben>thr={m['full_n_ben_above']:.0f}, "
                f"att>thr={m['full_n_att_above']:.0f})",
                flush=True,
            )
    out = RESULTS / "exp_enron_leak_audit.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "rhythm",
                "off_hours_rate",
                "model",
                "auc",
                "recall_fpr1",
                "thr_fpr1",
                "n_ben_above",
                "n_att_above",
            ]
        )
        for rhythm_window, off, m in audit_rows:
            for tag in ("tc_only", "full"):
                pref = "temporal" if tag == "tc_only" else "full"
                w.writerow(
                    [
                        rhythm_window,
                        off,
                        tag,
                        round(m[f"{pref}_auc"], 4),
                        round(m[f"{pref}_r1"], 4),
                        round(m[f"{pref}_thr_fpr1"], 5),
                        round(float(np.mean(m[f"{pref}_n_ben_above"])), 1),
                        round(float(np.mean(m[f"{pref}_n_att_above"])), 1),
                    ]
                )
    print(f"[rhythm-audit] audyt -> {out}", flush=True)

    # ---------- AUDYT na POZNYM oknie (R9-B-E2, recenzja 26.11) ----------
    # Audyt na oknie "full" ocenial takze te dane, na ktorych estymowano rytm
    # i warstwy (wczesne 60% historii). Wersja "late" ocenia wylacznie na
    # poznych 40% — zgodnie z protokolem Tab. IV. Zapis: *_late.csv (ta sama
    # schemat); wiersze "full" pozostaja w glownym pliku jako pokaz pulapki.
    audit_late_rows = []
    for rhythm_window in ("full", "early"):
        for off in OFF_GRID:
            acc = defaultdict(lambda: defaultdict(list))
            for seed in SEEDS:
                r = run_cell(rhythm_window, "early", off, "late", seed, data=data)
                for k, v in r.items():
                    acc[rhythm_window][k].append(v)
            m = {k: float(np.mean(v)) for k, v in acc[rhythm_window].items()}
            audit_late_rows.append([rhythm_window, off, m])
            print(
                f"  [audit-LATE rytm:{rhythm_window}] off={off:.0%}: "
                f"tc auc={m['temporal_auc']:.3f} r1={m['temporal_r1']:.3f} | "
                f"full auc={m['full_auc']:.3f} r1={m['full_r1']:.3f}",
                flush=True,
            )
    out_late = RESULTS / "exp_enron_leak_audit_late.csv"
    with out_late.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "rhythm",
                "off_hours_rate",
                "model",
                "auc",
                "recall_fpr1",
                "thr_fpr1",
                "n_ben_above",
                "n_att_above",
            ]
        )
        for rhythm_window, off, m in audit_late_rows:
            for tag in ("tc_only", "full"):
                pref = "temporal" if tag == "tc_only" else "full"
                w.writerow(
                    [
                        rhythm_window,
                        off,
                        tag,
                        round(m[f"{pref}_auc"], 4),
                        round(m[f"{pref}_r1"], 4),
                        round(m[f"{pref}_thr_fpr1"], 5),
                        round(float(np.mean(m[f"{pref}_n_ben_above"])), 1),
                        round(float(np.mean(m[f"{pref}_n_att_above"])), 1),
                    ]
                )
    print(f"[rhythm-audit] audyt (late) -> {out_late}", flush=True)

    # ---------- TAB. IV: eval=late, trzy wiersze ----------
    cells = [
        ("leaky", "full", "full", 0.0),
        ("split", "early", "early", 0.0),
        ("split_oh", "early", "early", OFF_BOTH),
    ]
    acc = defaultdict(lambda: defaultdict(list))
    perseed = []
    for mode, rw, lw, off in cells:
        for seed in SEEDS:
            diag = {} if seed == 0 else None
            r = run_cell(rw, lw, off, "late", seed, data=data, diag=diag)
            for k, v in r.items():
                acc[mode][k].append(v)
                perseed.append([mode, seed, k, round(float(v), 4)])
            if diag is not None:
                _dump_diag("tabiv", mode, rw, off, "late", diag)
        m = {k: float(np.mean(v)) for k, v in acc[mode].items()}
        print(
            f"  [{mode:9s}] temporal AUC={m['temporal_auc']:.3f} R@1%={m['temporal_r1']:.3f} | "
            f"full AUC={m['full_auc']:.3f} R@1%={m['full_r1']:.3f}",
            flush=True,
        )
    out = RESULTS / "exp_enron_temporal_split.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "metric", "mean", "n_seeds"])
        for mode, _rw, _lw, _off in cells:
            for k, v in acc[mode].items():
                w.writerow([mode, k, round(float(np.mean(v)), 4), len(v)])
    out_ps = RESULTS / "exp_enron_temporal_split_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "seed", "metric", "value"])
        w.writerows(perseed)
    print(f"[rhythm-audit] Tab.IV -> {out} (+perseed)", flush=True)


def _dump_diag(family, a, b, off, w, diag):
    p = RESULTS / "exp_enron_rhythm_audit_diag.json"
    d = {}
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = {}
    key = f"{family}|{a}|{b}|off={off}|{w}"
    d[key] = diag
    p.write_text(json.dumps(d), encoding="utf-8")


if __name__ == "__main__":
    main()
