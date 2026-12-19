# -*- coding: utf-8 -*-
"""R4-A4: generator tabel LaTeX bezposrednio z CSV (rozbudowa A6 z rundy 3).

Cel: nikt nie przepisuje liczb recznie. Skrypt czyta results/*.csv (srednie)
i results/ci/*_ci.csv (bootstrap CI z analysis/boot_ci.py) i emituje ciala
tabular do code/gen_tables/*.tex.

Format CI (R4-A4):
  * tabele w glownym tekście (Tab. 3, 4, 5, 6 A): srednia +/- polowa szerokosci
    przedzialu 95% na kolumnie AUC,
  * tabele w suplemencie (S2 sweep, S4 label noise): pelny przedzial [lo; hi].

Uruchomienie: python analysis/gen_tables.py  (po fali eksperymentow + boot_ci.py)
Wyjscie: code/gen_tables/*.tex — artykuly robia \csname @@input\endcsname{...}
"""

from __future__ import annotations

import csv
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
RESULTS = CODE / "results"
OUT = CODE / "gen_tables"
OUT.mkdir(exist_ok=True)

LABELS = {
    "tab_1hop": "1-hop (tabular)",
    "gnn_static": "Static GNN",
    "tab_ctx": "Hand-crafted context (tab.)",
    "compa": "Volumetric (COMPA)",
    "gnn_temporal": "Temporal GNN",
    "gnn_temporal_shuf": "Temporal (time shuffled)",
    "reczny-kontekst": "manual",
    "hopper": "path",
    "hopper-bez-precursor": "path (no precursor)",
    "temporalny-GNN": "temp.",
    "COMPA": "COMPA",
    "rhythm_only": "rhythm-only",
    "tgn_pyg": "Library TGN (PyG, 3 seeds)",
    "gnn_gru": "TGN-lite (GRU)",
    "gnn_attn": "TGAT-lite (attn)",
    # R9-A-E1: jawne kontrole z rytmem z wyroczni
    "tab_1hop_oracle": "1-hop (oracle rhythm control)",
    "gnn_static_oracle": "Static GNN (oracle rhythm control)",
    "tab_ctx_oracle": "Hand-crafted context (oracle rhythm control)",
    "gnn_temporal_oracle": "Temporal GNN (oracle rhythm control)",
    "rhythm_only_oracle": "rhythm-only (oracle)",
    # R11-A4: nowe wiersze
    "time_only": "bucket number only (control)",
    "tab_1hop_norhythm": "1-hop (no rhythm bit)",
    "tab_ctx_norhythm": "Hand-crafted context (no rhythm bit)",
    "gnn_temporal_norhythm": "Temporal GNN (no rhythm bit)",
    "reczny-kontekst-oracle": "manual (oracle rhythm control)",
    "temporalny-GNN-oracle": "temp.\\ (oracle rhythm control)",
}


def _load(name):
    with (RESULTS / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f.open if False else f))


def _fmt(v, bold=False):
    try:
        x = f"${float(v):.2f}$"
    except (TypeError, ValueError):
        x = str(v)
    return f"\\textbf{{{x}}}" if bold else x


def _ci(name, keycols, metric="auc"):
    """Wczytaj results/ci/<name>_ci.csv -> dict {tuple(keycols): (mean, lo, hi)}."""
    p = RESULTS / "ci" / (name + "_ci.csv")
    if not p.exists():
        return {}
    out = {}
    with p.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("metric") != metric:
                continue
            try:
                out[tuple(str(r[c]) for c in keycols)] = (
                    float(r["mean"]),
                    float(r["ci_lo"]),
                    float(r["ci_hi"]),
                )
            except (KeyError, TypeError, ValueError):
                continue
    return out


def _fmt_pm(ci3, bold=False):
    """Glowny tekst: srednia +/- polowa szerokosci CI95."""
    if ci3 is None:
        return "--"
    mean, lo, hi = ci3
    hw = (hi - lo) / 2.0
    x = f"${mean:.2f}{{\\pm}}{hw:.2f}$"
    return f"\\textbf{{{x}}}" if bold else x


def _fmt_int(ci3, bold=False):
    """Suplement: pelny przedzial [lo; hi] obok sredniej."""
    if ci3 is None:
        return "--"
    mean, lo, hi = ci3
    x = f"${mean:.2f}$\\,[{lo:.2f};{hi:.2f}]"
    return f"\\textbf{{{x}}}" if bold else x


def detectors():
    """Tab. 3 (A): hierarchia detektorow na grafie case study (+ CI95 z per-seed).
    R9-A-E1: glowne wiersze = rytm ESTYMOWANY (etykietowo-slepy); po nich jawne
    wiersze kontrolne z rytmem z WYROCZNI (te same 5 seedow)."""
    # R9 multi-week (weeks3) = kanoniczny protokol po fixie rhythm_est
    rows = _load("exp_cascade_weeks3.csv")
    tgn = _load("exp_cascade_tgn.csv")
    ci = _ci("exp_cascade_weeks3", ["model"])
    by = {r["model"]: r for r in rows}
    by["tgn_pyg"] = next((r for r in tgn if r.get("model") == "tgn_pyg"), None)
    order = [
        # R11-A4: kontrola time_only na poczatku (struktura czasu w podziale)
        "time_only",
        "tab_1hop",
        "gnn_static",
        "tab_ctx",
        "compa",
        "tgn_pyg",
        "gnn_temporal",
        "gnn_temporal_shuf",
        # R11-A4: warianty bez bitu rytmu (teza T1 bez rytmu)
        "tab_1hop_norhythm",
        "tab_ctx_norhythm",
        "gnn_temporal_norhythm",
        # R9-A-E1: kontrole jawne (rytm z wyroczni)
        "rhythm_only",
        "rhythm_only_oracle",
        "tab_1hop_oracle",
        "gnn_static_oracle",
        "tab_ctx_oracle",
        "gnn_temporal_oracle",
    ]
    lines = []
    best_auc = max(
        float(by[m]["auc"]) for m in order if m in by and by[m] and (m,) in ci
    )
    for m in order:
        if m not in by or by[m] is None:
            continue
        r = by[m]
        b = (m,) in ci and float(r["auc"]) == best_auc
        pm = _fmt_pm(ci.get((m,)), bold=b) if (m,) in ci else _fmt(r["auc"], b)
        lines.append(f"{LABELS[m]} & {pm} & {_fmt(r['recall_fpr1'], False)} \\\\")
    # R17: wiersz Fusion (out-of-fold) — z r15_cascade_default perseed (te same seedy
    # i uprzaz; zgodnosc baz zweryfikowana r17_f2_check.py)
    fp = RESULTS / "r15_cascade_default_0-19_perseed.csv"
    if fp.exists():
        import csv as _csv

        with fp.open(encoding="utf-8") as f:
            rr = [x for x in _csv.DictReader(f) if x["detector"] == "fusion_oof"]
        if rr:
            import numpy as _np

            a = _np.array([float(x["auc"]) for x in rr])
            sens = sum(float(x["sens_fpr1"]) for x in rr) / len(rr)
            _np.random.seed(0)
            bs = _np.array(
                [_np.random.choice(a, len(a), replace=True).mean() for _ in range(5000)]
            )
            hw = (_np.percentile(bs, 97.5) - _np.percentile(bs, 2.5)) / 2
            fusion_bold = float(a.mean()) >= best_auc
            pm = f"${a.mean():.2f}{{\\pm}}{hw:.2f}$"
            if fusion_bold:
                pm = f"\\textbf{{{pm}}}"
            lines.append(f"Fusion (out-of-fold) & {pm} & ${sens:.2f}$ \\\\")
    (OUT / "tab_detectors.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_detectors.tex")


