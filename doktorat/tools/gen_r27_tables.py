"""Tabele rozprawy po przebiegach naprawczych R27 (code/results/r27_*.csv, R27_RESULTS.md).

R27 przelicza tylko to, czego dotyczyly trzy bledy, wiec czesc kolumn pochodzi z R20/R24 (detektory,
ktorych blad nie dotyczyl). Uklad tabel grafow realnych i fuzji jak w gen_r24_tables.py.

Uruchom z katalogu doktorat/: python tools/gen_r27_tables.py -> tables_a/tab_r27_*.tex
"""

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_r24_tables as G  # noqa: E402

RES, OUT, f = G.RES, G.OUT, G.f


def read(name, **k):
    return pd.read_csv(RES / name, **k)


def write(name, rows):
    (OUT / f"{name}.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")


# ---- grafy realne: Enron w calosci z R27 (bez kopii), SNAP: tablicowe z R24, GNN z R27 ----
r24, r27 = G.per, read("r27_real_perseed.csv")
per = pd.concat([r27, r24[(r24.dataset != "enron") & (r24.detector != "gnn_temporal")]], ignore_index=True)
G.per = per
diag = per.groupby(["dataset", "rezym", "order", "variant"], as_index=False)[["probe", "inactive_share"]].mean()
G.tab_main(["enron"], "tab_r27_enron.tex")
G.tab_main(["college", "eu_temporal"], "tab_r27_snap.tex")
_write = G.write
_csv = pd.read_csv
G.write = lambda name, rows: _write(name.replace("r24", "r27"), rows)
pd.read_csv = lambda p, *a, **k: diag if str(p).endswith("r24_diag.csv") else _csv(p, *a, **k)
G.tab_2x2()
G.tab_ctrl()
pd.read_csv = _csv
G.fus = read("r27_fusion_perseed.csv", dtype={"rezym": str})
G.tab_fusion()
G.write = _write

# ---- hierarchia przy trzech podzialach: tablicowe z R20, GNN z R27 ----
old = read("r20_hier_full.csv").set_index(["split", "model"])
new = read("r27_hier_summary.csv").set_index(["split", "detector"])
rows = []
for lab, m in [("czas (kontrola)", "time_only"), ("kontekst ręczny", "tab_ctx"), ("1-hop", "tab_1hop"),
               ("GNN statyczny", "gnn_static"), ("GNN temporalny", "gnn_temporal"), ("COMPA", "compa")]:
    cells = [lab]
    for split in ("victim", "cascade", "joint"):
        if m.startswith("gnn"):
            cells += [f(new.loc[(split, m), "auc"]), f(new.loc[(split, m), "sens"])]
        else:
            cells += [f(old.loc[(split, m), "auc"]), f(old.loc[(split, m), "recall_fpr1"])]
    rows.append(" & ".join(cells) + r" \\")
write("tab_r27_hier", rows)

# ---- uprzaz skryta przy podziale rozlacznym: kolumna GNN i wiersze blast (det, emp) z R27 ----
st = read("r27_stealth_summary.csv").set_index(["timing", "K", "split", "detector"])
hj = new.loc[("joint", "gnn_temporal"), "auc"]
rows, timing = [], None
for line in (OUT / "tab_r20_auc.tex").read_text(encoding="utf-8").splitlines():
    c = [x.strip() for x in line.rstrip("\\ ").split("&")]
    if len(c) == 8 and c[0] in ("det", "emp"):
        K = 999 if c[1] == "blast" else int(re.sub(r"\D", "", c[1]))
        c[4] = f(st.loc[(c[0], K, "joint", "gnn_temporal"), "auc"])
        if K == 999:
            for i, d in ((2, "time_only"), (3, "tab_ctx"), (5, "compa"), (6, "compa_w")):
                c[i] = f(st.loc[(c[0], K, "joint", d), "auc"])
            att = read("r27_stealth_perseed.csv")
            att = att[(att.timing == c[0]) & (att.K == 999) & (att.split == "joint") & (att.detector == "compa")]
            c[7] = f"${att.att_test.mean():.0f}$"
        line = " & ".join(c) + r" \\"
    elif len(c) == 8 and c[0] == "emp2":
        c[0] = r"emp2$^{\dagger}$"
        line = " & ".join(c) + r" \\"
    elif c[0] == "hierarchia":
        c[4] = f(hj)
        line = " & ".join(c) + r" \\"
    rows.append(line)
write("tab_r27_auc", rows)

# ---- alarmy na pelnych kampaniach ----
inc = read("r27_incident_summary.csv", dtype={"regime": str}).set_index(
    ["threshold", "regime", "detector", "budget"])
REG = [("default", "kaskada domyślna"), ("1", "skryty $K{=}1$"), ("2", "skryty $K{=}2$"),
       ("3", "skryty $K{=}3$"), ("999", "skryty blast")]
DETS = ["compa", "ctx", "gnn", "rank_mean", "time_only"]
write("tab_r27_incident", [
    " & ".join([lab] + [f(inc.loc[("per_run", r, d, 1), "share"]) for d in DETS]
               + [f"${inc.loc[('per_run', r, 'compa', 1), 'campaigns']:.0f}$"]) + r" \\" for r, lab in REG])
rows = []
for r, lab in REG:
    for i, (th, tl) in enumerate((("per_run", "w przebiegu"), ("pooled", "łączony"))):
        rows.append(" & ".join([lab if i == 0 else "", tl]
                               + [f(inc.loc[(th, r, d, b), "share"]) for b in (1, 10) for d in DETS[:4]]) + r" \\")
    if r != "999":
        rows.append(r"\addlinespace")
write("tab_r27_cells", rows)

# ---- fan-out, szum, nowe organizacje ----
PANEL = ["COMPA", "hopper", "reczny-kontekst", "temporalny-GNN", "time_only"]


def panel(name, csv, key, values, labels):
    s = read(csv).set_index(["split", key, "detector"])
    write(name, [" & ".join([lab] + [f(s.loc[("joint", v, d), "auc"]) for d in PANEL]
                            + [f(s.loc[("victim", v, "temporalny-GNN"), "auc"])]) + r" \\"
                 for v, lab in zip(values, labels)])


panel("tab_r27_fanout", "r27_fanout_summary.csv", "fanout", [1, 2, 3, 5],
      ["$1$ (pojedynczy odbiorca)", "$2$", "$3$", "$5$"])
panel("tab_r27_noise", "r27_noise_summary.csv", "noise", [0.0, 0.05, 0.1, 0.2],
      [r"$0\%$", r"$5\%$", r"$10\%$", r"$20\%$"])
s = read("r27_org_summary.csv").set_index(["split", "scale", "detector"])
D = ["gnn_temporal", "tab_ctx", "compa", "time_only"]
write("tab_r27_org", [
    " & ".join([lab] + [f(s.loc[("joint", v, d), "auc"]) for d in D]
               + [f(s.loc[("joint", v, d), "sens"], 3) for d in D[:3]]) + r" \\"
    for v, lab in ((0, "$19$"), (240, "$30$"), (1600, "$200$"))])

# ---- gestosc tla przy obu podzialach ----
s = read("r27_dens_summary.csv").set_index(["K", "bg", "split", "detector"])
rows = []
for d, lab in (("compa", "COMPA"), ("tab_ctx", "kontekst ręczny"), ("time_only", "numer kubełka")):
    rows.append(" & ".join([lab] + [f(s.loc[(K, bg, sp, d), "auc"]) for sp in ("victim", "joint")
                                    for K in (2, 3) for bg in ("ratio:3", "ratio:30")]) + r" \\")
write("tab_r27_dens", rows)
