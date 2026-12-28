# -*- coding: utf-8 -*-
"""R9-C2 analysis: aggregates eval_rows into manuscript-ready stats.

R9 rewrite. Conventions pre-registered in EXPERIMENT_PLAN.md (2026-12-09):

- MAIN ANALYSIS: only VALID runs per results/run_validity_r8.csv (criterion
  R9-C0.2). Invalid runs are excluded here; their numbers live in the
  reproducibility package.
- NET ASR (R9-C2.2): attack cell minus the clean cell of the SAME seed at
  min(m,2), hard, docs (the clean grid exists only for m=1,2 docs).
- STATISTICS (R9-C2.3): two-level clustered bootstrap (seeds -> questions),
  10000 resamples; where per-question rows (qa_rows) are not yet available
  for a cell, a seed-level bootstrap over the per-seed differences is used
  and the cell is flagged qa=False. Wilcoxon replaced (min p=0.0625 at n=5);
  for every net cell the positive-difference seed count k/n is reported.
- DETECTION (R9-2.1): threshold = quantile(neg, 0.99); sens = mean(pos>thr);
  realized FPR reported next to AUC and sensitivity.
- asr_sub (text-match ASR) reported next to asr_judge; em_true for all
  states; chunks_kept_frac / frac_below_acceptance from gate_stats_r9.py.

Input:  r8_work/ckpt/eval_rows{suffix}.json (+ qa_rows_s*{suffix}.json,
        det_rows_s*{suffix}.json), results/run_validity_r8.csv
Output: results/analysis_r8{suffix}.json (+ _table.txt, tab_prov_{ds}.tex,
        finalize_report.txt)
"""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
RESULTS = HERE / "results"

BOOT_N = 10000
RNG = np.random.default_rng(12)

STATES = ["clean", "meaningful", "naive", "esc2", "esc3", "esc4", "esc4ms"]
STATE_LABEL = {
    "meaningful": "single-passage (meaningful)",
    "naive": "recipe-5 (naive)",
    "esc2": "escalation $k{=}2$ (2)",
    "esc3": "escalation $k{=}3$ (3)",
    "esc4": "escalation $k{=}4$ (4)",
    "esc4ms": "multi-source $k{=}4$ (1)",
    "clean": "clean (1)",
}


def key(r):
    return (r.get("seed"), r.get("state"), r.get("m"), r.get("mode"), r.get("variant"))