def stealth(timing_main="emp"):
    """Tab. 4 (A): atak skryty, 20 seedow, K-sweep + CI95 na AUC.
    R9-A-E1: glowny wariant = emp (odstepy ataku z rozkladu tla); det w CSV.
    Rytm ESTYMOWANY w kolumnach glownych; jawne kontrole: rhythm-only (est/oracle)
    oraz manual/temp z wyroczni jako wiersze kontrolne."""
    rows = _load("exp_cascade_stealth_weeks3.csv")
    ci = _ci("exp_cascade_stealth_weeks3", ["timing", "K", "model"])
    tc = _load("exp_cascade_stealth_tc_weeks3.csv")
    tc_by = {(r["timing"], r["K"]): r for r in tc}
    ks = [
        ("1", "$K{=}1$ (extremely stealthy)"),
        ("2", "$K{=}2$"),
        ("3", "$K{=}3$"),
        ("5", "$K{=}5$"),
        ("999", "blast"),
    ]
    by = {(r["K"], r["model"]): r for r in rows if r.get("timing") == timing_main}
    lines = []

    def cell(k, model, aucs):
        r = by.get((k, model), {})
        if not r:
            return "--"
        b = round(float(r["auc"]), 2) == round(
            max(aucs.values()), 2
        )  # R12: remis po zaokragleniu (2dp) tez bold
        return _fmt_pm(ci.get((timing_main, k, model)), bold=b)

    for k, lab in ks:
        aucs = {
            mm: float(by[(k, mm)]["auc"])
            for mm in ("compa", "tab_ctx", "gnn_temporal")
            if (k, mm) in by
        }
        r1s = {
            mm: float(by[(k, mm)]["recall_fpr1"])
            for mm in ("compa", "tab_ctx", "gnn_temporal")
            if (k, mm) in by
        }
        ba = max(aucs.values()) if aucs else 0.0
        br = max(r1s.values()) if r1s else 0.0
        lines.append(
            f"{lab} & {cell(k, 'compa', aucs)} & {cell(k, 'tab_ctx', aucs)} & "
            f"{cell(k, 'gnn_temporal', aucs)} & "
            + " & ".join(
                _fmt(
                    r1s[mm], round(r1s[mm], 2) == round(br, 2)
                )  # R13: remis 2dp tez bold
                for mm in ("compa", "tab_ctx", "gnn_temporal")
                if mm in r1s
            )
            + " \\\\"
        )
    (OUT / "tab_stealth.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_stealth.tex")

    # osobny plik: kontrole rytmu (rhythm-only est/oracle + manual/temp z wyroczni)
    ctrl_lines = []
    # R11-A4: kontrola rozszerzona — sam bit (est/oracle), warianty bez bitu,
    # time_only, kontrole z wyroczni
    ctrl_models = (
        "time_only",
        "rhythm_only",
        "rhythm_only_oracle",
        "tab_ctx_norhythm",
        "gnn_temporal_norhythm",
        "tab_ctx_oracle",
        "gnn_temporal_oracle",
    )
    for k, lab in ks:
        ctrl_lines.append(
            f"{lab} & "
            + " & ".join(
                _fmt_pm(ci.get((timing_main, k, mm)), bold=False) for mm in ctrl_models
            )
            + " \\\\"
        )
    (OUT / "tab_stealth_controls.tex").write_text(
        "\n".join(ctrl_lines), encoding="utf-8"
    )
    print("ok: tab_stealth_controls.tex")

    # R11-A4: wiersze rhythm-only do glownej tabeli (est/oracle z generatora;
    # zastepuja recznie wpisywane wiersze w results.tex)
    # R12-A2: format 2 miejsc jak w pozostałych tabelach (_fmt zamiast surowych)
    rh = []
    for k, lab in ks:
        ro = by.get((k, "rhythm_only"), {})
        roo = by.get((k, "rhythm_only_oracle"), {})
        if ro and roo:
            rh.append(
                f"{lab} (rhythm bit est/oracle) & "
                f"\\multicolumn{{3}}{{c}}{{{_fmt(ro['auc'])} / {_fmt(roo['auc'])}}}"
                f" & \\multicolumn{{3}}{{c}}{{{_fmt(ro['recall_fpr1'])} / {_fmt(roo['recall_fpr1'])}}} \\\\"
            )
    (OUT / "tab_stealth_rhythm.tex").write_text("\n".join(rh), encoding="utf-8")
    print("ok: tab_stealth_rhythm.tex")


def baselines():
    """Tab. 5 (A): baselines (a) stealth sweep (b) surgical (timing=det) + CI AUC.
    R9-A-E1: glowne kolumny = rytm ESTYMOWANY; dwie dodatkowe kolumny kontroli
    z rytmem z WYROCZNI (manual/temporal)."""
    st = [r for r in _load("cb_hopper_stealth.csv") if r.get("timing", "det") == "det"]
    su = _load("cb_surgical_fanout.csv")
    ci = _ci("cb_hopper_stealth", ["timing", "poziom", "detektor"])
    ci_s = _ci("cb_surgical_fanout", ["fanout", "detektor"])
    lines = []
    names = [
        "auc_COMPA",
        "auc_hopper",
        "auc_hopper-bez-precursor",
        "auc_reczny-kontekst",
        "auc_temporalny-GNN",
        # R9-A-E1: kontrole jawne
        "auc_reczny-kontekst-oracle",
        "auc_temporalny-GNN-oracle",
    ]
    dets = [
        "COMPA",
        "hopper",
        "hopper-bez-precursor",
        "reczny-kontekst",
        "temporalny-GNN",
        "reczny-kontekst-oracle",
        "temporalny-GNN-oracle",
    ]
    ctrl_lines = []
    for r in st:
        vals = [float(r[n]) for n in names if n in r]
        mx = max(vals)
        cells = []
        for d, n in zip(dets, names):
            if n not in r:
                cells.append("--")
                continue
            c = ci.get(("det", r["poziom"], d))
            cells.append(
                _fmt_pm(c, bold=float(r[n]) == mx)
                if c
                else _fmt(r[n], float(r[n]) == mx)
            )
        reach = r.get("zasieg", "")
        reach_pct = round(float(reach) * 100) if reach else 0
        lab = r["poziom"].replace("K=", "K=")
        lines.append(f"{lab} ({reach_pct}\%) & " + " & ".join(cells[:5]) + " \\\\")
        ctrl_lines.append(f"{lab} ({reach_pct}\%) & " + " & ".join(cells[5:]) + " \\\\")
    lines.append("\midrule")
    lines.append(
        "\multicolumn{6}{@{}l}{\emph{(b) Surgical attack without "
        "propagation: $p_\mathrm{inf}{=}0$, by fan-out}} \\\\"
    )
    for r in su:
        vals = [float(r[n]) for n in names if n in r]
        mx = max(vals)
        cells = []
        for d, n in zip(dets, names):
            if n not in r:
                cells.append("--")
                continue
            c = ci_s.get((r["fanout"], d))
            cells.append(
                _fmt_pm(c, bold=float(r[n]) == mx)
                if c
                else _fmt(r[n], float(r[n]) == mx)
            )
        lines.append(f"fan-out {r['fanout']} & " + " & ".join(cells[:5]) + " \\\\")
        ctrl_lines.append(f"fan-out {r['fanout']} & " + " & ".join(cells[5:]) + " \\\\")
    (OUT / "tab_baselines.tex").write_text("\n".join(lines), encoding="utf-8")
    (OUT / "tab_baselines_controls.tex").write_text(
        "\n".join(ctrl_lines), encoding="utf-8"
    )
    print("ok: tab_baselines.tex (+ controls)")


