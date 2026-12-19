# -*- coding: utf-8 -*-
"""BJ2: tabele suplementu B-Journal -> B-Journal/tables/supp_*.tex
- supp_loo.tex       : leave-one-out wszystkich warstw z CI (M4)
- supp_drift.tex     : dryf rytmu p x d (M7)
- supp_noiseN.tex    : off-hours + N sweep z CI (M8)
- supp_oracle.tex    : kontrole wyroczni (by-threat, selekcja) (M3/M5-era)
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parents[1]
RESULTS = CODE / "results"
OUT = CODE.parent / "B-Journal" / "tables"


def boot(vals, seed=0, n=5000):
    rng = np.random.default_rng(seed)
    v = np.asarray(vals, float)
    b = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return float(v.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def loo():
    rows = list(
        csv.DictReader(
            open(RESULTS / "exp_layer_selection_loo_ci.csv", encoding="utf-8")
        )
    )
    PL = {
        "contact": "contacts",
        "osint_conference": "OSINT: conferences",
        "osint_certification": "OSINT: certificates",
        "osint_skill": "OSINT: skills",
        "osint_routine": "OSINT: routine",
        "osint_event": "OSINT: events",
        "osint_pretext": "OSINT: pretexts",
        "osint_platform": "OSINT: platforms",
        "interest_sim": "OSINT: interests",
        "org_hierarchy": "hierarchy",
        "shared_domain": "domain",
        "temporal_coactivity": "temporal co-activity",
        "TEMPORAL": "\\textbf{temporal feature ($tc$)}",
    }
    lines = []
    for r in rows:
        if r["layer"] == "full":
            lines.append(
                f"\\midrule\nFull model (all layers) & \\multicolumn{{3}}{{c}}{{AUC $={float(r['drop_mean']):.3f}$ ({r['n_seeds']} seeds)}} \\\\"
            )
            continue
        m, lo, hi = float(r["drop_mean"]), float(r["ci_lo"]), float(r["ci_hi"])
        flag = "" if lo > 0 or hi < 0 else "$^{\\mathrm{n.s.}}$"
        lines.append(
            f"{PL.get(r['layer'], r['layer'])} & ${m:+.3f}$ & $[{lo:+.3f}, {hi:+.3f}]$ & {r['n_seeds']}{flag} \\\\"
        )
    (OUT / "supp_loo.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok supp_loo.tex")


def drift():
    rows = list(
        csv.DictReader(open(RESULTS / "exp_rhythm_drift_agg.csv", encoding="utf-8"))
    )
    lines = []
    for r in rows:
        lines.append(
            f"${float(r['p']):.2f}$ & ${r['d']}$ & "
            f"${float(r['in_rhythm_auc']):.3f}$ $[{float(r['ir_ci_lo']):.3f}, {float(r['ir_ci_hi']):.3f}]$ & "
            f"${float(r['full_auc']):.3f}$ $[{float(r['full_ci_lo']):.3f}, {float(r['full_ci_hi']):.3f}]$ \\\\"
        )
    (OUT / "supp_drift.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok supp_drift.tex")


def noise_n():
    rows = list(
        csv.DictReader(open(RESULTS / "exp_sensitivity_perseed.csv", encoding="utf-8"))
    )
    # BJ3-fix: klucz po (off_hours, mimic, n) — poprzednie kluczowanie zrzucalo
    # wiersze bazowe (n puste) i wiersze N=150 do jednego worka i produkowalo
    # wiersze 'nan' w supp_noise/supp_n.
    noise = defaultdict(dict)  # off_hours -> seed -> row (mimic=0.25, N=150)
    nsweep = defaultdict(dict)  # n -> seed -> row (off_hours=0.15, mimic=0.25)
    for r in rows:
        if r["n"] in ("None", "", None):
            if r["mimic"] == "0.25":
                noise[r["off_hours"]][r["seed"]] = r
        elif r["off_hours"] == "0.15" and r["mimic"] == "0.25":
            nsweep[r["n"]][r["seed"]] = r
    lines = []
    # noise sweep (mimic=0.25, N=150)
    for oh in ("0.0", "0.05", "0.15", "0.25", "0.4"):
        d = noise[oh]
        if not d:
            raise SystemExit(f"supp_noise: brak danych perseed dla off_hours={oh}")
        fu = [float(d[s]["full_auc"]) for s in d]
        fr = [float(d[s]["full_r1"]) for s in d]
        mf, lf, hf = boot(fu)
        mr, lr, hr = boot(fr)
        lines.append(
            f"${oh}$ & ${mf:.3f}$ $[{lf:.3f}, {hf:.3f}]$ & ${mr:.3f}$ $[{lr:.3f}, {hr:.3f}]$ \\\\"
        )
    (OUT / "supp_noise.tex").write_text("\n".join(lines), encoding="utf-8")
    lines = []
    for n in ("40", "80", "120", "150"):
        d = nsweep[n]
        if not d:
            raise SystemExit(f"supp_n: brak danych perseed dla N={n}")
        fu = [float(d[s]["full_auc"]) for s in d]
        fr = [float(d[s]["full_r1"]) for s in d]
        mf, lf, hf = boot(fu)
        mr, lr, hr = boot(fr)
        lines.append(
            f"${n}$ & ${mf:.3f}$ $[{lf:.3f}, {hf:.3f}]$ & ${mr:.3f}$ $[{lr:.3f}, {hr:.3f}]$ \\\\"
        )
    (OUT / "supp_n.tex").write_text("\n".join(lines), encoding="utf-8")
    # Recenzja artykulow A-C (19.12): przeglad mimikry (off-hours 0.15, N=150)
    # — Tab. 1 artykulu B powolywal sie na niego, ale nie byl stablicowany.
    mim = defaultdict(dict)  # mimic -> seed -> row
    for r in rows:
        if r["n"] in ("None", "", None) and r["off_hours"] == "0.15":
            mim[r["mimic"]][r["seed"]] = r
    lines = []
    for mm in ("0.0", "0.1", "0.25", "0.4", "0.6", "0.8", "1.0"):
        d = mim[mm]
        if not d:
            raise SystemExit(f"supp_mimic: brak danych perseed dla mimic={mm}")
        fu = [float(d[s]["full_auc"]) for s in d]
        fr = [float(d[s]["full_r1"]) for s in d]
        st = [float(d[s]["static_auc"]) for s in d]
        mf, lf, hf = boot(fu)
        mr, lr, hr = boot(fr)
        ms, ls, hs = boot(st)
        lines.append(
            f"${mm}$ & ${mf:.3f}$ $[{lf:.3f}, {hf:.3f}]$ & ${mr:.3f}$ $[{lr:.3f}, {hr:.3f}]$"
            f" & ${ms:.3f}$ \\\\"
        )
    (OUT / "supp_mimic.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok supp_noise.tex + supp_n.tex + supp_mimic.tex")


def oracle():
    lines = []
    rows = list(
        csv.DictReader(open(RESULTS / "exp_oracle_by_threat.csv", encoding="utf-8"))
    )
    by = defaultdict(list)
    for r in rows:
        by[(r["task"], r["config"])].append(float(r["auc"]))
    TASK = {"nowi_nadawcy": "New senders", "przejecia": "Compromises"}
    for (t, c), v in sorted(by.items()):
        m, lo, hi = boot(v)
        cfg = (
            "rhythm only (oracle)"
            if "tylko_czas" in c
            else "multiplex$+$rhythm (oracle)"
        )
        lines.append(
            f"{TASK[t]} & {cfg} & ${m:.3f}$ $[{lo:.3f}, {hi:.3f}]$ & {len(v)} \\\\"
        )
    p = RESULTS / "exp_oracle_selection.csv"
    if p.exists():
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        by2 = defaultdict(list)
        for r in rows:
            by2[r["config"]].append(float(r["auc"]))
        for c in ("temporal_alone", "full", "full_minus_temporal"):
            if c in by2:
                m, lo, hi = boot(by2[c])
                lab = {
                    "temporal_alone": "Temporal feature alone (oracle)",
                    "full": "Full multiplex$+$rhythm (oracle)",
                    "full_minus_temporal": "Full minus temporal (oracle)",
                }[c]
                lines.append(
                    f"Selection & {lab} & ${m:.3f}$ $[{lo:.3f}, {hi:.3f}]$ & {len(by2[c])} \\\\"
                )
    (OUT / "supp_oracle.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok supp_oracle.tex")


if __name__ == "__main__":
    loo()
    drift()
    noise_n()
    oracle()
