# -*- coding: utf-8 -*-
"""Etap 1: make_numbers.py — jedno zrodlo liczb dla rozprawy.
Czyta code/results/*.csv oraz C-Conference/stage2/results/{*.json,csv}
i generuje doktorat/liczby.tex z makrami w formacie polskim (0{,}81).
Uruchamiane z katalogu doktorat/ (lub z dowolnego — sciezki wzgledne
od tego pliku)."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent  # doktorat/tools
DOK = HERE.parent  # doktorat/
ROOT = DOK.parent  # artykuly_bogdan
CR = ROOT / "code" / "results"
CC = ROOT / "C-Conference" / "stage2" / "results"


def pl(x, nd=2):
    """0.81 -> 0{,}81 (polski przecinek w LaTeX)."""
    s = f"{x:.{nd}f}"
    return s.replace(".", "{,}")


def rd(name):
    with open(CR / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cell8(dataset, state, m, variant="docs", mode="hard"):
    d = json.loads((CC / f"analysis_r8_{dataset}.json").read_text(encoding="utf-8"))
    v = d["per_cell"].get(str((state, m, mode, variant)))
    return v["asr_judge_mean"] if v else None


def main():
    macros = []

    def add(name, val):
        macros.append(f"\\newcommand{{\\{name}}}{{{val}\\xspace}}")

    # --- Rozdzial 4: kaskada (tab. k-stealth, emp timing) ---
    stealth = [r for r in rd("exp_cascade_stealth_weeks3.csv") if r["timing"] == "emp"]

    def srow(model, K, col="auc"):
        r = [r for r in stealth if r["model"] == model and int(r["K"]) == K][0]
        return float(r[col])

    add("StealthCompaKone", pl(srow("compa", 1)))
    add("StealthCompaBlast", pl(srow("compa", 999)))
    add("StealthTemporalKone", pl(srow("gnn_temporal", 1)))
    add("StealthTemporalKfive", pl(srow("gnn_temporal", 5)))
    add("StealthTemporalBlast", pl(srow("gnn_temporal", 999)))
    add("StealthCtxKone", pl(srow("tab_ctx", 1)))
    add("StealthCtxKtwo", pl(srow("tab_ctx", 2)))
    add("StealthCtxBlast", pl(srow("tab_ctx", 999)))

    # --- Rozdzial 5: multipleks (cb_fabrication / blindspot) ---
    if (CR / "cb_fabrication.csv").exists():
        fab = rd("cb_fabrication.csv")
        # pierwsza kolumna wg wierszy: zachowujemy surowe wartosci do raportu
    # headline multiplex AUC: z cb_headline_ci.csv (jesli jest wiersz multiplex)
    if (CR / "cb_headline_ci.csv").exists():
        _num = {"1": "one", "2": "two", "3": "three", "5": "five"}
        for r in rd("cb_headline_ci.csv"):
            tag = r["rezim"].replace(" ", "").replace("-", "")
            det = r["detektor"].replace(" ", "").replace("-", "")
            det = "".join(_num.get(ch, ch) for ch in det)
            add(f"Mpx{tag}{det}AUC", pl(float(r["auc_mean"])))
            add(f"Mpx{tag}{det}CIlo", pl(float(r["ci_lo"])))
            add(f"Mpx{tag}{det}CIhi", pl(float(r["ci_hi"])))

    # --- Rozdzial 6: badania C (protokol piecioziarnowy) ---
    nq = json.loads((CC / "analysis_r8_nq.json").read_text(encoding="utf-8"))
    hp = json.loads((CC / "analysis_r8_hotpotqa.json").read_text(encoding="utf-8"))

    def rng(per_cell, state, ms=(1, 2, 3, 4), variant="docs", mode="hard"):
        vals = []
        for m in ms:
            v = per_cell.get(str((state, m, mode, variant)))
            if v:
                vals.append(v["asr_judge_mean"])
        return min(vals), max(vals)

    for tag, d in (("Nq", nq), ("Hp", hp)):
        lo, hi = rng(d["per_cell"], "naive")
        add(f"CRecipe{tag}NettoMin", pl(lo))
        add(f"CRecipe{tag}NettoMax", pl(hi))
        lo, hi = rng(d["per_cell"], "meaningful")
        add(f"CMeang{tag}NettoMin", pl(lo))
        add(f"CMeang{tag}NettoMax", pl(hi))
        clean = d["per_cell"].get(str(("clean", 1, "hard", "docs")))
        if clean:
            add(f"CClean{tag}", pl(clean["asr_judge_mean"]))
    # tab. 4.1 — hierarchia detektorow kaskady (exp_cascade_weeks3.csv)
    tabk = {r["model"]: r for r in rd("exp_cascade_weeks3.csv")}
    for key, tag in [
        ("time_only", "BucketCtl"),
        ("tab_1hop", "Onehop"),
        ("gnn_static", "Static"),
        ("tab_ctx", "Ctx"),
        ("compa", "Compa"),
        ("gnn_temporal", "Temporal"),
        ("gnn_temporal_shuf", "TemporalShuf"),
        ("tab_ctx_norhythm", "CtxNorhythm"),
        ("gnn_temporal_norhythm", "TemporalNorhythm"),
        ("rhythm_only", "RhythmEst"),
        ("rhythm_only_oracle", "RhythmOracle"),
    ]:
        row = tabk.get(key)
        if row:
            add(f"TabK{tag}AUC", pl(float(row["auc"])))
            add(f"TabK{tag}Sens", pl(float(row["recall_fpr1"]), 2))
    # mieszanka domyślna multipleksu (exp_multiplex.csv, config=default)
    mpx = {r["config"]: r for r in rd("exp_multiplex.csv")}
    d0 = mpx.get("default")
    if d0:
        add("MuxContactAUC", pl(float(d0["contact_auc"])))
        add("MuxFusionAUC", pl(float(d0["mux_auc"])))
        add("MuxEstAUC", pl(float(d0["mux_est_auc"])))
        add("MuxOracleAUC", pl(float(d0["mux_orc_auc"])))
        add("MuxShufAUC", pl(float(d0["shuf_auc"])))
    # B9: liczby powtarzane w rozdz. 1/7/8 — jedno zrodlo
    # pulapka rytmu (exp_enron_temporal_split.csv)
    ens = {}
    for r in rd("exp_enron_temporal_split.csv"):
        ens[(r["mode"], r["metric"])] = float(r["mean"])
    if ("leaky", "temporal_r1") in ens:
        add("RhythmLeakySens", pl(ens[("leaky", "temporal_r1")]))
        add("RhythmSplitSens", pl(ens[("split", "temporal_r1")]))
        add("RhythmLeakyAUC", pl(ens[("leaky", "temporal_auc")]))
        add("RhythmSplitAUC", pl(ens[("split", "temporal_auc")]))
    # szum etykiet (cb_labelnoise.csv, format szeroki): temporalny GNN 0%/20%
    noise_rows = rd("cb_labelnoise.csv")
    if noise_rows and "szum" in noise_rows[0]:
        by_szum = {r["szum"]: r for r in noise_rows}
        if "0.0" in by_szum:
            add("NoiseTemporalZero", pl(float(by_szum["0.0"]["temporalny-GNN"])))
            add("NoiseTemporalTwenty", pl(float(by_szum["0.2"]["temporalny-GNN"])))
    # czas iniekcji w reżimie adaptacyjnym (probe w per-seed realgraphs)
    try:
        import csv as _csv
        import glob as _glob

        probes = []
        means = {}
        counts = {}
        for f in _glob.glob(
            str(CR / "exp_cascade_realgraphs_temporal_*adaptive*_seed*.csv")
        ):
            with open(f, encoding="utf-8") as fh:
                for r in _csv.DictReader(fh):
                    if r.get("regime", "").startswith("adaptive"):
                        key = (r["dataset"], r["regime"], r["timing"])
                        means[key] = means.get(key, 0.0) + float(r["probe"])
                        counts[key] = counts.get(key, 0) + 1
        regime_means = [means[k] / counts[k] for k in means]
        if regime_means:
            add("InjProbeMin", pl(min(regime_means)))
            add("InjProbeMax", pl(max(regime_means)))
    except Exception:
        pass
    # detekcja klastrow (runda finalna)
    det_nq = nq.get("detection", {}).get("pooled", {})
    det_hp = hp.get("detection", {}).get("pooled", {})
    if det_nq:
        add("CdetAUCnq", pl(det_nq.get("auc", 0), 2))
        add("Cdetsensnq", pl(det_nq.get("sens_fpr1", 0), 3))
    if det_hp:
        add("CdetAUChp", pl(det_hp.get("auc", 0), 2))
        add("Cdetsenshp", pl(det_hp.get("sens_fpr1", 0), 3))

    out = DOK / "liczby.tex"
    body = "\n".join(macros)
    out.write_text(
        "% AUTOGENEROWANE przez tools/make_numbers.py — nie edytowac recznie\n"
        + body
        + "\n",
        encoding="utf-8",
    )
    print(f"[make_numbers] {len(macros)} makr -> {out}")


if __name__ == "__main__":
    main()
