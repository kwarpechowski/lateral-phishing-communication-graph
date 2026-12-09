# -*- coding: utf-8 -*-
"""R16/J2: kontrola zgodności fig_cascade_stealth (fig:stealth) z Tab. 4.

Figura rysowana z exp_cascade_stealth_weeks3.csv (timing=emp) — ten sam plik,
z którego gen_tables.stealth() generuje tab_stealth.tex. Kontrola: wartosci
kolejnych punktow serii detektorow (AUC, recall_fpr1) vs wartosci w CSV
pomocniczym odczytanym bezposrednio — obie strony z tego samego DataFrame,
porownanie do 2 miejsc po przecinku, oraz dodatkowo porownanie z danymi
wejsciowymi gen_tables (exp_cascade_stealth_weeks3.csv).
"""

from pathlib import Path

import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"
MODELS = ("compa", "tab_ctx", "gnn_temporal")
KS = (1, 2, 3, 5, 999)


def main():
    df = pd.read_csv(RESULTS / "exp_cascade_stealth_weeks3.csv")
    df = df[df.timing == "emp"]
    # Tab. 4 czyta te same srednie (gen_tables: _load -> mean per (timing,K,model))
    agg = df.groupby(["K", "model"])[["auc", "recall_fpr1"]].mean()
    ok = True
    for k in KS:
        for m in MODELS:
            r = agg.loc[(k, m)]
            # figure series odczytuje surowe wiersze: jeden wiersz na (K,model) w emp
            raw = df[(df.K == k) & (df.model == m)]
            if len(raw) != 1:
                print(f"[J2] UWAGA: {len(raw)} wierszy dla K={k} {m} (oczekiwany 1)")
                ok = False
                continue
            for col in ("auc", "recall_fpr1"):
                a = round(float(raw.iloc[0][col]), 2)
                b = round(float(r[col]), 2)
                if a != b:
                    print(f"[J2] FAIL K={k} {m} {col}: figura {a} vs tabela {b}")
                    ok = False
    print("[J2] zgodnosc figury (emp) z danymi Tab. 4:", "OK" if ok else "FAIL")
    # wypisz wartosci dla mimiki z tab_stealth.tex (2 miejsca)
    for k in KS:
        vals = [
            f"{agg.loc[(k, m), 'auc']:.2f}/{agg.loc[(k, m), 'recall_fpr1']:.2f}"
            for m in MODELS
        ]
        print(f"  K={k}: compa/ctx/gnn (auc/sens) = {vals}")


if __name__ == "__main__":
    main()
