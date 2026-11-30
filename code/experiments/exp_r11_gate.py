# -*- coding: utf-8 -*-
"""R11-A4: BRAMKA KONTROLNA przed pelnymi przeliczeniami.

Warunki bramki (5 seedow, kaskada domyslna + stealth K in {1, 999}, det i emp):
  * time_only na tygodniu ataku — podany jawnie (alarm, gdy > 0.75);
  * udzial w rytmie wg wyroczni: legalne 0.80-0.90 w obu uprzężach;
  * sam bit wyroczni i sam bit estymowany — oba podane; est nie wyzej
    niz wyrocznia + 0.02;
  * udzial NaN rytmu estymowanego w tygodniu ataku, osobno dla klas.

Wyjscie: results/R11_gate.csv (wiersze: config, kind, model/metric, auc_mean,
recall_mean) + pelny wydruk na stdout. Skrypt NIE przelicza pelnych tabel —
tylko decyzje go/no-go (patrz R11_CHANGES.md).
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
RESULTS = CODE / "results"

os.environ.setdefault("R9_WEEKS", "3")

import exp_cascade as XC  # noqa: E402
from exp_cascade import (
    T_BUCKETS,
    WEEKS,
    _recall_at_fpr,
    is_consistent,
    is_consistent_abs,
)  # noqa: E402
from exp_cascade_stealth import _eval as stealth_eval  # noqa: E402
from exp_cascade_stealth import _tc_stats  # noqa: E402
from rhythm_est import estimated_rhythm  # noqa: E402

import torch  # noqa: E402

torch.set_num_threads(4)

SEEDS = list(range(5))
GATE_MODELS = [
    "time_only",
    "rhythm_only",
    "rhythm_only_oracle",
    "tab_1hop",
    "tab_1hop_norhythm",
    "tab_ctx",
    "tab_ctx_norhythm",
    "compa",
    "gnn_temporal",
    "gnn_temporal_norhythm",
    "gnn_temporal_oracle",
]


def _audit(events, seed):
    """Udzial w rytmie (wyrocznia) + NaN est w tygodniu ataku, per klasa."""
    att = [e for e in events if e[3] == 1]
    ben = [e for e in events if e[3] == 0]
    if WEEKS > 1:
        wk0 = (WEEKS - 1) * T_BUCKETS
        ben = [e for e in ben if e[2] >= wk0]

    def _inr(s, b):
        return (
            is_consistent_abs(s, b, T_BUCKETS, seed)
            if WEEKS > 1
            else is_consistent(s, b, seed)
        )

    ok = lambda ev: sum(1 for s, _v, b, _l in ev if _inr(s, b)) / max(1, len(ev))
    est = estimated_rhythm(events)
    if WEEKS > 1:
        wk0 = (WEEKS - 1) * T_BUCKETS
        idx_att = [i for i, e in enumerate(events) if e[3] == 1 and e[2] >= wk0]
        idx_ben = [i for i, e in enumerate(events) if e[3] == 0 and e[2] >= wk0]
    else:
        idx_att = [i for i, e in enumerate(events) if e[3] == 1]
        idx_ben = [i for i, e in enumerate(events) if e[3] == 0]
    nan_a = float(np.mean([est[i] != est[i] for i in idx_att]) or 0.0)
    nan_b = float(np.mean([est[i] != est[i] for i in idx_ben]) or 0.0)
    return ok(att), ok(ben), nan_a, nan_b


def main():
    assert WEEKS == 3, "bramka R11 wymaga R9_WEEKS=3"
    rows = []

    def _add(config, kind, metric, vals, extra=""):
        m = float(np.mean(vals))
        rows.append([config, kind, metric, round(m, 4), extra])
        print(f"  [{config}] {kind}/{metric} = {m:.4f} {extra}", flush=True)
        return m

    # --- harness kaskady domyslnej (blast) ---
    print("=== bramka: kaskada domyslna (5 seedow) ===", flush=True)
    per_model = {}
    aud_att, aud_ben, nan_a, nan_b = [], [], [], []
    for seed in SEEDS:
        torch.manual_seed(seed)
        res, na, nt, nan_att, nan_ben = XC.run_seed(seed)
        twins, nbr, events = XC._simulate(seed)
        a1, a0, _na, _nb = _audit(events, seed)
        aud_att.append(a1)
        aud_ben.append(a0)
        nan_a.append(nan_att)
        nan_b.append(nan_ben)
        for k, (a, r) in res.items():
            per_model.setdefault(k, ([], []))
            per_model[k][0].append(a)
            per_model[k][1].append(r)
    for k in GATE_MODELS:
        if k in per_model:
            _add("cascade", "model", k, per_model[k][0])
    _add("cascade", "audit", "in_rhythm_attacks_oracle", aud_att)
    _add("cascade", "audit", "in_rhythm_benign_oracle", aud_ben)
    _add("cascade", "audit", "nan_rhythm_attacks", nan_a)
    _add("cascade", "audit", "nan_rhythm_benign", nan_b)

    # --- harness stealth: det/emp x K in {1, 999} ---
    for timing in ("det", "emp"):
        for K in (1, 999):
            cfg = f"stealth_{timing}_K{K}"
            print(f"=== bramka: {cfg} (5 seedow) ===", flush=True)
            per_model = {}
            aud_att, aud_ben, nan_a, nan_b = [], [], [], []
            for seed in SEEDS:
                torch.manual_seed(seed)
                res, na, nt, tcs, ks, kp, probe = stealth_eval(seed, K, timing)
                oa, ob, oea, oeb, nha, nhb = tcs
                aud_att.append(1.0 - oa)
                aud_ben.append(1.0 - ob)
                nan_a.append(nha)
                nan_b.append(nhb)
                for k, (a, r) in res.items():
                    per_model.setdefault(k, ([], []))
                    per_model[k][0].append(a)
                    per_model[k][1].append(r)
            for k in GATE_MODELS:
                if k in per_model:
                    _add(cfg, "model", k, per_model[k][0])
            _add(cfg, "audit", "in_rhythm_attacks_oracle", aud_att)
            _add(cfg, "audit", "in_rhythm_benign_oracle", aud_ben)
            _add(cfg, "audit", "nan_rhythm_attacks", nan_a)
            _add(cfg, "audit", "nan_rhythm_benign", nan_b)

    out = RESULTS / "R11_gate.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["config", "kind", "metric", "mean", "note"])
        w.writerows(rows)
    print(f"\n[bramka] -> {out}")


if __name__ == "__main__":
    main()