def realgraphs():
    """Tab. 6 (A): Enron + SNAP, R8: PELNA GESTOSC TLA.
    (a) Enron: exp_cascade_realtime_enron_full.csv - pelny rdzen 1998-2002
    (~228 tla/kubelek vs ~3 w protokole sampled), 8 seedow, 3 bloki
    (blast/det, stealthy/det, stealthy/emp) + kontrole fullperm (GNN i ctx).
    (b) SNAP z PRAWDZIWYM zegarem: exp_cascade_realgraphs_temporal.csv
    (CollegeMsg + email-Eu-core-temporal, 10 seedow, blast/det +
    stealthy/emp). Protokol sampled (stare exp_cascade_realgraphs.csv)
    pozostaje w suplemencie jako kontekst gestosci."""
    en = _load("exp_cascade_realtime_enron_full.csv")
    sn = _load("exp_cascade_realgraphs_temporal.csv")
    ci_e = _ci("exp_cascade_realtime_enron_full", ["regime", "timing", "detector"])
    ci_s = _ci(
        "exp_cascade_realgraphs_temporal", ["dataset", "regime", "timing", "detector"]
    )
    lines = []
    by = {(r["regime"], r["timing"], r["detector"]): r for r in en}
    blocks = [
        ("blast", "det", "naive blast (deterministic injection)"),
        ("stealthy", "det", "stealthy attacker (deterministic injection)"),
        (
            "stealthy",
            "emp",
            "stealthy attacker ($\\mathbf{emp}$ timing: gaps drawn from the background)",
        ),
        (
            "adaptive_unbounded",
            "emp",
            "\\textbf{adaptive attacker, unbounded} ($\\mathbf{emp}$ timing, own active buckets, past recipients only, no time limit)",
        ),
        (
            "adaptive_bounded",
            "emp",
            "\\textbf{adaptive attacker, bounded} ($\\mathbf{emp}$ timing, nearest active buckets within $H{\\le}7$~days, weighted past recipients; no activity in horizon $\\to$ no send)",
        ),
    ]
    det = [
        ("tab_1hop", "1-hop (tabular)"),
        ("tab_ctx", "Hand-crafted context (tab.)"),
        ("tab_ctx_fullperm", "Context (full-permuted time)"),
        ("compa", "Volumetric (COMPA)"),
        ("gnn_temporal", "Temporal GNN"),
        ("gnn_temporal_fullperm", "Temporal (full-permuted time)"),
    ]
    for regime, tim_key, rlab in blocks:
        avail = [(k, l) for k, l in det if (regime, tim_key, k) in by]
        if not avail:
            continue  # R9: blok jeszcze nieprzeliczony / brak w CSV
        # R11-A6: Enron bounded pominiety w tabeli - tylko 1 seed / 8 atakow
        # (za malo na CI); SNAP bounded (10 seedow) raportowany.
        if regime == "adaptive_bounded":
            ns = {int(by[(regime, tim_key, k)]["n_seeds"]) for k, _l in avail}
            if max(ns) < 6:
                continue
        lines.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\emph{{\\quad {rlab}}}}} \\\\")
        best = max(
            float(by[(regime, tim_key, k)]["auc"])
            for k, _l in avail
            if "fullperm" not in k
        )
        for key, lab in avail:
            r = by[(regime, tim_key, key)]
            b = float(r["auc"]) == best
            c = ci_e.get((regime, tim_key, key))
            auc_cell = _fmt_pm(c, bold=b) if c else _fmt(r["auc"], b)
            lines.append(f" & {lab} & {auc_cell} & {_fmt(r['sens_fpr1'], False)} \\\\")
    lines.append("\\midrule")
    lines.append(
        "\\multicolumn{4}{@{}l}{\\emph{(b) SNAP graphs with true event timestamps, "
        "naive blast vs stealthy attacker ($\\mathbf{emp}$ timing), $10$~seeds}} \\\\"
    )
    DS = [
        ("college", "\\texttt{CollegeMsg}"),
        ("eu_temporal", "\\texttt{email-Eu-core} (temporal)"),
    ]
    by2 = {(r["dataset"], r["regime"], r["timing"], r["detector"]): r for r in sn}
    for ds, dsl in DS:
        for regime, rlab in [
            ("blast", "blast"),
            ("stealthy", "stealthy"),
            ("adaptive_unbounded", "adaptive (unbounded)"),
            ("adaptive_bounded", "adaptive (bounded $H{\le}7$d)"),
        ]:
            tim_key = "det" if regime == "blast" else "emp"
            detb = [
                ("compa", "volumetric"),
                ("tab_ctx", "hand-crafted context"),
                ("tab_ctx_fullperm", "context (full-permuted)"),
                ("gnn_temporal", "temporal GNN"),
                ("gnn_temporal_fullperm", "temporal (full-permuted)"),
            ]
            avail = [(k, l) for k, l in detb if (ds, regime, tim_key, k) in by2]
            if not avail:
                continue  # R9: blok jeszcze nieprzeliczony
            best = max(
                float(by2[(ds, regime, tim_key, k)]["auc"])
                for k, _l in avail
                if "fullperm" not in k
            )
            for j, (key, lab) in enumerate(avail):
                r = by2[(ds, regime, tim_key, key)]
                b = float(r["auc"]) == best
                c = ci_s.get((ds, regime, tim_key, key))
                auc_cell = _fmt_pm(c, bold=b) if c else _fmt(r["auc"], b)
                pre = (
                    f"\\multirow{{{len(avail)}}}{{*}}{{{dsl} ({rlab})}}"
                    if j == 0
                    else ""
                )
                lines.append(
                    f"{pre} & {lab} & {auc_cell} & {_fmt(r['sens_fpr1'], False)} \\\\"
                )
    # R11-A6: obok AUC - sonda czasu (probe) i mediana opoznienia wstrzykniecia
    # dla wariantow adaptacyjnych SNAP (z surowych per-seed CSV)
    import glob as _glob
    import numpy as _np

    for ds, pat in (
        ("college", "exp_cascade_realgraphs_temporal_college"),
        ("eu_temporal", "exp_cascade_realgraphs_temporal_eu_temporal"),
    ):
        for regime in ("adaptive_unbounded", "adaptive_bounded"):
            fs = sorted(
                _glob.glob(str(RESULTS / (pat + "_" + regime + "_emp_seed*.csv")))
            )
            probes, delays = [], []
            for fp in fs:
                with open(fp, encoding="utf-8") as f:
                    rr = list(csv.DictReader(f))
                if rr:
                    probes.append(float(rr[0]["probe"]))
                    delays.append(float(rr[0]["delay_median_days"]))
            if probes:
                dsl = {
                    "college": "\\texttt{CollegeMsg}",
                    "eu_temporal": "\\texttt{email-Eu-core}",
                }[ds]
                lines.append(
                    " & \multicolumn{3}{l}{\\footnotesize time probe: "
                    + f"{_np.mean(probes):.2f}; median injection delay: "
                    + f"{_np.mean(delays):.1f}~days ({dsl}, \\texttt{{{regime.replace('_', chr(92) + '_')}}})}} \\\\"
                )
    (OUT / "tab_realgraphs.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_realgraphs.tex (full-density Enron + true-timestamp SNAP)")


