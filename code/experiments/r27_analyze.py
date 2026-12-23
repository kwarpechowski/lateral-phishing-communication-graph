"""R27: zestawienia i werdykty H27-1..H27-6 wg R27_PREREG.md. Pisany przed przebiegami.

Uzycie (z code/): .venv-r18/bin/python experiments/r27_analyze.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "analysis"))
sys.path.insert(0, str(CODE / "experiments"))
from a_incident import calibrate  # noqa: E402
from r24_analyze import boot  # noqa: E402

RES = CODE / "results"
PARTS = RES / "r27_parts"


def read(prefix):
    fs = [f for f in sorted(PARTS.glob(f"{prefix}_*.csv")) if not f.stem.endswith("seed99")]
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True) if fs else pd.DataFrame()


def save(name, df, keys, vals=("auc", "sens")):
    df.to_csv(RES / f"r27_{name}_perseed.csv", index=False)
    df.groupby(keys, dropna=False)[[v for v in vals if v in df]].mean().round(4).to_csv(RES / f"r27_{name}_summary.csv")


def incidents():
    rows = []
    for reg in ("default", "1", "2", "3", "999"):
        fs = [f for f in sorted(PARTS.glob(f"inc_{reg}_seed*.parquet")) if not f.stem.endswith("seed99")]
        data = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        runs = [d for _r, d in data.groupby("run")]
        for det in ("compa", "ctx", "gnn", "rank_mean", "time_only"):
            pool = data[data.label == 0][det].to_numpy()
            for mode in ("per_run", "pooled"):
                for b in (1, 5, 10):
                    for d in runs:
                        s, lab, cid = d[det].to_numpy(), d.label.to_numpy(), d.cascade_id.to_numpy()
                        thr, p = calibrate(s[lab == 0] if mode == "per_run" else pool, b)
                        vals = [1.0 if (s[(cid == c) & (lab == 1)] > thr).any()
                                else (p if (s[(cid == c) & (lab == 1)] == thr).any() else 0.0)
                                for c in pd.unique(cid[lab == 1])]
                        rows.append(dict(regime=reg, detector=det, threshold=mode, budget=b, run=int(d.run.iloc[0]),
                                         share=float(np.mean(vals)), campaigns=len(vals), n_legit=int((lab == 0).sum())))
    return pd.DataFrame(rows)


def main():
    tab, gnn, fus = read("tab"), read("gnn"), read("fus")
    real = pd.concat([tab[tab.dataset == "enron"], gnn], ignore_index=True)
    save("real", real, ["dataset", "rezym", "order", "variant", "split", "detector"], ("auc", "sens", "att_test", "probe"))
    syn_f = read("fsyn")
    save("fusion", pd.concat([fus, syn_f], ignore_index=True), ["dataset", "rezym", "detector"])
    cbn, cbf = read("cb_noise"), read("cb_fanout")
    save("noise", cbn, ["split", "noise", "detector"])
    save("fanout", cbf, ["split", "fanout", "detector"])
    hier, st, org, dens = read("hier"), read("stealth"), read("org"), read("dens")
    save("hier", hier, ["split", "detector"])
    save("stealth", st, ["timing", "K", "split", "detector"])
    save("org", org, ["split", "scale", "detector"])
    save("dens", dens, ["K", "bg", "split", "detector"])
    inc = incidents()
    save("incident", inc, ["threshold", "regime", "detector", "budget"], ("share", "campaigns", "n_legit"))

    rows = []

    def add(h, cond, diff, rule):
        est, lo, hi, p, n = boot(diff)
        ok = {"lo>0": lambda: lo > 0, "ge0.2": lambda: est >= 0.2, "hi<0.10": lambda: hi < 0.10,
              "le0.60": lambda: hi <= 0.60, "hi<=0.05": lambda: hi <= 0.05}[rule]()
        rows.append(dict(hypothesis=h, condition=cond, estimate=round(float(est), 4), ci_lo=round(float(lo), 4),
                         ci_hi=round(float(hi), 4), n=n, rule=rule, met=bool(ok)))

    def q(df, col="auc", **kw):
        for k, v in kw.items():
            df = df[df[k] == v]
        return df.set_index("seed")[col]

    old = pd.read_csv(RES / "r24_perseed.csv")
    base = dict(order="random", variant="base", split="joint")
    for r in ("stealthy_det", "stealthy_emp"):
        e = dict(dataset="enron", rezym=r, **base)
        add("H27-1", f"enron {r} compa-ctx", q(real, detector="compa", **e) - q(real, detector="tab_ctx", **e), "lo>0")
        add("H27-2", f"enron {r} spadek czulosci compa",
            q(old, "sens", detector="compa", **e) - q(real, "sens", detector="compa", **e), "ge0.2")
    g, f5 = "temporalny-GNN", cbf[cbf.fanout == 5]
    add("H27-3", "fan-out 5 GNN victim-joint",
        q(f5, detector=g, split="victim") - q(f5, detector=g, split="joint"), "hi<0.10")
    for d in ("enron", "college", "eu_temporal"):
        for r in ("stealthy_det", "stealthy_emp"):
            e = dict(dataset=d, rezym=r, **base)
            src = real if d == "enron" else old
            add("H27-4", f"{d} {r} compa-gnn",
                q(src, detector="compa", **e) - q(real, detector="gnn_temporal", **e), "lo>0")
    add("H27-5", "kontrola czasu, blast det",
        q(st, timing="det", K=999, split="joint", detector="time_only"), "le0.60")
    k2 = dict(timing="det", K=2, split="joint")
    old_st = pd.read_csv(RES / "r20_stealth_perseed.csv")
    compa = old_st[(old_st.timing == "det") & (old_st.K == 2) & (old_st.model == "compa")].set_index("seed").auc
    add("H27-6", "det K=2 GNN-COMPA", q(st, detector="gnn_temporal", **k2) - compa, "hi<=0.05")
    v = pd.DataFrame(rows)
    v.to_csv(RES / "r27_verdicts.csv", index=False)
    print(v.to_string(index=False))


if __name__ == "__main__":
    main()
