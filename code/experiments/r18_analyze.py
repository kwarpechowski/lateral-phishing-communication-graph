"""R18: werdykty hipotez z R18_PREREG.md na podstawie plikow wynikow.

Uruchom z katalogu code/ po scaleniu przebiegow:
  python experiments/r18_analyze.py            # -> results/r18_verdicts.csv + wydruk
Brakujace bloki sa pomijane (komunikat), wiec skrypt mozna uruchamiac czesciowo.

Statystyka (jak w R14-R17): bootstrap po ziarnach, 5000 losowan, 95% CI (percentylowy);
sparowany tam, gdzie ziarna sa wspolne (te same ziarno = ten sam graf), niesparowany
przy porownaniu skal (rozne grafy). Wilcoxon (sparowane) + korekta Holma w obrebie bloku.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

CODE = Path(__file__).resolve().parent.parent
RES = CODE / "results"
B = 5000
RNG = np.random.default_rng(18)


def boot_paired(d):
    d = np.asarray(d, float)
    idx = RNG.integers(0, len(d), size=(B, len(d)))
    m = d[idx].mean(1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def boot_unpaired(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ma = a[RNG.integers(0, len(a), size=(B, len(a)))].mean(1)
    mb = b[RNG.integers(0, len(b), size=(B, len(b)))].mean(1)
    m = ma - mb
    return float(a.mean() - b.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def wil(d):
    d = np.asarray(d, float)
    if np.allclose(d, 0):
        return 1.0
    return float(wilcoxon(d).pvalue)


def holm(ps):
    ps = np.asarray(ps, float)
    order = np.argsort(ps)
    adj = np.empty_like(ps)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


ROWS = []


def add(block, hyp, cond, est, lo, hi, p, rule, verdict):
    ROWS.append(dict(block=block, hypothesis=hyp, condition=cond, estimate=round(est, 4),
                     ci_lo=round(lo, 4), ci_hi=round(hi, 4), p=p, rule=rule, verdict=verdict))


def _pivot(ps, keys):
    return ps.pivot_table(index=keys + ["seed"], columns="model", values="auc").reset_index()


def block_a_b():
    f, g = RES / "r18_stealth_perseed.csv", RES / "r18_stealth_diag.csv"
    if not f.exists():
        print("[r18] brak r18_stealth_perseed.csv — pomijam A i B")
        return
    ps, dg = pd.read_csv(f), pd.read_csv(g)
    ps["K"] = ps["K"].astype(int)
    # H18-A1: KS tygodnia ataku <= 0,10 przy kazdym K (emp2, ratio:3)
    e2 = dg[(dg.timing == "emp2") & (dg.bg_mode == "ratio:3")]
    for K, d in e2.groupby("K"):
        ks = d.ks_attack_week.dropna()
        if len(ks) == 0:  # K=1: jedna wysylka na nosiciela, brak odstepow ataku
            add("A", "H18-A1", f"emp2 K={K}", float("nan"), float("nan"), float("nan"), "",
                "KS <= 0,10 (srednia)", "nie dotyczy")
            continue
        m, lo, hi = boot_paired(ks)
        add("A", "H18-A1", f"emp2 K={K}", m, lo, hi, "", "KS <= 0,10 (srednia)",
            "spelniona" if m <= 0.10 else "niespelniona")
    # H18-A2: (gnn - compa), (ctx - compa) > 0 przy K=2,3 (emp2, ratio:3)
    pv = _pivot(ps[(ps.timing == "emp2") & (ps.bg_mode == "ratio:3")], ["K"])
    pa, tmp = [], []
    for K in (2, 3):
        d = pv[pv.K == K]
        for det in ("gnn_temporal", "tab_ctx"):
            diff = d[det] - d["compa"]
            m, lo, hi = boot_paired(diff)
            tmp.append((f"emp2 K={K} {det}-compa", m, lo, hi))
            pa.append(wil(diff))
    for (c, m, lo, hi), p in zip(tmp, holm(pa)):
        add("A", "H18-A2", c, m, lo, hi, round(p, 4), "dolna granica CI > 0",
            "spelniona" if lo > 0 else "niespelniona")
    # H18-A3: time_only <= 0,55 przy kazdym K (emp2)
    for K, d in pv.groupby("K"):
        m, lo, hi = boot_paired(d["time_only"])
        add("A", "H18-A3", f"emp2 K={K} time_only", m, lo, hi, "", "AUC <= 0,55 (srednia)",
            "spelniona" if m <= 0.55 else "niespelniona")
    # opis: odsetki zawiniec / kubełka infekcji w generatorze dotychczasowym
    leg = dg[dg.bg_mode == "legacy"].groupby(["timing", "K"])[
        ["wrap_share", "same_bucket_share"]].mean().round(4)
    leg.to_csv(RES / "r18_legacy_generator_shares.csv")
    # H18-B1: compa (ratio:30 - ratio:3) > 0 przy K=2,3; H18-B2: fixed ctx - compa > 0 przy K=2
    pb, tmp = [], []
    for timing in ("det", "emp2"):
        pvt = _pivot(ps[ps.timing == timing], ["K", "bg_mode"])
        for K in (2, 3):
            a = pvt[(pvt.K == K) & (pvt.bg_mode == "ratio:30")].set_index("seed")["compa"]
            b = pvt[(pvt.K == K) & (pvt.bg_mode == "ratio:3")].set_index("seed")["compa"]
            j = a.index.intersection(b.index)
            if len(j) == 0:
                continue
            diff = a[j] - b[j]
            m, lo, hi = boot_paired(diff)
            tmp.append(("H18-B1", f"{timing} K={K} compa ratio30-ratio3", m, lo, hi))
            pb.append(wil(diff))
        d = pvt[(pvt.K == 2) & (pvt.bg_mode == "fixed")]
        if len(d):
            diff = d["tab_ctx"] - d["compa"]
            m, lo, hi = boot_paired(diff)
            tmp.append(("H18-B2", f"{timing} K=2 fixed ctx-compa", m, lo, hi))
            pb.append(wil(diff))
    for (h, c, m, lo, hi), p in zip(tmp, holm(pb) if pb else []):
        add("B", h, c, m, lo, hi, round(p, 4), "dolna granica CI > 0",
            "spelniona" if lo > 0 else "niespelniona")


def block_c():
    files = {
        (19, e): RES / f"exp_cascade_org_weeks3_r18e{e}_perseed.csv" for e in (80, 120)
    }
    files.update({(30, e): RES / f"exp_cascade_scale240_org_weeks3_r18e{e}_perseed.csv"
                  for e in (80, 120)})
    files.update({(200, e): RES / f"exp_cascade_scale1600_org_weeks3_r18e{e}_perseed.csv"
                  for e in (80, 120)})
    have = {k: pd.read_csv(v) for k, v in files.items() if v.exists()}
    if not have:
        print("[r18] brak plikow R18-C — pomijam C")
        return

    def col(org, ep, model, metric):
        d = have.get((org, ep))
        return None if d is None else d[d.model == model][metric].values

    a, b = col(19, 120, "gnn_temporal", "recall_fpr1"), col(200, 120, "gnn_temporal", "recall_fpr1")
    if a is not None and b is not None:
        m, lo, hi = boot_unpaired(a, b)
        add("C", "H18-C1", "GNN r@1% 19 - 200 org (120 ep.)", m, lo, hi, "", "dolna granica CI > 0",
            "spelniona" if lo > 0 else "niespelniona")
    for org in (19, 30, 200):
        a, b = col(org, 120, "gnn_temporal", "recall_fpr1"), col(org, 80, "gnn_temporal", "recall_fpr1")
        if a is not None and b is not None and len(a) == len(b):
            m, lo, hi = boot_paired(a - b)
            add("C", "H18-C2", f"GNN r@1% 120-80 ep. ({org} org)", m, lo, hi, "", "opisowo", "opis")
    d = have.get((200, 120))
    if d is not None:
        pv = d.pivot_table(index="seed", columns="model", values="auc")
        m, lo, hi = boot_paired(pv["tab_ctx"] - pv["gnn_temporal"])
        add("C", "H18-C3", "AUC ctx - GNN (200 org, 120 ep.)", m, lo, hi, "", "dolna granica CI > 0",
            "spelniona" if lo > 0 else "niespelniona")


def block_d():
    f = RES / "r18_surgical_spread_perseed.csv"
    if not f.exists():
        print("[r18] brak r18_surgical_spread_perseed.csv — pomijam D")
        return
    ps = pd.read_csv(f)
    pv = ps.pivot_table(index=["fanout", "seed"], columns=["spread", "detector"], values="auc")
    pd_, tmp = [], []
    for F in (2, 3, 5):
        d = pv.loc[F]
        diff = d[(0, "COMPA")] - d[(8, "COMPA")]
        m, lo, hi = boot_paired(diff)
        tmp.append((f"F={F} COMPA spread0-spread8", m, lo, hi))
        pd_.append(wil(diff))
    for (c, m, lo, hi), p in zip(tmp, holm(pd_)):
        add("D", "H18-D1", c, m, lo, hi, round(p, 4), "dolna granica CI > 0",
            "spelniona" if lo > 0 else "niespelniona")
    ctx = [c for c in pv.columns.get_level_values(1).unique() if "kontekst" in c][0]
    for F in (1, 2, 3, 5):
        m, lo, hi = boot_paired(pv.loc[F][(8, ctx)])
        add("D", "H18-D2", f"F={F} {ctx} spread8", m, lo, hi, "", "|AUC-0,5| <= 0,05",
            "spelniona" if abs(m - 0.5) <= 0.05 else "niespelniona")


def block_e():
    for name in ("snap", "enron"):
        fs = sorted(RES.glob(f"r18_matchedcore_{name}*_density.csv"))
        if not fs:
            print(f"[r18] brak r18_matchedcore_{name}*_density.csv — pomijam E/{name}")
            continue
        d = pd.concat([pd.read_csv(x) for x in fs])
        keys = [k for k in ("dataset", "regime", "timing") if k in d.columns]
        s = d.groupby(keys)[["n_attack", "n_benign", "bg_msgs_per_bucket_axis",
                             "bg_msgs_per_bucket_active", "n_neg_test"]].agg(["min", "max", "mean"])
        s.round(3).to_csv(RES / f"r18_matchedcore_{name}_density_summary.csv")
        print(f"[r18] E/{name}: -> r18_matchedcore_{name}_density_summary.csv")


def main():
    block_a_b()
    block_c()
    block_d()
    block_e()
    if ROWS:
        out = RES / "r18_verdicts.csv"
        with out.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(ROWS[0]))
            w.writeheader()
            w.writerows(ROWS)
        print(pd.DataFrame(ROWS).to_string(index=False))
        print(f"[r18] -> {out}")


if __name__ == "__main__":
    main()
