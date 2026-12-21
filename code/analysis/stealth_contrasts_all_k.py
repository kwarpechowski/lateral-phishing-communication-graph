"""Kontrasty sygnału odbiorczego wobec detekcji wolumetrycznej na KAŻDYM poziomie skrytości K.

Uzupełnia kontrast w punkcie K=2 (rozdział kaskadowy rozprawy): ten sam test Wilcoxona
po ziarnach i ta sama delta Cliffa, ale dla wszystkich K i obu harmonogramów, z poprawką
Holma na 20 porównań.

Wejście: results/exp_cascade_stealth_weeks3_perseed.csv
Wyjście: results/exp_cascade_stealth_weeks3_contrasts.csv
Uruchomienie z katalogu code/: python analysis/stealth_contrasts_all_k.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

RESULTS = Path(__file__).resolve().parent.parent / "results"


def holm(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for i, idx in enumerate(order):
        running = max(running, min(1.0, (len(p) - i) * p[idx]))
        adj[idx] = running
    return adj


def main():
    d = pd.read_csv(RESULTS / "exp_cascade_stealth_weeks3_perseed.csv")
    rows = []
    for timing in ("det", "emp"):
        for k in sorted(d.K.unique()):
            s = d[(d.timing == timing) & (d.K == k)].pivot(
                index="seed", columns="model", values="auc"
            )
            for model in ("gnn_temporal", "tab_ctx"):
                diff = s[model] - s["compa"]
                p = wilcoxon(s[model], s["compa"]).pvalue
                cliff = np.sign(np.subtract.outer(s[model].values, s["compa"].values)).mean()
                rows.append([timing, k, model, len(diff), round(diff.mean(), 4), p, round(cliff, 3)])
    out = pd.DataFrame(rows, columns=["timing", "K", "model", "n_seeds", "diff_auc_vs_compa",
                                      "p_wilcoxon", "cliff_delta"])
    out["p_holm"] = holm(out["p_wilcoxon"])
    out.to_csv(RESULTS / "exp_cascade_stealth_weeks3_contrasts.csv", index=False)
    print(out.to_string())

    # ten sam test wobec kontroli samego numeru kubełka (time_only), która mierzy
    # resztkową sygnaturę iniekcji
    rows = []
    for timing in ("det", "emp"):
        for k in sorted(d.K.unique()):
            s = d[(d.timing == timing) & (d.K == k)].pivot(
                index="seed", columns="model", values="auc"
            )
            for model in ("gnn_temporal", "tab_ctx"):
                diff = s[model] - s["time_only"]
                p = wilcoxon(s[model], s["time_only"]).pvalue
                rows.append([timing, k, model, len(diff), round(s["time_only"].mean(), 4),
                             round(s[model].mean(), 4), round(diff.mean(), 4), p])
    out2 = pd.DataFrame(rows, columns=["timing", "K", "model", "n_seeds", "auc_time_only",
                                       "auc_model", "diff_vs_time_only", "p_wilcoxon"])
    out2["p_holm"] = holm(out2["p_wilcoxon"])
    out2.to_csv(RESULTS / "exp_cascade_stealth_weeks3_vs_time_only.csv", index=False)
    print(out2.to_string())


if __name__ == "__main__":
    main()
