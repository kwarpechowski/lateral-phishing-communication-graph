"""Exp C1-strat (paper C, RQ1) — stratified control of the genuineness artefact.

Paper C (RQ1) reads the residual AUC of structural support (0.56-0.64) as an artefact
of the labelling rule: an OSINT edge is genuine iff at least ONE shared community is
genuine on both sides, so pairs that share many communities (enriched for same-org
pairs, which also carry structural support) are over-represented among genuine edges.

This script tests that reading directly. For every candidate edge it records the number
of communities the pair shares (over all OSINT categories) and computes the AUC of
structural support WITHIN strata of that count (pooled over strata: only fabricated-genuine
pairs from the same stratum are compared). If the reading is right, the stratified AUC
falls to ~0.5; if structural support carries signal of its own, it stays above.

Same generator, seeds and fabrication rates as exp_fab_detection.py. Pure stdlib,
deterministic. Output: results/exp_fab_stratified.csv
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))

from graph.build_osint_overlay import _self_table, build_overlay  # noqa: E402
from exp_fab_detection import FAB_RATES, SEEDS, auc, load_structural_support  # noqa: E402

RESULTS = CODE / "results"
OUT = RESULTS / "exp_fab_stratified.csv"
CAP = 4  # strata: 1, 2, 3, >=4 shared communities


def stratified_auc(rows):
    """rows: (stratum, score, is_fab). AUC pooled over within-stratum pairs."""
    by = defaultdict(lambda: ([], []))
    for st, sc, fab in rows:
        by[st][0 if fab else 1].append(sc)
    num = den = 0.0
    for pos, neg in by.values():
        if pos and neg:
            w = len(pos) * len(neg)
            num += auc(pos, neg) * w
            den += w
    return num / den if den else float("nan"), den


def main() -> None:
    supp = load_structural_support()
    org = _self_table()
    out = []
    for seed in SEEDS:
        for fab in FAB_RATES:
            layers, membership = build_overlay(seed, 0.5, fab)
            # communities per twin (all categories), to count shared communities per pair
            comm_members = defaultdict(set)
            for t, cat, comm, _g in membership:
                comm_members[(cat, comm)].add(t)
            n_shared = defaultdict(int)
            for members in comm_members.values():
                for a, b in combinations(sorted(members), 2):
                    n_shared[(a, b)] += 1
            genuine = {}
            for edges in layers.values():
                for k, g in edges.items():
                    genuine[k] = genuine.get(k, False) or g
            rows_struct, rows_struct_org = [], []
            for k, g in genuine.items():
                a, b = k
                st = min(n_shared.get(k, 1), CAP)
                score = -supp.get(k, 0.0)  # oriented: higher = more 'fabricated'
                rows_struct.append((st, score, not g))
                rows_struct_org.append(((st, org[a] == org[b]), score, not g))
            pos = [s for _, s, f in rows_struct if f]
            neg = [s for _, s, f in rows_struct if not f]
            raw = auc(pos, neg)
            strat, npairs = stratified_auc(rows_struct)
            strat2, npairs2 = stratified_auc(rows_struct_org)
            share_fab = defaultdict(lambda: [0, 0])
            for st, _s, f in rows_struct:
                share_fab[st][0 if f else 1] += 1
            out.append(
                {
                    "seed": seed,
                    "fab_rate": fab,
                    "auc_raw": round(raw, 4),
                    "auc_strat_nshared": round(strat, 4),
                    "auc_strat_nshared_sameorg": round(strat2, 4),
                    "pairs_compared_strat": int(npairs),
                    "fab_share_by_stratum": "|".join(
                        f"{st}:{share_fab[st][0] / max(1, sum(share_fab[st])):.3f}"
                        for st in sorted(share_fab)
                    ),
                }
            )
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"[exp_fab_stratified] {len(out)} rows -> {OUT.name}")
    agg = defaultdict(list)
    for r in out:
        agg[r["fab_rate"]].append(r)
    for fab, rs in sorted(agg.items()):
        m = lambda key: sum(r[key] for r in rs) / len(rs)  # noqa: E731
        print(
            f"  fab={fab:<5} raw={m('auc_raw'):.3f} "
            f"strat(n_shared)={m('auc_strat_nshared'):.3f} "
            f"strat(n_shared,same_org)={m('auc_strat_nshared_sameorg'):.3f}"
        )


if __name__ == "__main__":
    main()