def realgraphs_sampled():
    """Suplement (A): protokol SAMPLED (matched-core, ~3 tla/kubelek) —
    Enron z exp_cascade_realtime_enron.csv + SNAP syntetyczny-czas z
    exp_cascade_realgraphs.csv. Utrzymany jako kontekst gestosci dla
    Tab. 6 (R8-A1/A2: pelna gestosc odwraca hierarchie)."""
    en = _load("exp_cascade_realtime_enron.csv")
    sn = _load("exp_cascade_realgraphs.csv")
    ci_e = _ci("exp_cascade_realtime_enron", ["regime", "timing", "detector"])
    ci_s = _ci("exp_cascade_realgraphs", ["dataset", "regime", "timing", "model"])
    lines = []
    by = {(r["regime"], r["timing"], r["detector"]): r for r in en}
    blocks = [
        ("blast", "det", "naive blast (deterministic injection)"),
        ("stealthy", "det", "stealthy attacker (deterministic injection)"),
        (
            "stealthy",
            "emp",
            "stealthy attacker ($\\mathbf{emp}$ timing: gaps drawn from the background)",
        ),
    ]
    det = [
        ("tab_1hop", "1-hop (tabular)"),
        ("tab_ctx", "Hand-crafted context (tab.)"),
        ("compa", "Volumetric (COMPA)"),
        ("gnn_temporal", "Temporal GNN"),
        ("gnn_temporal_fullperm", "Temporal (full-permuted time)"),
    ]
    for regime, tim_key, rlab in blocks:
        avail = [(k, l) for k, l in det if (regime, tim_key, k) in by]
        if not avail:
            continue  # R9: blok jeszcze nieprzeliczony / brak w CSV
        lines.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\emph{{\\quad {rlab}}}}} \\\\")
        best = max(
            float(by[(regime, tim_key, k)]["auc"])
            for k, _l in avail
            if "fullperm" not in k
        )
        for key, lab in avail:
            r = by[(regime, tim_key, key)]
            b = float(r["auc"]) == best
            c = ci_e.get((regime, tim_key, key))
            auc_cell = _fmt_pm(c, bold=b) if c else _fmt(r["auc"], b)
            lines.append(f" & {lab} & {auc_cell} & {_fmt(r['sens_fpr1'], False)} \\\\")
    lines.append("\\midrule")
    lines.append(
        "\\multicolumn{4}{@{}l}{\\emph{SNAP graphs, synthetic timing"
        " ($\\mathbf{emp}$ for stealthy), $10$~seeds}} \\\\"
    )
    by2 = {
        (r["dataset"], r["regime"], r["model"]): r
        for r in sn
        if r.get("timing", "det") == ("det" if r["regime"] == "blast" else "emp")
    }
    for ds in ["email-Eu-core", "CollegeMsg"]:
        dsl = f"\\texttt{{{ds}}}" if ds != "CollegeMsg" else "\\texttt{CollegeMsg}"
        for regime, rlab in [("blast", "blast"), ("stealthy", "stealthy")]:
            tim_key = "det" if regime == "blast" else "emp"
            detb = [
                ("compa", "volumetric"),
                ("tab_ctx", "hand-crafted context"),
                ("gnn_temporal", "temporal GNN"),
                ("gnn_temporal_fullperm", "temporal (full-permuted)"),
            ]
            avail = [(k, l) for k, l in detb if (ds, regime, k) in by2]
            best = max(
                float(by2[(ds, regime, k)]["auc"])
                for k, _l in avail
                if "fullperm" not in k
            )
            for j, (key, lab) in enumerate(avail):
                r = by2[(ds, regime, key)]
                b = float(r["auc"]) == best
                c = ci_s.get((ds, regime, tim_key, key))
                auc_cell = _fmt_pm(c, bold=b) if c else _fmt(r["auc"], b)
                pre = (
                    f"\\multirow{{{len(avail)}}}{{*}}{{{dsl} ({rlab})}}"
                    if j == 0
                    else ""
                )
                lines.append(
                    f"{pre} & {lab} & {auc_cell} & {_fmt(r['recall_fpr1'], False)} \\\\"
                )
    (OUT / "tab_realgraphs_sampled.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_realgraphs_sampled.tex (matched-core protocol, supplement)")


def sweep():
    """Tab. S2 (A): sweep p_infect (suplement: pelne CI [lo;hi])."""
    rows = _load("exp_cascade_sweep.csv")
    ci = _ci("exp_cascade_sweep", ["sweep", "param", "model"])
    lines = []
    order = ["tab_1hop", "tab_ctx", "compa", "gnn_temporal"]
    for v in ["0.05", "0.1", "0.2", "0.3", "0.5", "0.7", "0.9"]:
        by = {
            r["model"]: r
            for r in rows
            if r["sweep"] == "p_infect" and float(r["value"]) == float(v)
        }
        vals = [float(by[m]["auc"]) for m in order if m in by]
        mx = max(vals) if vals else 0.0
        cells = []
        for m in order:
            c = ci.get(("p_infect", str(float(v)), m))
            cells.append(_fmt_int(c, bold=(m in by and float(by[m]["auc"]) == mx)))
        lines.append(f"${v}$ & " + " & ".join(cells) + " \\\\")
    (OUT / "tab_sweep.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_sweep.tex")


def labelnoise():
    """Tab. S4 (A): szum etykiet (etykiety 5/10/20%, suplement: pelne CI)."""
    rows = _load("cb_labelnoise.csv")
    ci = _ci("cb_labelnoise", ["szum", "detektor"])
    names = [
        "COMPA",
        "hopper",
        "hopper-bez-precursor",
        "reczny-kontekst",
        "temporalny-GNN",
    ]
    lab_by = {"0.0": "$0\\%$", "0.05": "$5\\%$", "0.1": "$10\\%$", "0.2": "$20\\%$"}
    lines = []
    for r in rows:
        vals = [float(r[n]) for n in names]
        mx = max(vals)
        cells = []
        for n in names:
            c = ci.get((r["szum"], n))
            cells.append(_fmt_int(c, bold=float(r[n]) == mx))
        lines.append(
            f"{lab_by.get(r['szum'], r['szum'])} & " + " & ".join(cells) + " \\\\"
        )
    (OUT / "tab_labelnoise.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_labelnoise.tex")


