"""Selekcja warstw (#GP-EXP-9): ile / ktore warstwy sa niezbedne, ktore pomijalne.

Forward greedy selection (dodawaj warstwe o najwiekszym marginalnym AUC) + leave-one-out
z pelnego zestawu (usun warstwe -> spadek AUC). Operuje na PELNYM zestawie warstw:
kontakty + hierarchia + domena + 7 typow OSINT + wspolaktywnosc czasowa + cecha
sp. czasowej (TEMPORAL). Pokazuje minimalny wystarczajacy podzbior i warstwy redundantne.

BJ3/M1: 20 ziaren (jak reszta eksperymentow B); leave-one-out PRZEKAZUJE rhythms=
we wszystkich wariantach (poprzednio warianty bez jednej warstwy niezaleznej od czasu
wywolywaly _eval bez rhythms=, co po cichu wracalo do prawdziwego rytmu z generatora
i znieksztalcalo dropy do ~-0.07). Spadek leave-one-out per seed + sparowany bootstrap
CI (10 000 losowan) -> exp_layer_selection_perseed.csv / _ci.csv (suplement).

Reuzywa modelu zdarzen i _eval z exp_extended (z bezpiecznikiem oracle z BJ3/M1).
Wyjscie: results/exp_layer_selection.csv (+ _perseed.csv, ci/exp_layer_selection_ci.csv).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
RESULTS = CODE / "results"

from experiments.exp_extended import _eval, _prepare  # noqa: E402
from graph.build_layers import build_layers  # noqa: E402
from graph.build_temporal_overlay import coactivity_edges  # noqa: E402

SEEDS = list(range(20))  # BJ3/M1: 20 ziaren jak w reszcie papieru
N_BOOT = 10_000  # BJ3/M1: regula CI z Zasad (10 000 losowan)
TEMPORAL = "TEMPORAL"  # specjalny kandydat (cecha sp. czasowej per-zdarzenie)


def _augment(adj, twins, seed):
    """Dodaj do adj warstwy strukturalne (hierarchia/domena) + wspolaktywnosc czasowa."""
    base = build_layers()
    for nm in ("org_hierarchy", "shared_domain"):
        nbr = {}
        for a, b in base[nm]:
            nbr.setdefault(a, set()).add(b)
            nbr.setdefault(b, set()).add(a)
        adj[nm] = nbr
    nbr = {}
    for a, b in coactivity_edges(twins, seed):
        nbr.setdefault(a, set()).add(b)
        nbr.setdefault(b, set()).add(a)
    adj["temporal_coactivity"] = nbr
    return adj


def _eval_state(per_seed, graph_layers, temporal, rhythms=None):
    """Srednie AUC po ziarnach dla stanu (zbior warstw grafowych, flaga temporal).

    BJ3/M1: rhythms= przekazywane ZAWSZE, gdy temporal=True (bezpiecznik
    w _eval i tak zabroni wywolania bez rytmu estymowanego)."""
    aucs = []
    for seed, (adj, rows, twins) in per_seed.items():
        subset = graph_layers if graph_layers else ["contact"]
        a, _r = _eval(
            adj,
            rows,
            twins,
            seed,
            subset,
            temporal,
            rhythm=rhythms.get(seed) if temporal else None,
        )
        aucs.append(a)
    return float(np.mean(aucs))


def _eval_state_perseed(per_seed, graph_layers, temporal, rhythms):
    """AUC per seed dla stanu (do dropow leave-one-out z CI)."""
    out = {}
    for seed, (adj, rows, twins) in per_seed.items():
        subset = graph_layers if graph_layers else ["contact"]
        a, _r = _eval(
            adj,
            rows,
            twins,
            seed,
            subset,
            temporal,
            rhythm=rhythms.get(seed) if temporal else None,
        )
        out[seed] = a
    return out


def _paired_drop_ci(full_ps, loo_ps, seed=0):
    """BJ3/M1: spadek (full - loo) per seed + sparowany bootstrap 95% CI."""
    seeds = sorted(set(full_ps) & set(loo_ps))
    d = np.array([full_ps[s] - loo_ps[s] for s in seeds], dtype=float)
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), size=(N_BOOT, len(d)))].mean(axis=1)
    return float(d.mean()), float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))


def main():
    # przygotuj dane raz na ziarno
    per_seed = {}
    rhythms = {}
    candidates = None
    for seed in SEEDS:
        adj, names, rows, twins = _prepare(
            seed, 0.5, 0.0, real=True
        )  # realne warstwy z c3-c8
        adj = _augment(adj, twins, seed)
        per_seed[seed] = (adj, rows, twins)
        # R8-B5: rytm estymowany z historii (etykietowo-slepy)
        from exp_tc_ablation import _in_rhythm_stream
        from experiments.week_axis import hist_rows

        rhythms[seed] = _in_rhythm_stream(rows, hist_rows(twins, seed))
        if candidates is None:
            candidates = [k for k in adj] + [
                TEMPORAL
            ]  # wszystkie warstwy grafowe + temporal

    # --- forward greedy selection ---
    selected_graph, temporal_on = [], False
    remaining = set(candidates)
    order = []
    while remaining:
        best, best_auc = None, -1.0
        for c in remaining:
            if c == TEMPORAL:
                auc = _eval_state(per_seed, selected_graph, True, rhythms=rhythms)
            else:
                auc = _eval_state(
                    per_seed, selected_graph + [c], temporal_on, rhythms=rhythms
                )
            if auc > best_auc:
                best, best_auc = c, auc
        order.append((best, round(best_auc, 4)))
        if best == TEMPORAL:
            temporal_on = True
        else:
            selected_graph.append(best)
        remaining.discard(best)
        print(f"  +{best:22s} -> AUC={best_auc:.3f}", flush=True)

    # --- leave-one-out z pelnego zestawu (BJ3/M1: z rhythms= we wszystkich wariantach) ---
    full_graph = [c for c in candidates if c != TEMPORAL]
    full_auc = _eval_state(per_seed, full_graph, True, rhythms=rhythms)
    full_ps = _eval_state_perseed(per_seed, full_graph, True, rhythms)
    loo, perseed_rows, ci_rows = [], [], []
    for c in candidates:
        if c == TEMPORAL:
            loo_ps = _eval_state_perseed(per_seed, full_graph, False, rhythms)
        else:
            loo_ps = _eval_state_perseed(
                per_seed, [x for x in full_graph if x != c], True, rhythms
            )
        for s in sorted(loo_ps):
            perseed_rows.append(
                [c, s, round(loo_ps[s], 4), round(full_ps[s] - loo_ps[s], 4)]
            )
        m, lo, hi = _paired_drop_ci(full_ps, loo_ps)
        loo.append((c, round(full_auc - m, 4), round(lo, 4), round(hi, 4)))
        ci_rows.append([c, round(m, 4), round(lo, 4), round(hi, 4)])
        print(
            f"  LOO {c:22s} drop={full_auc - m:+.4f} CI [{lo:+.4f}, {hi:+.4f}]",
            flush=True,
        )
    loo.sort(key=lambda x: -x[1])

    out = RESULTS / "exp_layer_selection.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "layer", "value"])
        for i, (lay, auc) in enumerate(order, 1):
            w.writerow(["forward_cumulative_auc", f"{i}:{lay}", auc])
        for lay, drop, lo, hi in loo:
            w.writerow(["leave_one_out_drop", lay, drop])
        w.writerow(["full", "all_layers", round(full_auc, 4)])
    out_ps = RESULTS / "exp_layer_selection_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["layer", "seed", "auc_without", "drop_vs_full"])
        w.writerows(perseed_rows)
    out_ci = RESULTS / "exp_layer_selection_loo_ci.csv"
    with out_ci.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["layer", "drop_mean", "ci_lo", "ci_hi", "n_seeds"])
        for r in ci_rows:
            w.writerow(r + [len(full_ps)])
        w.writerow(["full", round(full_auc, 4), "", "", len(full_ps)])

    print(
        f"\n[layer-sel] pelny AUC ({len(candidates)} warstw, {len(SEEDS)} seedow) = {full_auc:.3f}"
    )
    print("[layer-sel] kolejnosc forward (kumulacyjny AUC):")
    for i, (lay, auc) in enumerate(order, 1):
        print(f"   {i:2d}. {lay:22s} {auc:.3f}")
    print("[layer-sel] leave-one-out (spadek AUC po usunieciu, srednia + CI):")
    for lay, drop, lo, hi in loo:
        flag = (
            "NIEZBEDNA (CI bez 0)"
            if lo > 0
            else "koszt (CI bez 0)"
            if hi < 0
            else "pomijalna (CI przez 0)"
        )
        print(f"   {lay:22s} {drop:+.3f} [{lo:+.3f}, {hi:+.3f}]  [{flag}]")
    print(f"[layer-sel] wrote {out} + {out_ps} + {out_ci}")


if __name__ == "__main__":
    main()
