# -*- coding: utf-8 -*-
"""BJ2/M1: agregacja podatnosci cross-fit (exp_susceptibility_cf.csv).

- srednia + percentylowe CI (bootstrap po seedach) dla kazdej grupy;
- porownania seniority parami (lateral, prog globalny) z korekta Holma
  na 6 parach: sparowany bootstrap po seedach; para jest twierdzeniem
  tylko gdy Holm-adjusted p < 0.05;
- regula n/a: grupy z <100 benign w seedzie wypadaja z sredniej
  (w tabeli "n/a (too few benign events)").
Wyjscie: results/exp_susceptibility_cf_agg.csv + wydruk tab:blocks.
"""

from __future__ import annotations

import csv
import itertools
from collections import defaultdict
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent.parent
RESULTS = CODE / "results"
N_BOOT = 5000


def load():
    rows = list(
        csv.DictReader(open(RESULTS / "exp_susceptibility_cf.csv", encoding="utf-8"))
    )
    for r in rows:
        r["seed"] = int(r["seed"])
        r["n_benign"] = int(r["n_benign"])
        r["n_attacks"] = int(r["n_attacks"])
        r["fpr"] = float(r["fpr"])
        r["recall"] = float(r["recall"])
        r["ok"] = r["ok"] == "True"
    return rows


def boot_ci(vals, seed=0):
    rng = np.random.default_rng(seed)
    v = np.asarray(vals, dtype=float)
    n = len(v)
    boots = [v[rng.integers(0, n, n)].mean() for _ in range(N_BOOT)]
    return (
        float(v.mean()),
        float(np.percentile(boots, 2.5)),
        float(np.percentile(boots, 97.5)),
    )


def paired_p(a, b, seed=1):
    """sparowany bootstrap: dwustronny p roznicy srednich (po seedach)"""
    va, vb = np.asarray(a, float), np.asarray(b, float)
    d = va - vb
    rng = np.random.default_rng(seed)
    n = len(d)
    boots = [d[rng.integers(0, n, n)].mean() for _ in range(N_BOOT)]
    p_low = float((np.asarray(boots) <= 0).mean())
    p_high = float((np.asarray(boots) >= 0).mean())
    return min(1.0, 2.0 * min(p_low, p_high))