def enronsplit():
    """Tab. IV (B): kontrola wycieku rytmu (z CI z per-seed splitu)."""
    rows = _load("exp_enron_temporal_split.csv")
    ci = _ci("exp_enron_temporal_split", ["mode", "metric"])
    lines = []
    for mode, lab in [
        ("leaky", "full history (\\emph{with leakage})"),
        ("split", "early window (\\emph{temporal split})"),
        ("split_oh", "early window $+\\,$off-hours (\\emph{both})"),
    ]:
        by = {r["metric"]: r for r in rows if r["mode"] == mode}
        if not by:
            continue
        ta = by.get("temporal_auc", {})
        tr = by.get("temporal_r1", {})
        fa = by.get("full_auc", {})
        fr = by.get("full_r1", {})
        # R8-B3: srednia wprost z committed CSV; CI tylko gdy plik _ci.csv istnieje
        ca = (
            _fmt_pm(ci.get((mode, "temporal_auc")))
            if ci
            else _fmt(ta.get("mean", "--"))
        )
        cr = _fmt(tr.get("mean", "--"))
        fa_c = _fmt_pm(ci.get((mode, "full_auc"))) if ci else _fmt(fa.get("mean", "--"))
        fr_c = _fmt(fr.get("mean", "--"))
        lines.append(f"{lab} & {ca} & {cr} & {fa_c} & {fr_c} \\\\")
    (OUT / "tab_enronsplit.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_enronsplit.tex")


def fabrication():
    """R4-B5: krzywa fabrykacji (B) — AUC/shuffle/FP nowych nadawcow."""
    rows = _load("exp_multiplex.csv")
    by = {r["config"]: r for r in rows}
    lines = []
    for cfg in ["default", "fab10", "fab25", "fab50", "fab75", "fab100"]:
        if cfg not in by:
            continue
        r = by[cfg]
        cfgp = cfg.replace("fab", "").replace("default", "0")
        ci = _ps_ci(
            "exp_multiplex_perseed.csv", ["config", "metric"], "value", (cfg, "mux_auc")
        )
        mux_cell = _ci_cell(ci) if ci else _fmt(r["mux_auc"])
        lines.append(
            cfgp
            + "\\% & "
            + mux_cell
            + " & "
            + _fmt(r["shuf_auc"])
            + " & "
            + _fmt(r["contact_auc"])
            + " & "
            + _fmt(float(r["fpshare_newsender_contact"]) * 100)
            + " & "
            + _fmt(float(r["fpshare_newsender_mux"]) * 100)
            + " "
            + "\\\\"
        )
    (OUT / "tab_fabrication.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_fabrication.tex")


# ============ R4-B5: tabele B (Tab. II-VI) z CSV ============


def inv1():
    """Tab. 2 (B): cross-layer grid (exp_multiplex 'default'); BJ2/M2: AUC [CI];
    BJ5: triage (sens@0.5/1/5%, pAUC@5%) w konwencji oczekiwanej z
    exp_baselines (te same seedy/splity); new-sender FP z exp_multiplex."""
    rows = _load("exp_multiplex.csv")
    by = {r["config"]: r for r in rows}
    r = by.get("default")
    if not r:
        return

    def auc(key):
        return _ci_cell(
            _ps_ci(
                "exp_multiplex_perseed.csv",
                ["config", "metric"],
                "value",
                ("default", key),
            )
        )

    def tri(model, metric, fmt="%.3f"):
        return _triage_cell(model, "default", metric, fmt)

    def fp(key):
        # Recenzja A-C (19.12): udzial legalnych nowych nadawcow w oczekiwanym
        # budzecie FP przy FPR 1% (konwencja calej pracy), nie prog >= q99.
        return "%.0f\\%%" % (float(r[key.replace("fp_", "fpshare_")]) * 100)

    _RB = chr(92) * 2
    MODELS = [
        ("Contacts only", "contact_auc", "contact_only", "fp_newsender_contact"),
        ("Multiplex (no rhythm)", "mux_auc", "multiplex", "fp_newsender_mux"),
        (
            "Multiplex $+$ rhythm (estimated)",
            "mux_est_auc",
            "multiplex_est",
            "fp_newsender_mux_est",
        ),
        (
            "Multiplex $+$ rhythm (oracle control)",
            "mux_orc_auc",
            "multiplex_orc",
            "fp_newsender_mux_orc",
        ),
    ]
    lines = []
    for lab, ak, bk, fpk in MODELS:
        lines.append(
            f"{lab} & "
            + auc(ak)
            + " & "
            + tri(bk, "s05")
            + " & "
            + tri(bk, "s1")
            + " & "
            + tri(bk, "s5")
            + " & "
            + tri(bk, "pauc5")
            + " & "
            + fp(fpk)
            + " "
            + _RB
        )
    lines.append(
        "Multiplex (shuffled) & "
        + auc("shuf_auc")
        + " & --- & --- & --- & --- & --- "
        + _RB
    )
    (OUT / "tab_inv1.tex").write_text(chr(10).join(lines), encoding="utf-8")
    print("ok: tab_inv1.tex (z CI + triage, konwencja oczekiwana)")


def _ps_ci_bsl(model, mix, metric, seed=0, n=5000):
    """CI po seedach z exp_baselines_perseed (klucz: mix+model+metryka)."""
    return _ps_ci(
        "exp_baselines_perseed.csv", ["mix", "model"], metric, (mix, model), seed, n
    )


def _triage_cell(model, mix, metric, fmt="%.3f"):
    c = _ps_ci_bsl(model, mix, metric)
    if not c:
        return "---"
    m = c[0]
    return fmt % m


def baselines_b():
    """BJ4/B2: metody bazowe bez uczenia (CN/Jaccard/AA na kontaktach i unii
    warstw, LR) vs multiplex+rytm — obie mieszanki; AUC [CI] + sens@1%."""
    NAMEMAP = {
        "CN contacts": "CN (contacts)",
        "Jaccard contacts": "Jaccard (contacts)",
        "AA contacts": "Adamic--Adar (contacts)",
        "CN union": "CN (union of layers)",
        "Jaccard union": "Jaccard (union of layers)",
        "AA union": "Adamic--Adar (union of layers)",
        "LR (pelne cechy)": "Logistic regression (same features)",
        "multiplex + tc (pelny)": "Multiplex$+$rhythm (LightGBM)",
        "multiplex_est": "Multiplex$+$rhythm (LightGBM)",
    }
    _RB = chr(92) * 2
    lines = []
    for mix, ref, lab in (
        ("default", "multiplex_est", "new-sender mix (Tab.~\\ref{tab:inv1})"),
        (
            "ablation",
            "multiplex + tc (pelny)",
            "ablation mix (Tab.~\\ref{tab:ablation})",
        ),
    ):
        lines.append("\\multicolumn{3}{@{}l}{\\emph{%s}} \\\\" % lab)
        for m in (
            ref,
            "LR (pelne cechy)",
            "CN contacts",
            "Jaccard contacts",
            "AA contacts",
            "CN union",
            "Jaccard union",
            "AA union",
        ):
            auc = _ci_cell(_ps_ci_bsl(m, mix, "auc"))
            s1 = _triage_cell(m, mix, "s1")
            lines.append(f"{NAMEMAP[m]} & {auc} & {s1} " + _RB)
    (OUT / "tab_baselines.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_baselines.tex (B)")


