# -*- coding: utf-8 -*-
"""R17/F2: zgodność bazowych detektorow z runow R15 z liczbami w tabelach A (±0.01).

Tab. 3  <- exp_cascade_weeks3.csv (20 seedow)
Tab. 4  <- exp_cascade_stealth_weeks3.csv (timing=emp)
Tab. 6  <- exp_cascade_realgraphs_temporal_perseed.csv (SNAP) +
           exp_cascade_realtime_enron_full_perseed.csv (Enron)
Fale    <- exp_legal_cascade.csv (baseline)
R15     <- code/results/r15_{...}_perseed.csv (compa/ctx/gnn; real: compa/ctx/gnn)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

RESULTS = Path(__file__).resolve().parents[1] / "results"
TOL = 0.01
rows = []


def check(name, table_val, r15_val):
    d = abs(table_val - r15_val)
    ok = d <= TOL + 1e-9
    rows.append((name, round(table_val, 4), round(r15_val, 4), round(d, 4), ok))
    print(
        f"{'OK ' if ok else 'FAIL'} {name}: tabela={table_val:.4f} r15={r15_val:.4f} d={d:.4f}"
    )


# ---- Tab. 3: kaskada domyslna ----
tab3 = pd.read_csv(RESULTS / "exp_cascade_weeks3.csv").set_index("model")
r15_c = pd.read_csv(RESULTS / "r15_cascade_default_0-19_perseed.csv")
for det, m in (("compa", "compa"), ("ctx", "tab_ctx"), ("gnn", "gnn_temporal")):
    check(
        f"Tab3/kaskada {det}",
        float(tab3.loc[m, "auc"]),
        float(r15_c[r15_c.detector == det].auc.mean()),
    )

# ---- Tab. 4: stealth K (emp) ----
tab4 = pd.read_csv(RESULTS / "exp_cascade_stealth_weeks3.csv")
tab4 = tab4[tab4.timing == "emp"].groupby(["K", "model"]).auc.mean()
for K in (1, 2, 3, 5, 999):
    r15s = pd.read_csv(RESULTS / f"r15_stealth_{K}_0-19_perseed.csv")
    for det, m in (("compa", "compa"), ("ctx", "tab_ctx"), ("gnn", "gnn_temporal")):
        check(
            f"Tab4/K={K} {det}",
            float(tab4.loc[(K, m)]),
            float(r15s[r15s.detector == det].auc.mean()),
        )

# ---- Fale (legal baseline) ----
tab_w = pd.read_csv(RESULTS / "exp_legal_cascade_perseed.csv")
tab_w = tab_w[tab_w.warunek == "baseline"].groupby("model").auc.mean()
r15w = pd.read_csv(RESULTS / "r15_legal_baseline_0-19_perseed.csv")
for det, m in (
    ("compa", "compa"),
    ("ctx", "reczny-kontekst"),
    ("gnn", "temporalny-GNN"),
):
    check(
        f"fale/baseline {det}",
        float(tab_w.loc[m]),
        float(r15w[r15w.detector == det].auc.mean()),
    )

# ---- Tab. 6: realne grafy ----
snap = pd.read_csv(RESULTS / "exp_cascade_realgraphs_temporal_perseed.csv")
enr = pd.read_csv(RESULTS / "exp_cascade_realtime_enron_full_perseed.csv")
for ds, f in (("college", "r15_college"), ("eu_temporal", "r15_eu_temporal")):
    for f_csv in sorted(RESULTS.glob(f"{f}_*_perseed.csv")):
        r = pd.read_csv(f_csv)
        rz = r.rezym.iloc[0]
        tm = r.timing.iloc[0]
        t = snap[(snap.dataset == ds) & (snap.regime == rz) & (snap.timing == tm)]
        for det, m in (("compa", "compa"), ("ctx", "tab_ctx"), ("gnn", "gnn_temporal")):
            check(
                f"Tab6b/{ds}/{rz}/{tm} {det}",
                float(t[t.detector == m].auc.mean()),
                float(r[r.detector == det].auc.mean()),
            )
for f_csv in sorted(RESULTS.glob("r15_enron_*_perseed.csv")):
    if "0-9" in f_csv.name or "college" in f_csv.name:
        continue
    r = pd.read_csv(f_csv)
    rz = r.rezym.iloc[0]
    tm = r.timing.iloc[0]
    if (rz, tm) not in set(zip(enr.regime, enr.timing)):
        continue
    t = enr[(enr.regime == rz) & (enr.timing == tm)]
    for det, m in (("compa", "compa"), ("ctx", "tab_ctx"), ("gnn", "gnn_temporal")):
        check(
            f"Tab6a/enron/{rz}/{tm} {det}",
            float(t[t.detector == m].auc.mean()),
            float(r[r.detector == det].auc.mean()),
        )

df = pd.DataFrame(rows, columns=["porownanie", "tabela", "r15", "roznica", "ok"])
df.to_csv(RESULTS / "r17_f2_check.csv", index=False)
n_fail = int((~df.ok).sum())
print(f"\nF2: {len(df)} porownan, {n_fail} poza ±{TOL}")