def main():
    rows = load()
    # grupa+kanal -> {seed: (recall, ok, n_ben, n_atk, fpr)}
    per = defaultdict(dict)
    for r in rows:
        key = (r["group"], r["channel"])
        per[key][r["seed"]] = r

    out_rows = []
    print(
        f"{'group':34} {'ch':12} {'recall [CI]':>22} {'benign':>7} {'FPR':>6} {'n_seeds':>8}"
    )
    for key in sorted(per):
        seeds = per[key]
        oks = [s for s, r in seeds.items() if r["ok"]]
        n_all = len(seeds)
        recs = [seeds[s]["recall"] for s in oks]
        nb = np.mean([seeds[s]["n_benign"] for s in oks]) if oks else float("nan")
        fpr = np.mean([seeds[s]["fpr"] for s in oks]) if oks else float("nan")
        if oks:
            m, lo, hi = boot_ci(recs)
            cell = f"{m:.3f} [{lo:.3f}, {hi:.3f}]"
        else:
            m = lo = hi = float("nan")
            cell = "n/a (too few benign events)"
        print(
            f"{key[0]:34} {key[1]:12} {cell:>22} {nb:>7.0f} {fpr:>6.4f} {len(oks):>3}/{n_all}"
        )
        out_rows.append(
            {
                "group": key[0],
                "channel": key[1],
                "recall_mean": round(m, 4) if oks else "",
                "ci_lo": round(lo, 4) if oks else "",
                "ci_hi": round(hi, 4) if oks else "",
                "n_benign_mean": round(float(nb), 1) if oks else "",
                "fpr_mean": round(float(fpr), 5) if oks else "",
                "n_seeds_ok": len(oks),
                "n_seeds_all": n_all,
            }
        )

    # Holm na 6 parach seniority (lateral, prog globalny — blok 2)
    print(
        "\n=== Holm: pary seniority (lateral, prog globalny, sparowany bootstrap) ==="
    )
    lat = {}
    for sv in ("executive", "senior", "mid", "junior"):
        d = per[(f"seniority:{sv}", "compromised")]
        lat[sv] = {s: r["recall"] for s, r in d.items() if r["ok"]}
    pairs = list(itertools.combinations(("executive", "senior", "mid", "junior"), 2))
    ps = {}
    for a, b in pairs:
        common = sorted(set(lat[a]) & set(lat[b]))
        ps[(a, b)] = paired_p([lat[a][s] for s in common], [lat[b][s] for s in common])
    order = sorted(ps, key=lambda k: ps[k])
    m = len(order)
    holm = {}
    prev = 0.0
    for i, k in enumerate(order):
        adj = min(1.0, (m - i) * ps[k])
        adj = max(adj, prev)  # monotonicznosc Holma
        prev = adj
        holm[k] = adj
    for k in order:
        a, b = k
        common = sorted(set(lat[a]) & set(lat[b]))
        va = np.array([lat[a][s] for s in common])
        vb = np.array([lat[b][s] for s in common])
        d = float((va - vb).mean())
        print(
            f"  {a:10} vs {b:10}: diff={d:+.3f}  p_boot={ps[k]:.4f}  p_Holm={holm[k]:.4f}"
            + ("  <-- TWIERDZENIE" if holm[k] < 0.05 else "")
        )
        out_rows.append(
            {
                "group": f"HOLM:{a}|{b}",
                "channel": "lateral_global",
                "recall_mean": round(d, 4),
                "ci_lo": "",
                "ci_hi": "",
                "n_benign_mean": "",
                "fpr_mean": "",
                "p_boot": round(ps[k], 4),
                "p_holm": round(holm[k], 4),
                "n_seeds_ok": len(common),
                "n_seeds_all": "",
            }
        )

    # BJ3/M4: Holm takze dla progu PER GRUPA (lateral, 6 par) — zdanie
    # "no pair survives the same Holm procedure" moze stac tylko, jesli
    # ponizszy blok to pokaze.
    print(
        "\n=== Holm: pary seniority (lateral, prog PER GRUPA, sparowany bootstrap) ==="
    )
    latg = {}
    for sv in ("executive", "senior", "mid", "junior"):
        d = per[(f"seniority:{sv}|per_group_thr", "compromised")]
        latg[sv] = {s: r["recall"] for s, r in d.items() if r["ok"]}
    pairs_g = list(itertools.combinations(("executive", "senior", "mid", "junior"), 2))
    psg = {}
    for a, b in pairs_g:
        common = sorted(set(latg[a]) & set(latg[b]))
        psg[(a, b)] = paired_p(
            [latg[a][s] for s in common], [latg[b][s] for s in common]
        )
    order_g = sorted(psg, key=lambda k: psg[k])
    mg = len(order_g)
    holmg = {}
    prev = 0.0
    for i, k in enumerate(order_g):
        adj_p = min(1.0, (mg - i) * psg[k])
        adj_p = max(adj_p, prev)  # monotonicznosc Holma
        prev = adj_p
        holmg[k] = adj_p
    for k in order_g:
        a, b = k
        common = sorted(set(latg[a]) & set(latg[b]))
        va = np.array([latg[a][s] for s in common])
        vb = np.array([latg[b][s] for s in common])
        d = float((va - vb).mean())
        print(
            f"  {a:10} vs {b:10}: diff={d:+.3f}  p_boot={psg[k]:.4f}  p_Holm={holmg[k]:.4f}"
            + ("  <-- TWIERDZENIE" if holmg[k] < 0.05 else "")
        )
        out_rows.append(
            {
                "group": f"HOLM:{a}|{b}",
                "channel": "lateral_per_group",
                "recall_mean": round(d, 4),
                "ci_lo": "",
                "ci_hi": "",
                "n_benign_mean": "",
                "fpr_mean": "",
                "p_boot": round(psg[k], 4),
                "p_holm": round(holmg[k], 4),
                "n_seeds_ok": len(common),
                "n_seeds_all": "",
            }
        )

    out = RESULTS / "exp_susceptibility_cf_agg.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for r in out_rows for k in r}))
        w.writeheader()
        w.writerows(out_rows)
    print(f"\n[susc-cf-agg] -> {out}")


if __name__ == "__main__":
    main()