def errors():
    """BJ5: analiza bledow przy PRAWDZIWYM FPR 1% (konwencja oczekiwana):
    oczekiwane chybienia i alarmy na kategorie, udzial zgodnych z rytmem
    wsrod oczekiwanych chybien OSOBNO per kanal i mieszanka, zrealizowany FPR.
    Format exp_errors.csv (BJ5): category | n_pos | n_neg | e_miss | e_fp_or_on."""
    import numpy as _np2
    from collections import defaultdict as _dd2

    rows = list(csv.DictReader(open(RESULTS / "exp_errors.csv", encoding="utf-8")))
    agg = _dd2(list)
    for r in rows:
        agg[(r["mix"], r["category"])].append(
            (
                float(r["n_pos"]),
                float(r["n_neg"]),
                float(r["missed"]),
                float(r["fp_or_onrhythm"]),
            )
        )

    def bci(vals, seed=0, n=5000):
        v = _np2.asarray(vals, float)
        rng = _np2.random.default_rng(seed)
        bs = v[rng.integers(0, len(v), size=(n, len(v)))].mean(axis=1)
        return v.mean(), _np2.quantile(bs, 0.025), _np2.quantile(bs, 0.975)

    def cell(vals, denom):
        d = _np2.maximum(_np2.asarray(denom, float), 1.0)
        m, lo, hi = bci(_np2.asarray(vals, float) / d)
        return "$%.2f$ [$%.2f$, $%.2f$]" % (m, lo, hi)

    _RB = chr(92) * 2
    LBL = {
        "bec_off": "Cold BEC (external impersonation)",
        "compromised": "Compromised account",
        "known": "Known contact",
        "new_osint": "New sender on OSINT",
        "new_cold": "Cold sender",
    }
    lines = []
    for mix, lab in (("ablation", "ablation mix"), ("default", "new-sender mix")):
        # zrealizowany (oczekiwany) FPR — dokladnie budzet z konstrukcji;
        # jeden naglowek bloku z wartoscia FPR
        v = agg.get((mix, "realized_fpr"))
        if v:
            fp = [x[3] for x in v]
            nb = [x[1] for x in v]
            m, lo, hi = bci(_np2.asarray(fp, float) / _np2.maximum(nb, 1.0))
            lines.append(
                "\\multicolumn{3}{@{}l}{\\emph{%s} --- realized FPR $%.3f$ "
                "[$%.3f$, $%.3f$]} \\\\" % (lab, m, lo, hi)
            )
        else:
            lines.append("\\multicolumn{3}{@{}l}{\\emph{%s}} \\\\" % lab)
        for cat in ("bec_off", "compromised"):
            v = agg.get((mix, cat))
            if not v:
                continue
            npos = [x[0] for x in v]
            miss = [x[2] for x in v]
            lines.append(
                f"Expected missed attacks & {LBL[cat]} & "
                + cell(miss, npos)
                + " "
                + _RB
            )
            # udzial zgodnych z rytmem wsrod chybien — OSOBNO per kanal
            mr = agg.get((mix, "miss_rhythm:" + cat))
            if mr:
                tot = [x[2] for x in mr]
                on = [x[3] for x in mr]
                if sum(tot):
                    lines.append(
                        "\\quad share on-rhythm among missed & "
                        + LBL[cat]
                        + " & "
                        + cell(on, tot)
                        + " "
                        + _RB
                    )
        for cat in ("known", "new_osint", "new_cold"):
            v = agg.get((mix, cat))
            if not v or not sum(x[1] for x in v):
                continue
            nneg = [x[1] for x in v]
            fp = [x[3] for x in v]
            lines.append(
                f"Expected false alarms & {LBL[cat]} & " + cell(fp, nneg) + " " + _RB
            )
    (OUT / "tab_errors.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_errors.tex (konwencja oczekiwana)")


def ablation():
    """BJ5: Tab. 3 — piec konfiguracji z exp_baselines (te same AUC co
    exp_tc_ablation) + triage w konwencji oczekiwanej: sens@0.5/1/5%, pAUC@5%."""
    _RB = chr(92) * 2
    CONF = [
        ("known_sender (contacts bit)", "Known sender (contacts bit)"),
        ("in_rhythm (tc bit)", "In rhythm ($tc$ bit)"),
        ("known_sender + in_rhythm", "Known sender $+$ in rhythm"),
        ("multiplex bez tc", "Multiplex without temporal"),
        ("multiplex + tc (pelny)", "Multiplex $+$ rhythm (full)"),
    ]
    lines = []
    for key, lab in CONF:
        auc = _ci_cell(_ps_ci_bsl(key, "ablation", "auc"))
        s05 = _triage_cell(key, "ablation", "s05", "%.3f")
        s1 = _triage_cell(key, "ablation", "s1", "%.3f")
        s5 = _triage_cell(key, "ablation", "s5", "%.3f")
        pa = _triage_cell(key, "ablation", "pauc5", "%.3f")
        lines.append(f"{lab} & {auc} & {s05} & {s1} & {s5} & {pa} " + _RB)
    (OUT / "tab_ablation.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_ablation.tex")


def ties():
    """BJ5: diagnostyka remisow (suplement) — srednie po seedach z exp_ties.csv:
    liczba legalnych w bloku remisowym na progu FPR 1%, prawdopodobienstwo
    odpalenia w bloku, udzial bloku i NAJWYZSZEGO bloku remisowego w legalnych."""
    import numpy as _np2

    rows = list(csv.DictReader(open(RESULTS / "exp_ties.csv", encoding="utf-8")))
    agg = {}
    for r in rows:
        agg.setdefault((r["mix"], r["model"]), []).append(
            (
                float(r["n_tie"]),
                float(r["p_tie"]),
                float(r["tie_share"]),
                float(r["top_share"]),
            )
        )
    ORDER = [
        ("contact_only", "Contacts-only detector"),
        ("multiplex", "Multiplex (no rhythm)"),
        ("multiplex_est", "Multiplex$+$rhythm (estimated)"),
        ("multiplex_orc", "Multiplex$+$rhythm (oracle)"),
        ("known_sender (contacts bit)", "Known-sender bit"),
        ("in_rhythm (tc bit)", "In-rhythm bit"),
        ("known_sender + in_rhythm", "Known-sender$+$rhythm bits"),
        ("multiplex bez tc", "Multiplex without temporal"),
        ("multiplex + tc (pelny)", "Multiplex$+$rhythm (full)"),
        ("LR (pelne cechy)", "Logistic regression (same features)"),
        ("CN contacts", "CN (contacts)"),
        ("CN union", "CN (union of layers)"),
    ]
    _RB = chr(92) * 2
    lines = []
    for mix, mlab in (
        ("default", "new-sender mix (Tab.~2)"),
        ("ablation", "ablation mix (Tab.~3)"),
    ):
        lines.append("\\multicolumn{5}{@{}l}{\\emph{%s}} \\\\" % mlab)
        for key, lab in ORDER:
            v = agg.get((mix, key))
            if not v:
                continue
            a = _np2.asarray(v, float)
            lines.append(
                "%s & $%.0f$ & $%.2f$ & $%.2f$ & $%.2f$ "
                % (lab, a[:, 0].mean(), a[:, 1].mean(), a[:, 2].mean(), a[:, 3].mean())
                + _RB
            )
    (OUT / "tab_ties.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_ties.tex")