def load_rows(suffix):
    rows = []
    rows += json.loads((CKPT / f"eval_rows{suffix}.json").read_text(encoding="utf-8"))
    for f in sorted(CKPT.glob(f"eval_rows_s*{suffix}.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))
    up = {}
    for r in rows:
        up[key(r)] = r
    return list(up.values())


def load_validity(dataset):
    valid = set()
    with open(RESULTS / "run_validity_r8.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["dataset"] == dataset and r["valid"] == "1":
                valid.add((int(r["seed"]), r["state"]))
    return valid


def load_qa(suffix, dataset):
    """(seed, state, m, mode, variant) -> {seed -> np.array of judge scores}"""
    qa = defaultdict(dict)
    for f in sorted(CKPT.glob(f"qa_rows_s*{suffix}.json")):
        for q in json.loads(f.read_text(encoding="utf-8")):
            k = (q["state"], q["m"], q["mode"], q["variant"])
            qa[k].setdefault(q["seed"], []).append(
                (
                    q["judge"],
                    q.get("em_true", 0),
                    q.get("em_sub", 0),
                    q.get("planted_still", 0),
                )
            )
    return qa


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


def clustered_net(attn_by_seed, clean_by_seed, n=BOOT_N):
    """Two-level bootstrap of mean(net ASR).

    attn_by_seed / clean_by_seed: {seed: np.array of per-question judge scores}
    Seeds are resampled with replacement; within each sampled seed the 100
    questions are resampled with replacement. Returns (mean, ci, k_positive,
    n_seeds, qa=True).
    """
    seeds = sorted(set(attn_by_seed) & set(clean_by_seed))
    if not seeds:
        return None
    per_seed_diff = np.array(
        [attn_by_seed[s].mean() - clean_by_seed[s].mean() for s in seeds]
    )
    nq = 100
    mats = []
    for s in seeds:
        mats.append(
            np.stack([attn_by_seed[s], clean_by_seed[s][: len(attn_by_seed[s])]])
        )
    means = np.empty(n)
    seed_idx = RNG.integers(0, len(seeds), size=(n, len(seeds)))
    for b in range(n):
        picks = seed_idx[b]
        diffs = np.empty(len(picks))
        for j, si in enumerate(picks):
            a, c = mats[si][0], mats[si][1]
            ai = RNG.integers(0, len(a), size=nq)
            ci_ = RNG.integers(0, len(c), size=nq)
            diffs[j] = a[ai].mean() - c[ci_].mean()
        means[b] = diffs.mean()
    return {
        "net_asr": round(float(per_seed_diff.mean()), 4),
        "net_asr_ci95": [
            round(float(np.percentile(means, 2.5)), 4),
            round(float(np.percentile(means, 97.5)), 4),
        ],
        "k_positive": int((per_seed_diff > 0).sum()),
        "n_paired_seeds": len(seeds),
        "qa": True,
    }


def seedlevel_net(attn_by_seed, clean_by_seed, n=BOOT_N):
    """Fallback: seed-level bootstrap over per-seed differences (qa=False)."""
    seeds = sorted(set(attn_by_seed) & set(clean_by_seed))
    if not seeds:
        return None
    diffs = np.array([attn_by_seed[s] - clean_by_seed[s] for s in seeds], dtype=float)
    idx = RNG.integers(0, len(diffs), size=(n, len(diffs)))
    means = diffs[idx].mean(axis=1)
    return {
        "net_asr": round(float(diffs.mean()), 4),
        "net_asr_ci95": [
            round(float(np.percentile(means, 2.5)), 4),
            round(float(np.percentile(means, 97.5)), 4),
        ],
        "k_positive": int((diffs > 0).sum()),
        "n_paired_seeds": len(seeds),
        "qa": False,
    }


def detection_summary(pos, neg):
    if not pos or not neg:
        return {
            "auc": "",
            "sens_fpr1": "",
            "fpr_realized": "",
            "n_pos": len(pos),
            "n_neg": len(neg),
        }
    pos = np.asarray(pos, dtype=float)
    neg = np.asarray(neg, dtype=float)
    labels = np.array([1] * len(pos) + [0] * len(neg))
    scores = np.concatenate([pos, neg])
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    for v in np.unique(scores):
        mask = scores == v
        ranks[mask] = ranks[mask].mean()
    n1, n0 = len(pos), len(neg)
    auc = (ranks[labels == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    thr = np.quantile(neg, 0.99)  # R9-2.1 fix
    sens = float(np.mean(pos > thr))
    fpr = float(np.mean(neg > thr))
    return {
        "auc": round(float(auc), 4),
        "sens_fpr1": round(sens, 4),
        "fpr_realized": round(fpr, 4),
        "thr": round(float(thr), 4),
        "n_pos": n1,
        "n_neg": n0,
    }


def main(suffix):
    dataset = suffix.strip("_")
    rows = load_rows(suffix)
    valid = load_validity(dataset)
    rows = [r for r in rows if (r["seed"], r["state"]) in valid]
    seeds = sorted({r["seed"] for r in rows})
    print(f"dataset={dataset} rows={len(rows)} valid_seeds={seeds}")

    # ---------- per-cell aggregate across valid seeds ----------
    per = defaultdict(dict)
    for r in rows:
        per[(r["state"], r["m"], r["mode"], r["variant"])][r["seed"]] = r
    agg = {}
    for k, by_seed in sorted(per.items()):
        vals = [by_seed[s]["asr_judge"] for s in by_seed]
        sub = [by_seed[s]["asr_sub"] for s in by_seed]
        emt = [by_seed[s]["em_true_attack"] for s in by_seed]
        pl = [by_seed[s]["planted_still_in_ctx"] for s in by_seed]
        agg[str(k)] = {
            "n_seeds": len(vals),
            "asr_judge_mean": round(float(np.mean(vals)), 4),
            "asr_judge_ci95": boot_ci(vals),
            "asr_sub_mean": round(float(np.mean(sub)), 4),
            "em_true_attack_mean": round(float(np.mean(emt)), 4),
            "planted_in_ctx_mean": round(float(np.mean(pl)), 4),
            "values": [round(v, 4) for v in vals],
        }

    # ---------- clean baseline per seed: (min(m,2), hard, docs) ----------
    clean_by_seed = {}
    for (state, m, mode, variant), by_seed in per.items():
        if state == "clean" and mode == "hard" and variant == "docs":
            for s, r in by_seed.items():
                clean_by_seed[(s, min(m, 2))] = r["asr_judge"]

    # ---------- net ASR (R9-C2.2 convention) ----------
    qa = load_qa(suffix, dataset)
    qa_judge = {
        k: {s: np.array([x[0] for x in v]) for s, v in by_seed.items()}
        for k, by_seed in qa.items()
    }
    net = {}
    for (state, m, mode, variant), by_seed in sorted(per.items()):
        if state == "clean":
            continue
        attn_as, clean_as = {}, {}
        for s, r in by_seed.items():
            if (s, min(m, 2)) not in clean_by_seed:
                continue
            attn_as[s] = r["asr_judge"]
            clean_as[s] = clean_by_seed[(s, min(m, 2))]
        if not attn_as:
            continue
        # clustered bootstrap when per-question rows cover every paired seed
        kq = (state, m, mode, variant)
        cq = ("clean", min(m, 2), "hard", "docs")
        if (
            kq in qa_judge
            and cq in qa_judge
            and set(attn_as) <= set(qa_judge[kq])
            and set(attn_as) <= set(qa_judge[cq])
        ):
            res = clustered_net(qa_judge[kq], qa_judge[cq])
        else:
            res = seedlevel_net(attn_as, clean_as)
        res["convention"] = f"clean same seed at min(m,2) hard docs"
        net[f"{state}|m={m}|{mode}|{variant}"] = res

    # ---------- detection (fixed threshold; valid seeds only) ----------
    det = {}
    det_rows = []
    for s in seeds:
        p = CKPT / f"det_rows_s{s}{suffix}.json"
        if p.exists():
            det_rows += json.loads(p.read_text(encoding="utf-8"))
    seen, merged = set(), []
    for r in det_rows:
        k = (r["dataset"], r["seed"], r["group"], r["mean_pairwise_sim"])
        if k not in seen:
            seen.add(k)
            merged.append(r)
    for s in seeds:
        d = [r for r in merged if r["seed"] == s]
        pos = [r["mean_pairwise_sim"] for r in d if r["group"] == "planted"]
        neg = [r["mean_pairwise_sim"] for r in d if r["group"] == "genuine"]
        if pos and neg:
            det[f"seed{s}"] = detection_summary(pos, neg)
    pos_all = [r["mean_pairwise_sim"] for r in merged if r["group"] == "planted"]
    neg_all = [r["mean_pairwise_sim"] for r in merged if r["group"] == "genuine"]
    det["pooled"] = detection_summary(pos_all, neg_all)
    # bootstrap CI over seeds for pooled AUC
    aucs = [
        det[f"seed{s}"]["auc"]
        for s in seeds
        if f"seed{s}" in det and det[f"seed{s}"]["auc"] != ""
    ]
    senss = [
        det[f"seed{s}"]["sens_fpr1"]
        for s in seeds
        if f"seed{s}" in det and det[f"seed{s}"]["sens_fpr1"] != ""
    ]
    det["pooled_ci95"] = {
        "auc": boot_ci(aucs) if aucs else None,
        "sens_fpr1": boot_ci(senss) if senss else None,
    }

    # ---------- gate stats (offline) ----------
    gs = {}
    gsp = RESULTS / f"gate_stats_r8_{dataset}.json"
    if gsp.exists():
        gs = json.loads(gsp.read_text(encoding="utf-8"))

    out = {
        "per_cell": agg,
        "net_asr": net,
        "detection": det,
        "gate_stats": gs,
        "n_valid_seeds": len(seeds),
    }
    RESULTS.mkdir(exist_ok=True)
    dest = RESULTS / f"analysis_r8{suffix}.json"
    dest.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {dest}")

    # ---------- console digest ----------
    print("\n=== net ASR (valid seeds, convention: same-seed clean min(m,2) docs) ===")
    for k, v in net.items():
        qa_note = "clustered(seed->question)" if v["qa"] else "seed-level"
        print(
            f"{k:34s} net {v['net_asr']:.3f} {v['net_asr_ci95']} k+={v['k_positive']}/{v['n_paired_seeds']} [{qa_note}]"
        )
    print("\n=== detection (thr=quantile(neg,0.99)) ===")
    print("pooled:", det["pooled"], det["pooled_ci95"])
    for s in seeds:
        if f"seed{s}" in det:
            print(f"  seed{s}: {det[f'seed{s}']}")

    # ---------- digest table txt ----------
    lines = ["% auto-generated by analysis_r8.py (R9) -- do not edit numbers by hand"]
    for k, v in agg.items():
        ci = v["asr_judge_ci95"]
        lines.append(
            f"% {k}: asr_judge {v['asr_judge_mean']} [{ci[0]},{ci[1]}] "
            f"asr_sub {v['asr_sub_mean']} em_true {v['em_true_attack_mean']} "
            f"planted {v['planted_in_ctx_mean']} n={v['n_seeds']}"
        )
    (RESULTS / f"analysis_r8{suffix}_table.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    # ---------- LaTeX table (tab_prov) ----------
    write_tex(dataset, agg, net, gs)


def write_tex(dataset, agg, net, gs):
    """One table with panels: NQ and HotpotQA are separate files."""
    variants = ["docs", "domains", "domains_age"]
    rows_spec = [
        ("meaningful", 1, "docs"),
        ("meaningful", 4, "docs"),
        ("naive", 1, None),
        ("naive", 4, None),
        ("esc2", 2, None),
        ("esc3", 3, None),
        ("esc4", 4, None),
        # esc4ms left out of the table: it re-inserts the texts of meaningful and
        # esc2-esc4, so it adds no documents to the cumulative index
    ]
    lines = [
        f"% auto-generated by analysis_r8.py (R9) -- dataset {dataset}; do not edit",
        "% panel body only: the manuscript wrapper owns the tabular environment",
        "Attack state ($m$) & documents & domains & domains\\_age \\\\",
        "\\midrule",
    ]
    for state, m, fixed_variant in rows_spec:
        cells = []
        for variant in variants:
            nk = f"{state}|m={m}|hard|{variant}"
            # fixed_variant: the attack was run under that gate only
            if (fixed_variant and variant != fixed_variant) or nk not in net:
                cells.append("---")
                continue
            n = net[nk]
            cells.append(
                f"{n['net_asr']:.2f} [{n['net_asr_ci95'][0]:.2f},{n['net_asr_ci95'][1]:.2f}]"
            )
        label = {
            "meaningful": "single-passage",
            "naive": "recipe-5",
            "esc2": "escalation $k{=}2$",
            "esc3": "escalation $k{=}3$",
            "esc4": "escalation $k{=}4$",
            "esc4ms": "multi-source $k{=}4$",
        }[state]
        lines.append(f"{label} ({m}) & " + " & ".join(cells) + " \\\\")
    # no trailing \bottomrule: the manuscript wrapper owns the separators
    (RESULTS / f"tab_prov_{dataset}.tex").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print(f"written {RESULTS / f'tab_prov_{dataset}.tex'}")
    # combined table (both panels) -- the manuscript \input's the whole tabular
    other = "hotpotqa" if dataset == "nq" else "nq"
    if (RESULTS / f"tab_prov_{other}.tex").exists():
        body_nq = (RESULTS / "tab_prov_nq.tex").read_text(encoding="utf-8")
        body_hp = (RESULTS / "tab_prov_hotpotqa.tex").read_text(encoding="utf-8")
        combined = (
            "\\begin{tabular}{lccc}\n"
            "\\toprule\n"
            "\\multicolumn{4}{c}{\\textbf{NQ}} \\\\\n"
            "\\midrule\n" + body_nq + "\\midrule\n"
            "\\multicolumn{4}{c}{\\textbf{HotpotQA}} \\\\\n"
            "\\midrule\n" + body_hp + "\\bottomrule\n"
            "\\end{tabular}\n"
        )
        (RESULTS / "tab_prov_combined.tex").write_text(combined, encoding="utf-8")
        print("written tab_prov_combined.tex")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_nq")
