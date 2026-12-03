# -*- coding: utf-8 -*-
"""R16/I: kanoniczne metryki incydentowe dla A (tab:incident) — ZASTĘPUJE r14_incident.py.

Zasady (R16, ustalone z góry):
* Prog budzetu kalibrowany na ruchu legalnym POŁĄCZONYM z 20 seedów danego reżimu
  (dumpy są tylko z tygodnia ataku; >=1000 wiadomości) — "kalibracja na porównywalnych
  organizacjach".
* Remisy na progu (COMPA w K=1 ma ~2% odrębnych wyników) liczone jako WARTOŚĆ
  OCZEKIWANA: p_tie = (budżet_liczba − #legalnych_powyżej) / #legalnych_na_progu
  (na puli). Kampania: wykryta=1 gdy ma zdarzenie > prog; p_tie gdy jej maksimum
  równa się progowi. Bez RNG, deterministycznie.
* Faktyczny odsetek fałszywych alarmów na 1000 (średnia po seedach) zapisany w CSV;
  Budżet spełniony dokładnie w wartości oczekiwanej (próg frakcyjny).
* Czas do alarmu: mediana po kampaniach wykrytych OSTRZE (score > prog) w seedzie,
  potem mediana po seedach (kubełka 6h).

Wejście: code/results/scores/{cascade_default,stealth_{K},legal_{regime}}_seed*.parquet
(detektory bazowe: score_compa / score_ctx / score_gnn — pełnotygodniowe wyniki
detektorów z R14, wariant default).
Wyjście: code/results/a_incident.csv (mode,regime,detector,budget,detected_frac,
fp_rate_per_1000,med_time_buckets,na).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parents[1]
SCORES = CODE / "results" / "scores"
OUT = CODE / "results" / "a_incident.csv"
BUDGETS = (1, 5, 10)
DETS = ("compa", "ctx", "gnn")
REGIMES = {
    ("cascade", "default"): "cascade_default_seed*.parquet",
    ("stealth", "1"): "stealth_1_seed*.parquet",
    ("stealth", "2"): "stealth_2_seed*.parquet",
    ("stealth", "3"): "stealth_3_seed*.parquet",
    ("stealth", "5"): "stealth_5_seed*.parquet",
    ("stealth", "999"): "stealth_999_seed*.parquet",
    ("legal", "baseline"): "legal_baseline_seed*.parquet",
    ("legal", "legal-hard"): "legal_legal-hard_seed*.parquet",
    ("legal", "stealth"): "legal_stealth_seed*.parquet",
}


def load(regime_glob):
    per_seed = []
    for f in sorted(SCORES.glob(regime_glob)):
        d = pd.read_parquet(f)
        if "score_compa" not in d.columns:
            continue
        per_seed.append(d)
    return per_seed


def calibrate(scores, budget):
    """Prog o FRAKCYJNYM budzecie, wariant oczekiwany (R16/poprawka 2).

    k = budget/1000 * N legalnych (np. 1.27 przy N=1270). Schodzimy po
    odrębnych wartościach malejąco: wartość v odpala w całości, dopóki
    zmieści się w budżecie; pierwsza wartość, która już się nie mieści,
    odpala z prawdopodobieństwem p = (k − już_rozdysponowane)/n_v.
    Zwraca (v, p): zdarzenie odpala pewnie przy score > v, z p przy == v.
    E[#alarmow] = k dokladnie — regula 1.5x budzetu i n/a przestaja byc
    potrzebne.
    """
    s = np.sort(np.asarray(scores))[::-1]
    k = budget / 1000.0 * len(s)
    expected = 0.0
    for v in np.unique(s)[::-1]:
        n_v = int((s == v).sum())
        if expected + n_v <= k + 1e-12:
            expected += n_v
            continue
        p = (k - expected) / n_v
        return float(v), min(1.0, max(0.0, p))
    # budzet >= liczba legalnych: wszystko odpala
    return float(s[-1]), 1.0


def main():
    rows = []
    for (mode, regime), pat in REGIMES.items():
        per_seed = load(pat)
        if len(per_seed) < 20:
            print(f"[skip] {mode}/{regime}: {len(per_seed)} dumpow < 20")
            continue
        legal_pool = np.concatenate(
            [d[d.label == 0].score_compa.to_numpy() for d in per_seed]
        )
        for det in DETS:
            pool_det = np.concatenate(
                [d[d.label == 0][f"score_{det}"].to_numpy() for d in per_seed]
            )
            # R16/poprawka: prog per-seed tam, gdzie seed ma >=1000 legalnych
            # (skala wynikow GNN rozni sie miedzy modelami z roznych seedow —
            # wspolny prog zanzal GNN: 0 FP w 15/20 seedow). Pula tylko przy
            # kilkudziesieciu/kilkuset legalnych (stealth K<=5).
            n_legal = [int((d.label == 0).sum()) for d in per_seed]
            per_seed_thr = float(np.median(n_legal)) >= 1000
            for b in BUDGETS:
                det_frac, fps, times = [], [], []
                for d in per_seed:
                    s = d[f"score_{det}"].to_numpy()
                    lab = d.label.to_numpy()
                    cids = d.cascade_id.to_numpy()
                    bk = d.bucket.to_numpy()
                    ben = s[lab == 0]
                    if per_seed_thr:
                        thr, p_tie = calibrate(ben, b)
                    else:
                        thr, p_tie = calibrate(pool_det, b)
                    n_above = int((ben > thr).sum())
                    n_tie = int((ben == thr).sum())
                    fps.append((n_above + p_tie * n_tie) / max(1, len(ben)) * 1000)
                    camps = pd.unique(cids[lab == 1])
                    val, tm = [], []
                    for c in camps:
                        m = np.where((cids == c) & (lab == 1))[0]
                        m = m[np.argsort(bk[m])]
                        sc = s[m]
                        if (sc > thr).any():
                            val.append(1.0)
                            tm.append(bk[m][np.where(sc > thr)[0][0]] - bk[m][0])
                        elif (sc == thr).any():
                            val.append(p_tie)
                        else:
                            val.append(0.0)
                    det_frac.append(np.mean(val) if val else np.nan)
                    times.append(np.median(tm) if tm else np.nan)
                fp_rate = float(np.mean(fps))
                rows.append(
                    (
                        mode,
                        regime,
                        det,
                        b,
                        "per-seed" if per_seed_thr else "pooled",
                        round(float(np.mean(det_frac)), 4),
                        round(fp_rate, 2),
                        round(float(np.nanmedian(times)), 1) if times else "",
                    )
                )
                print(
                    f"{mode}/{regime} {det} b={b}: det={np.mean(det_frac):.3f} "
                    f"fp={fp_rate:.2f}/1000 med_t={rows[-1][5]}",
                    flush=True,
                )

        # R17: fuzja (dumpy oof — score na CALYM tygodniu ataku: fusion_week =
        # LR na rangach OOF na tr / LR na rangach pelnych na te; te same reguly progu).
        oof_pat = pat.replace("cascade_default", "cascade_oof_default")
        if mode != "cascade":
            oof_pat = pat.replace(f"{mode}_", f"{mode}_oof_")
        oof_files = sorted(SCORES.glob(oof_pat))
        if (
            len(oof_files) >= 20
            and "score_fusion_week" in pd.read_parquet(oof_files[0]).columns
        ):
            per_seed_o = [pd.read_parquet(f) for f in oof_files]
            for det, col in (
                ("fusion_oof", "score_fusion_week"),
                ("rank_fusion", "score_rank_fusion_week"),
            ):
                pool_det = np.concatenate(
                    [d[d.label == 0][col].to_numpy() for d in per_seed_o]
                )
                n_legal = [int((d.label == 0).sum()) for d in per_seed_o]
                per_seed_thr = float(np.median(n_legal)) >= 1000
                for b in BUDGETS:
                    det_frac, fps, times = [], [], []
                    for d in per_seed_o:
                        s = d[col].to_numpy()
                        lab = d.label.to_numpy()
                        cids = d.cascade_id.to_numpy()
                        bk = d.bucket.to_numpy()
                        ben = s[lab == 0]
                        if per_seed_thr:
                            thr, p_tie = calibrate(ben, b)
                        else:
                            thr, p_tie = calibrate(pool_det, b)
                        n_above = int((ben > thr).sum())
                        n_tie = int((ben == thr).sum())
                        fps.append((n_above + p_tie * n_tie) / max(1, len(ben)) * 1000)
                        camps = pd.unique(cids[lab == 1])
                        val, tm = [], []
                        for c in camps:
                            m = np.where((cids == c) & (lab == 1))[0]
                            m = m[np.argsort(bk[m])]
                            sc = s[m]
                            if (sc > thr).any():
                                val.append(1.0)
                                tm.append(bk[m][np.where(sc > thr)[0][0]] - bk[m][0])
                            elif (sc == thr).any():
                                val.append(p_tie)
                            else:
                                val.append(0.0)
                        det_frac.append(np.mean(val) if val else np.nan)
                        times.append(np.median(tm) if tm else np.nan)
                    fp_rate = float(np.mean(fps))
                    rows.append(
                        (
                            mode,
                            regime,
                            det,
                            b,
                            "per-seed" if per_seed_thr else "pooled",
                            round(float(np.mean(det_frac)), 4),
                            round(fp_rate, 2),
                            round(float(np.nanmedian(times)), 1) if times else "",
                        )
                    )
                    print(
                        f"{mode}/{regime} {det} b={b}: det={np.mean(det_frac):.3f} "
                        f"fp={fp_rate:.2f}/1000 med_t={rows[-1][5]}",
                        flush=True,
                    )
    pd.DataFrame(
        rows,
        columns=[
            "mode",
            "regime",
            "detector",
            "budget",
            "calibration",
            "detected_frac",
            "fp_rate_per_1000",
            "med_time_buckets",
        ],
    ).to_csv(OUT, index=False)
    print("->", OUT)


if __name__ == "__main__":
    main()