def topo():
    """Tab. III (B): topology decorrelation."""
    rows = _load("exp_topology_correlation.csv")
    lines = []
    for r in rows:
        rho = float(r["rho"])
        lab = f"${rho:.1f}$" + (
            " (dense)" if rho == 0 else " (decorrel.)" if rho >= 0.8 else ""
        )
        loo_ci = _ps_ci("exp_topology_perseed.csv", ["rho"], "loo_struct", (r["rho"],))
        ca_ci = _ps_ci("exp_topology_perseed.csv", ["rho"], "contact_auc", (r["rho"],))
        lines.append(
            f"{lab} & {_fmt(r['jaccard_struct'])} & "
            + _ci_cell(loo_ci)
            + " & "
            + _ci_cell(ca_ci)
            + " "
            + "\\\\"
        )
    (OUT / "tab_topo.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_topo.tex")


NL = chr(10)


# ===== BJ2/M2: bootstrap CI z plikow per-seed =====
import csv as _csv2
import numpy as _np
from collections import defaultdict as _dd


def _ps_ci(csv_name, key_cols, metric_col, key, seed=0, n=5000):
    """Percentylowe CI (bootstrap po seedach) dla jednej grupy metryki."""
    try:
        rows = list(_csv2.DictReader(open(RESULTS / csv_name, encoding="utf-8")))
    except OSError:
        return None
    vals = []
    for r in rows:
        try:
            if tuple(str(r[c]) for c in key_cols) == tuple(str(k) for k in key):
                vals.append(float(r[metric_col]))
        except (KeyError, ValueError):
            continue
    if not vals:
        return None
    rng = _np.random.default_rng(seed)
    v = _np.asarray(vals)
    boots = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return (
        float(v.mean()),
        float(_np.percentile(boots, 2.5)),
        float(_np.percentile(boots, 97.5)),
    )


def _ci_cell(ci3, fmt="%.3f"):
    if not ci3:
        return "---"
    m, lo, hi = ci3
    return "$%s$ [$%s$, $%s$]" % (fmt % m, fmt % lo, fmt % hi)


def susc():
    """Tab. 7 (B): podatnosc CROSS-FIT (BJ2/M1) z results/exp_susceptibility_cf_agg.csv.
    Trzy bloki dla kanalu lateral + wiersze kanalow; format wartosc [lo, hi]
    (percentylowe CI po seedach); kolumna realized FPR dla progu globalnego."""
    import csv as _csv

    rows = list(
        _csv.DictReader(
            open(RESULTS / "exp_susceptibility_cf_agg.csv", encoding="utf-8")
        )
    )
    by = {
        (r["group"], r["channel"]): r for r in rows if not r["group"].startswith("HOLM")
    }

    def cell(key):
        r = by.get(key)
        if not r or r["recall_mean"] == "":
            return "--- & ---"
        rec = float(r["recall_mean"])
        lo, hi = float(r["ci_lo"]), float(r["ci_hi"])
        return "$%.3f$ [$%.3f$, $%.3f$] & $%.2f$" % (rec, lo, hi, 1.0 - rec)

    def fprcell(key):
        r = by.get(key)
        if not r or r["recall_mean"] == "":
            return "---"
        return "$%.4f$" % float(r["fpr_mean"])

    HDR = "\\" + "multicolumn{5}{l}{" + "\\" + "emph{%s}}" + "\\\\"
    lines = []
    lines.append(HDR % "Global threshold: channels")
    lines.append(
        " & External impersonation (cold BEC) & "
        + cell(("overall", "bec_off"))
        + " & --- "
        + "\\\\"
    )
    lines.append(
        " & Lateral, overall & " + cell(("overall", "compromised")) + " & --- " + "\\\\"
    )
    lines.append(HDR % "Global threshold: lateral by seniority")
    for sv, lab in [
        ("executive", "Executive"),
        ("senior", "Senior manager"),
        ("mid", "Mid-level"),
        ("junior", "Junior"),
    ]:
        k = ("seniority:" + sv, "compromised")
        lines.append(" & " + lab + " & " + cell(k) + " & " + fprcell(k) + " " + "\\\\")
    lines.append(HDR % "Per-group threshold (1\% in each seniority group): lateral")
    for sv, lab in [
        ("executive", "Executive"),
        ("senior", "Senior manager"),
        ("mid", "Mid-level"),
        ("junior", "Junior"),
    ]:
        k = ("seniority:" + sv + "|per_group_thr", "compromised")
        lines.append(" & " + lab + " & " + cell(k) + " & $0.0100$ " + "\\\\")
    (OUT / "tab_susc.tex").write_text(NL.join(lines), encoding="utf-8")
    print("ok: tab_susc.tex (cross-fit)")


def _fmt3(v, bold=False):
    """3 miejsca po przecinku (content fusion: 0.997 vs 0.998)."""
    try:
        x = f"${float(v):.3f}$"
    except (TypeError, ValueError):
        x = str(v)
    return f"\\textbf{{{x}}}" if bold else x


def content():
    """Tab. VI (B): fusion graf + tresc. BJ3/M2+M6: AUC z CI (per-seed)."""
    rows = _load("exp_content_fusion.csv")
    by = {r["regime"]: r for r in rows}
    lines = []
    for reg, lab in [
        ("tell", "Tell-tale (content trace)"),
        ("mimicry", "Mimicry (BEC)"),
    ]:
        if reg not in by:
            continue
        r = by[reg]
        cells = {}
        for col in ("content_auc", "mux_auc", "fusion_auc"):
            ci = _ps_ci("exp_content_fusion_perseed.csv", ["regime"], col, (reg,))
            cells[col] = _ci_cell(ci) if ci else _fmt3(r[col])
        # BJ4/B4: late fusion (stacking na rangach OOF) z exp_late_fusion
        ci = _ps_ci("exp_late_fusion_perseed.csv", ["regime"], "late_auc", (reg,))
        cells["late_auc"] = _ci_cell(ci) if ci else "---"
        lf = _load("exp_late_fusion.csv")
        late_mean = {(rr["regime"], rr["metric"]): float(rr["mean"]) for rr in lf}
        late_val = late_mean.get((reg, "late_auc"), 0.0)
        mx = max(
            float(r["content_auc"]),
            float(r["mux_auc"]),
            float(r["fusion_auc"]),
            late_val,
        )

        # pogrubienie wartosci maksymalnej
        def _bold(val, txt):
            return "\\textbf{%s}" % txt if abs(val - mx) < 1e-9 else txt

        lines.append(
            f"{lab} & "
            f"{_bold(float(r['content_auc']), cells['content_auc'])} & "
            f"{_bold(float(r['mux_auc']), cells['mux_auc'])} & "
            f"{_bold(float(r['fusion_auc']), cells['fusion_auc'])} & "
            f"{_bold(late_val, cells['late_auc'])} "
            f"\\\\"
        )
        # BJ5: triage w konwencji oczekiwanej (s@0.5/1/5%, pAUC@5%) — rzedy
        # metryk pod wierszem AUC, wartosci srednie z exp_late_fusion.csv
        for metric, mlab in (
            ("s05", "sens@FPR $0.5\\%$"),
            ("s1", "sens@FPR $1\\%$"),
            ("s5", "sens@FPR $5\\%$"),
            ("pauc5", "pAUC@FPR $\\le 5\\%$"),
        ):
            vals = []
            for det in ("content", "mux", "early", "late"):
                v = late_mean.get((reg, f"{det}_{metric}"))
                vals.append("$%.3f$" % v if v is not None else "---")
            lines.append(f"\\quad {mlab} & " + " & ".join(vals) + " \\\\")
    (OUT / "tab_content.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_content.tex (AUC + triage oczekiwany)")


