"""Tabele dodatku C z przebiegow kontrolnych R18 (code/results, R18_RESULTS.md).

Uruchom z katalogu doktorat/: python tools/gen_r18_tables.py -> tables_a/tab_r18_*.tex
Wszystkie liczby pochodza z plikow wynikow; nic nie jest przepisywane recznie.
"""

from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parents[2] / "code" / "results"
OUT = Path(__file__).resolve().parents[1] / "tables_a"


def f(x, d=2):
    if pd.isna(x):
        return "---"
    s = f"{x:.{d}f}".replace(".", "{,}")
    return f"${s}$"


def ci(est, lo, hi):
    return f"{f(est)} [{f(lo)}; {f(hi)}]".replace("$ [$", " [").replace("$; $", "; ").replace("$]", "]$")


def kl(k):
    return "blast" if int(k) == 999 else f"$K{{=}}{int(k)}$"


def tab_a():
    p = pd.read_csv(RES / "r18_stealth_perseed.csv")
    d = pd.read_csv(RES / "r18_stealth_diag.csv")
    auc = p.groupby(["bg_mode", "timing", "K", "model"]).auc.mean().unstack("model")
    dg = d.groupby(["bg_mode", "timing", "K"]).mean(numeric_only=True)
    rows = []
    for bg, t, lab in (("ratio:3", "det", "det"), ("ratio:3", "emp", "emp (dotychczasowy)"),
                       ("ratio:3", "emp_g0", "emp\\_g0"), ("ratio:3", "emp2", "emp2")):
        for K in (2, 3, 5):
            a, g = auc.loc[(bg, t, K)], dg.loc[(bg, t, K)]
            rows.append(" & ".join([lab, kl(K), f(a["gnn_temporal"]), f(a["tab_ctx"]), f(a["compa"]),
                                    f(a["time_only"]), f(g["ks_attack_week"]),
                                    f(g["prevalence_attack_week"]), f(g["n_dropped"], 0)]) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r18_a.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")
    sh = d[d.bg_mode == "legacy"].groupby(["timing", "K"])[["wrap_share", "same_bucket_share"]].mean()
    r = []
    for t in ("det", "emp"):
        r.append(" & ".join([f"{t}: w~kubełku infekcji"] + [f(100 * sh.loc[(t, K), "same_bucket_share"], 0) + "\\%"
                                                             for K in (1, 2, 3, 5, 999)]) + " \\\\")
        r.append(" & ".join([f"{t}: zawinięte"] + [f(100 * sh.loc[(t, K), "wrap_share"], 1) + "\\%"
                                                   for K in (1, 2, 3, 5, 999)]) + " \\\\")
    (OUT / "tab_r18_shares.tex").write_text("\n".join(r), encoding="utf-8")


def tab_b():
    p = pd.read_csv(RES / "r18_stealth_perseed.csv")
    d = pd.read_csv(RES / "r18_stealth_diag.csv")
    auc = p.groupby(["bg_mode", "timing", "K", "model"]).auc.mean().unstack("model")
    r1 = p.groupby(["bg_mode", "timing", "K", "model"]).recall_fpr1.mean().unstack("model")
    dg = d.groupby(["bg_mode", "timing", "K"]).mean(numeric_only=True)
    rows = []
    for t in ("det", "emp2"):
        for bg, lab in (("ratio:3", "$\\times3$"), ("ratio:10", "$\\times10$"), ("ratio:30", "$\\times30$"),
                        ("fixed", "stałe")):
            for K in (2, 3):
                a, g = auc.loc[(bg, t, K)], dg.loc[(bg, t, K)]
                c = r1.loc[(bg, t, K)]
                rows.append(" & ".join([t, lab, kl(K), f(g["bg_per_bucket_attack_week"], 0),
                                        f(a["gnn_temporal"]), f(a["tab_ctx"]), f(a["compa"]),
                                        f(c["gnn_temporal"]), f(c["tab_ctx"]), f(c["compa"])]) + " \\\\")
        rows.append("\\addlinespace")
    (OUT / "tab_r18_b.tex").write_text("\n".join(rows[:-1]), encoding="utf-8")


def tab_c():
    rows = []
    for org, tag in ((19, ""), (30, "_scale240"), (200, "_scale1600")):
        cells = [f"${org}$"]
        for e in (80, 120):
            x = pd.read_csv(RES / f"exp_cascade{tag}_org_weeks3_r18e{e}_perseed.csv")
            m = x.groupby("model")[["auc", "recall_fpr1"]].mean()
            cells += [f(m.loc["gnn_temporal", "auc"]), f(m.loc["gnn_temporal", "recall_fpr1"])]
        x = pd.read_csv(RES / f"exp_cascade{tag}_org_weeks3_r18e120_perseed.csv")
        m = x.groupby("model")[["auc", "recall_fpr1"]].mean()
        cells += [f(m.loc["tab_ctx", "auc"]), f(m.loc["compa", "auc"]), f(m.loc["compa", "recall_fpr1"])]
        rows.append(" & ".join(cells) + " \\\\")
    (OUT / "tab_r18_c.tex").write_text("\n".join(rows), encoding="utf-8")


def tab_d():
    s = pd.read_csv(RES / "r18_surgical_spread.csv")
    pv = s.pivot_table(index=["detector"], columns=["fanout", "spread"], values="auc")
    names = {"COMPA": "COMPA", "reczny-kontekst": "kontekst ręczny", "hopper": "hopper",
             "temporalny-GNN": "GNN temporalny"}
    rows = []
    for det, lab in names.items():
        rows.append(" & ".join([lab] + [f"{f(pv.loc[det, (F, 0)])} / {f(pv.loc[det, (F, 8)])}"
                                        for F in (1, 2, 3, 5)]) + " \\\\")
    (OUT / "tab_r18_d.tex").write_text("\n".join(rows), encoding="utf-8")


def tab_e():
    rows = []
    e = pd.concat([pd.read_csv(x) for x in sorted(RES.glob("r18_matchedcore_enron_seed*_density.csv"))])
    e["dataset"] = "Enron"
    s = pd.concat([pd.read_csv(x) for x in sorted(RES.glob("r18_matchedcore_snap_*_density.csv"))])
    for ds, d in (("Enron", e), ("email-Eu-core", s[s.dataset == "email-Eu-core"]),
                  ("CollegeMsg", s[s.dataset == "CollegeMsg"])):
        for reg, t, lab in (("stealthy", "det", "skryty det"), ("stealthy", "emp", "skryty emp"),
                            ("blast", "det", "blast")):
            x = d[(d.regime == reg) & (d.timing == t)]
            dd = 2 if ds == "Enron" else 0
            rows.append(" & ".join([f"\\texttt{{{ds}}}" if ds != "Enron" else ds, lab,
                                    f"{f(x.n_attack.min(), 0)}--{f(x.n_attack.max(), 0)}",
                                    f"{f(x.bg_msgs_per_bucket_axis.min(), dd)}--{f(x.bg_msgs_per_bucket_axis.max(), dd)}",
                                    f"{f(x.bg_msgs_per_bucket_active.min(), 1)}--{f(x.bg_msgs_per_bucket_active.max(), 1)}"])
                        + " \\\\")
    (OUT / "tab_r18_e.tex").write_text("\n".join(rows), encoding="utf-8")


if __name__ == "__main__":
    for fn in (tab_a, tab_b, tab_c, tab_d, tab_e):
        fn()
    print("ok: tables_a/tab_r18_*.tex")
