#!/usr/bin/env python3
"""Early (ex-ante) estimation of the noise-to-gap ratio rho.

Answers review point G1: rho is defined from the top 5% of configurations,
which are only known after a search. This script measures how close a cheap
pilot estimate (J random configurations, m repeats each) gets to the
full-data rho, so the manuscript can state the protocol and its accuracy.

Protocol (ex ante):
  1. Pilot: train J uniformly random configurations m times each (J*m runs).
  2. sigma_hat  = median seed s.d. across pilot configurations.
  3. s_hat     = s.d. of the pilot configurations' mean utilities, taken over
                 the top 5% of pilot configurations by mean (the pilot's own
                 top slice -- the only top slice visible ex ante).
  4. rho_hat   = sigma_hat / s_hat.

Ground truth (ex post): rho = median seed s.d. among the top 5% of all
configurations (by 24-seed mean) / s.d. of their utilities  [= Eq. 2].

Usage:
  python rho_early_estimate.py --csv landscape_runs.csv   # config_id,seed,val_acc
  python rho_early_estimate.py --demo                     # synthetic sanity check
  python rho_early_estimate.py --csv ... --out rho_table.csv

Notes:
  * Pilot draws are repeated R times (bootstrap over configurations) so the
    reported error is a distribution, not one lucky pilot.
  * Utility here = val_acc; for a test-accuracy utility pass --utility test_acc.
"""

import argparse
import numpy as np
import pandas as pd

PILOT_GRIDS = [(10, 2), (10, 3), (20, 2), (20, 3), (20, 5), (40, 3), (40, 5)]
TOP_FRAC = 0.05


def true_rho(df: pd.DataFrame, util: str) -> float:
    """Full-data rho: Eq. (2) of the manuscript."""
    per_cfg = df.groupby("config_id")[util]
    mean = per_cfg.mean()
    sd = per_cfg.std(ddof=1)
    k = max(1, int(np.ceil(TOP_FRAC * len(mean))))
    top = mean.nlargest(k).index
    return float(sd.loc[top].median() / mean.loc[top].std(ddof=1))


def pilot_rho(
    df: pd.DataFrame, rng: np.random.Generator, J: int, m: int, util: str
) -> float:
    """One ex-ante pilot: J random configs, m seeds each."""
    configs = df["config_id"].unique()
    chosen = rng.choice(configs, size=min(J, len(configs)), replace=False)
    sub = df[df["config_id"].isin(chosen)]
    # keep at most m seeds per config, then drop configs with <2 seeds
    sub = sub.groupby("config_id", group_keys=False).head(m)
    counts = sub.groupby("config_id")[util].count()
    ok = counts[counts >= 2].index
    if len(ok) < 3:
        return np.nan
    sub = sub[sub["config_id"].isin(ok)]
    sd = sub.groupby("config_id")[util].std(ddof=1)
    mean = sub.groupby("config_id")[util].mean()
    # a spread needs >=3 points; keep the top slice honest but never degenerate
    k = max(3, int(np.ceil(TOP_FRAC * len(mean))))
    k = min(k, len(mean) // 2)
    top = mean.nlargest(k).index
    return float(sd.loc[top].median() / mean.loc[top].std(ddof=1))


def run(df: pd.DataFrame, util: str, R: int, out: str | None) -> pd.DataFrame:
    rho = true_rho(df, util)
    print(f"true rho (top {TOP_FRAC:.0%}, full data) = {rho:.3f}\n")
    rows = []
    for J, m in PILOT_GRIDS:
        pilots = [
            pilot_rho(df, np.random.default_rng(1000 + r), J, m, util) for r in range(R)
        ]
        pilots = np.array([p for p in pilots if not np.isnan(p)])
        if len(pilots) == 0:
            rows.append(
                dict(
                    J=J,
                    m=m,
                    budget=J * m,
                    rho_hat_median=np.nan,
                    err_median=np.nan,
                    err_p25=np.nan,
                    err_p75=np.nan,
                    within_15pct=np.nan,
                )
            )
            continue
        err = (pilots - rho) / rho
        rows.append(
            dict(
                J=J,
                m=m,
                budget=J * m,
                rho_hat_median=float(np.median(pilots)),
                err_median=float(np.median(err)),
                err_p25=float(np.percentile(err, 25)),
                err_p75=float(np.percentile(err, 75)),
                within_15pct=float(np.mean(np.abs(err) <= 0.15)),
            )
        )
    t = pd.DataFrame(rows)
    t["budget_pct_of_1000"] = (t["budget"] / 10).astype(int)  # % of a 1000-run budget
    print(t.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(
        "\ncolumns: rho_hat_median | err_median/p25/p75 (relative) | "
        "within_15pct = share of pilots within +/-15% of true rho"
    )
    if out:
        t.to_csv(out, index=False)
        print(f"\nwritten: {out}")
    return t


def demo() -> pd.DataFrame:
    """Synthetic landscape resembling one MLP space (1024 configs, 24 seeds)."""
    rng = np.random.default_rng(0)
    n, seeds = 1024, 24
    true_u = rng.normal(90.0, 0.3, n)
    seed_sd = 0.5
    cfg = np.repeat(np.arange(n), seeds)
    sd = rng.uniform(0.3, 0.7, n)  # heterogeneous per-config noise
    val = true_u[cfg] + rng.normal(0, 1, n * seeds) * np.repeat(sd, seeds)
    return pd.DataFrame(
        dict(config_id=cfg, seed=np.tile(np.arange(seeds), n), val_acc=val)
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", help="runs file: config_id,seed,val_acc[,test_acc]")
    ap.add_argument(
        "--utility", default="val_acc", help="utility column (default val_acc)"
    )
    ap.add_argument(
        "--replicates", type=int, default=200, help="pilot redraws per (J,m) cell"
    )
    ap.add_argument("--out", help="optional output CSV")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo:
        df = demo()
        print("DEMO on a synthetic 1024x24 landscape\n" + "-" * 60)
    elif a.csv:
        df = pd.read_csv(a.csv)
        for col in ("config_id", a.utility):
            if col not in df.columns:
                raise SystemExit(f"missing column '{col}' in {a.csv}")
        print(
            f"{a.csv}: {df['config_id'].nunique()} configs x "
            f"{df['seed'].nunique()} seeds\n" + "-" * 60
        )
    else:
        ap.error("give --csv or --demo")
    run(df, a.utility, a.replicates, a.out)


if __name__ == "__main__":
    main()