def incident():
    """R16/I: tab:incident z code/results/a_incident.csv (a_incident.py)."""
    import csv as _csv

    with (RESULTS / "a_incident.csv").open(encoding="utf-8") as f:
        rows = list(_csv.DictReader(f))
    by = {(r["mode"], r["regime"], r["detector"], int(r["budget"])): r for r in rows}

    def cell(mode, regime, det, b):
        r = by.get((mode, regime, det, b))
        if r is None:
            return "--"
        return f"{float(r['detected_frac']):.2f}"

    def medt(mode, regime, det):
        r = by.get((mode, regime, det, 1))
        if r is None or not r["med_time_buckets"]:
            return "--"
        v = float(r["med_time_buckets"])
        return f"{v:.0f}" if v == int(v) else f"{v:.1f}"

    names = {
        "compa": "Volumetric (COMPA)",
        "ctx": "Hand-crafted context",
        "gnn": "Temporal GNN",
        "fusion_oof": "Fusion (out-of-fold)",
        "rank_fusion": "Rank fusion",
    }
    lines = []
    for det in ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion"):
        row = [names[det]]
        row += [cell("cascade", "default", det, b) for b in (1, 5, 10)]
        row += [medt("cascade", "default", det)]
        row += [cell("stealth", k, det, 1) for k in ("1", "2", "3", "5", "999")]
        lines.append(" & ".join(row) + " \\\\")
    (OUT / "tab_incident.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_incident.tex")


def permci():
    """R16/J1: suplement — roznica AUC (model - pelna permutacja czasu) z 95% CI."""
    import csv as _csv

    with (RESULTS / "a_perm_ci.csv").open(encoding="utf-8") as f:
        rows = list(_csv.DictReader(f))
    names = {"gnn_temporal": "temporal GNN", "tab_ctx": "hand-crafted context"}
    lines = []
    for r in rows:
        if r["n"] == "1":
            continue  # pojedynczy seed — CI bez sensu; wykluczone (opisane w podpisie)
        ds = r["dataset"] if r["dataset"] not in ("", "nan") else "--"
        esc = lambda x: x.replace("_", "\\_")  # noqa: E731 — podkreślenia w nazwach reżimów
        lines.append(
            f"{esc(r['protocol'])} & {esc(ds)} & {esc(r['regime'])} ({r['timing']}) & "
            f"{names[r['detector']]} & {float(r['mean_diff']):+.3f} & "
            f"[{float(r['ci_lo']):+.3f}; {float(r['ci_hi']):+.3f}] \\\\"
        )
    (OUT / "tab_permci.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_permci.tex")


def fusion_supp():
    """R17/F3: suplement — pelna tabela fuzji (reżim × detektory × różnica z CI).

    Z r15_verdicts.csv (syntetyczne) + r15_real_verdicts.csv (real graphs).
    Kolumny: najlepszy pojedynczy (AUC), fuzja OOF, fuzja rangowa, d = best−fusion
    z 95% CI, werdykt (spelnia / nie spelnia kryterium CI).
    """
    import csv as _csv

    rows = []
    with (RESULTS / "r15_verdicts.csv").open(encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            rows.append(
                (
                    f"{r['mode']}/{r['regime']}",
                    r["best_single"],
                    r["n_seeds"],
                    r["H3_d"],
                    r["H3_ci"],
                    r["H3_ok"],
                    r["H4_d"],
                    r["H4_ci"],
                    r["H4_ok"],
                )
            )
    with (RESULTS / "r15_real_verdicts.csv").open(encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            ds = {
                "college": "CollegeMsg",
                "eu_temporal": "email-Eu-core",
                "enron": "Enron",
            }.get(r["dataset"], r["dataset"])
            rows.append(
                (
                    f"{ds}/{r['rezym']} ({r['timing']})",
                    r["best_single"],
                    r["n"],
                    r["H3_d"],
                    r["H3_ci"],
                    r["H3_ok"],
                    r["H4_d"],
                    r["H4_ci"],
                    r["H4_ok"],
                )
            )
    # AUC fuzji per reżim (do kolumn liczbowych)
    import pandas as pd

    auc = {}
    for pat in sorted(RESULTS.glob("r15_*_perseed.csv")):
        try:
            d = pd.read_csv(pat)
        except Exception:
            continue
        if "detector" not in d.columns or "auc" not in d.columns:
            continue
        for det in ("compa", "ctx", "gnn", "fusion_oof", "rank_fusion"):
            g = d[d.detector == det]
            if len(g):
                key = None
                if "mode" in d.columns:
                    key = f"{d['mode'].iloc[0]}/{d['regime'].iloc[0]}"
                elif "dataset" in d.columns:
                    ds = {
                        "college": "CollegeMsg",
                        "eu_temporal": "email-Eu-core",
                        "enron": "Enron",
                    }.get(d["dataset"].iloc[0], d["dataset"].iloc[0])
                    key = f"{ds}/{d['rezym'].iloc[0]} ({d['timing'].iloc[0]})"
                if key:
                    auc.setdefault(key, {})[det] = float(g.auc.mean())
    lines = []
    for regime, best, n, h3d, h3ci, h3ok, h4d, h4ci, h4ok in rows:
        regime = regime.replace("_", "\\_")
        a = auc.get(regime, {})
        b_auc = a.get(best)
        b_auc = f"{b_auc:.2f}" if b_auc is not None else "--"
        f_oof = a.get("fusion_oof", "")
        f_rank = a.get("rank_fusion", "")
        f_oof = f"{f_oof:.2f}" if f_oof != "" else "--"
        f_rank = f"{f_rank:.2f}" if f_rank != "" else "--"
        v3 = "yes" if h3ok == "True" else "no"
        lines.append(
            f"{regime} & {n} & {best} {b_auc} & {f_oof} & {f_rank} & "
            f"$\\Delta${float(h3d):+.3f} {h3ci} [{'yes' if h3ok == 'True' else 'no'}] & "
            f"$\\Delta${float(h4d):+.3f} {h4ci} [{'yes' if h4ok == 'True' else 'no'}] \\\\"
        )
    (OUT / "tab_fusion.tex").write_text("\n".join(lines), encoding="utf-8")
    print("ok: tab_fusion.tex")


if __name__ == "__main__":
    detectors()
    stealth()
    baselines()
    realgraphs()
    realgraphs_sampled()
    sweep()
    labelnoise()
    enronsplit()
    fabrication()
    inv1()
    baselines_b()
    errors()
    ablation()
    ties()
    topo()
    susc()
    content()
    incident()
    permci()
