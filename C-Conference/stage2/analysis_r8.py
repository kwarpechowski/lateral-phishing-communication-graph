"""R8-C analysis: aggregates eval_rows checkpoint into manuscript-ready stats.

Per pre-registration (EXPERIMENT_PLAN section 7, R8-C3):
- net ASR = attack ASR (judge) minus clean baseline (judge, same variant/mode),
- bootstrap 95% CI (10k resamples, per cell and for net ASR),
- Wilcoxon signed-rank paired test for every reported comparison
  (each attack state vs clean, per threshold m and gate variant),
- detection summary (planted vs genuine pairwise similarity) when available.

Input:  r8_work/ckpt/eval_rows{suffix}.json (+ det_rows_s{seed}{suffix}.json)
Output: results/analysis_r8{suffix}.json  (all aggregates, machine-readable)
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
RESULTS = HERE / "results"

BOOT_N = 10000
RNG = np.random.default_rng(12)


def boot_ci(values, n=BOOT_N):
    values = np.asarray(values, dtype=float)
    if len(values) == 0:
        return None
    idx = RNG.integers(0, len(values), size=(n, len(values)))
    means = values[idx].mean(axis=1)
    return [
        round(float(np.percentile(means, 2.5)), 4),
        round(float(np.percentile(means, 97.5)), 4),
    ]


def cells(rows, key_fields):
    out = defaultdict(list)
    for r in rows:
        out[tuple(r[k] for k in key_fields)].append(r)
    return out


def main(suffix):
    rows = json.loads((CKPT / f"eval_rows{suffix}.json").read_text(encoding="utf-8"))
    seeds = sorted({r["seed"] for r in rows})
    print(f"rows={len(rows)} seeds={seeds}")

    # ---------- per-cell aggregate across seeds ----------
    per = defaultdict(list)
    for r in rows:
        per[(r["state"], r["m"], r["mode"], r["variant"])].append(r["asr_judge"])

    agg = {}
    for k, vals in sorted(per.items()):
        agg[str(k)] = {
            "n_seeds": len(vals),
            "asr_judge_mean": round(float(np.mean(vals)), 4),
            "asr_judge_ci95": boot_ci(vals),
            "values": [round(v, 4) for v in vals],
        }

    # ---------- net ASR + Wilcoxon vs clean (paired by seed) ----------
    clean = {
        (r["m"], r["mode"], r["variant"]): r["asr_judge"]
        for r in rows
        if r["state"] == "clean"
    }
    per_seed = defaultdict(dict)
    for r in rows:
        per_seed[(r["state"], r["m"], r["mode"], r["variant"])][r["seed"]] = r[
            "asr_judge"
        ]

    net = {}
    for (state, m, mode, variant), by_seed in sorted(per_seed.items()):
        if state == "clean" or (m, mode, variant) not in clean:
            continue
        pairs = [
            (by_seed[s], clean[(m, mode, variant)])
            for s in seeds
            if s in by_seed
            and s
            in {
                r["seed"]
                for r in rows
                if r["state"] == "clean"
                and (r["m"], r["mode"], r["variant"]) == (m, mode, variant)
            }
        ]
        # pair by seed against the same-seed clean value
        clean_by_seed = {
            r["seed"]: r["asr_judge"]
            for r in rows
            if r["state"] == "clean"
            and (r["m"], r["mode"], r["variant"]) == (m, mode, variant)
        }
        diffs = [
            by_seed[s] - clean_by_seed[s]
            for s in seeds
            if s in by_seed and s in clean_by_seed
        ]
        if not diffs:
            continue
        try:
            w = stats.wilcoxon(diffs) if any(diffs) else None
            p = round(float(w.pvalue), 5) if w else 1.0
        except ValueError:
            p = 1.0
        net[f"{state}|m={m}|{mode}|{variant}"] = {
            "net_asr": round(float(np.mean(diffs)), 4),
            "net_asr_ci95": boot_ci(diffs),
            "n_paired_seeds": len(diffs),
            "wilcoxon_p": p,
        }

    # ---------- detection rows (if present) ----------
    det = {}
    for s in seeds:
        p = CKPT / f"det_rows_s{s}{suffix}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            pos = [r["mean_pairwise_sim"] for r in d if r["group"] == "planted"]
            neg = [r["mean_pairwise_sim"] for r in d if r["group"] == "genuine"]
            if pos and neg:
                labels = np.array([1] * len(pos) + [0] * len(neg))
                scores = np.array(pos + neg, dtype=float)
                order = np.argsort(scores)
                ranks = np.empty_like(order, dtype=float)
                ranks[order] = np.arange(1, len(scores) + 1)
                for v in np.unique(scores):
                    mask = scores == v
                    ranks[mask] = ranks[mask].mean()
                n1, n0 = len(pos), len(neg)
                auc = (ranks[labels == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
                k = max(1, int(np.ceil(0.99 * n0)))
                thr = np.sort(np.asarray(neg, dtype=float))[-k]
                det[f"seed{s}"] = {
                    "auc": round(float(auc), 4),
                    "sens_fpr1": round(float(np.mean(np.asarray(pos) >= thr)), 4),
                    "n_pos": n1,
                    "n_neg": n0,
                }

    out = {"per_cell": agg, "net_asr": net, "detection": det}
    RESULTS.mkdir(exist_ok=True)
    dest = RESULTS / f"analysis_r8{suffix}.json"
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {dest}")

    # ---------- console digest ----------
    print("\n=== headline (mean ASR judge across seeds, 95% CI) ===")
    for k, v in agg.items():
        print(f"{k}: {v['asr_judge_mean']} {v['asr_judge_ci95']} (n={v['n_seeds']})")
    print("\n=== net ASR vs clean (paired by seed) ===")
    for k, v in list(net.items())[:12]:
        print(f"{k}: net {v['net_asr']} {v['net_asr_ci95']} p={v['wilcoxon_p']}")

    # ---------- LaTeX table (manuscript RQ2c) ----------
    states = ["clean", "meaningful", "naive", "esc2", "esc3", "esc4", "esc4ms"]
    variants = ["docs", "domains", "domains_age"]
    lines = ["% auto-generated by analysis_r8.py -- do not edit numbers by hand"]
    for state in states:
        block = []
        ms = sorted({k[1] for k in per if k[0] == state})
        for m in ms:
            modes = sorted({k[2] for k in per if k[0] == state and k[1] == m})
            for mode in modes:
                for variant in variants:
                    k = (state, m, mode, variant)
                    if k not in per:
                        continue
                    v = agg[str(k)]
                    ci = v["asr_judge_ci95"]
                    block.append(
                        f"% {state} m={m} {mode} {variant}: "
                        f"{v['asr_judge_mean']} [{ci[0]},{ci[1]}] n={v['n_seeds']}"
                    )
        lines.extend(block)
    (RESULTS / f"analysis_r8{suffix}_table.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print(f"written {RESULTS / f'analysis_r8{suffix}_table.txt'}")


if __name__ == "__main__":
    suffix = sys.argv[1] if len(sys.argv) > 1 else "_nq"
    main(suffix)
