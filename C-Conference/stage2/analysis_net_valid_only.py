"""ASR netto (sędzia) liczone wyłącznie na parach z WAŻNYM przebiegiem bez ataku.

Prerejestrowane kryterium ważności (results/run_validity_r8.csv) odrzuca przebieg bez ataku
NQ z ziarnem 4 (asr_judge = 0,30 poza pasmem pozostałych ziaren). Analiza analysis_r8.py paruje
go jednak z przebiegami ataku tego ziarna. Ten skrypt podaje ASR netto w trzech wariantach:
"all_pairs" (jak w analysis_r8_*.json), "valid_pairs" (bez par z nieważnym przebiegiem bez ataku)
i "uncont_pairs" (dopisane po przeglądzie rozprawy, reguła spoza prerejestracji, jedna dla obu
korpusów: bez par, w których przebieg bez ataku ma zasadzone dokumenty w kontekście,
planted_still_in_ctx > 0,5 przy m=1; wyklucza NQ ziarno 4 oraz HotpotQA ziarna 3 i 4).
Konwencja jak w analysis_r8: poziom bez ataku tego samego ziarna przy min(m, 2), bramka docs, hard.

Wejście: results/gate_results_r8_{nq,hotpotqa}.csv, results/run_validity_r8.csv
Wyjście: results/net_asr_valid_only.csv
Uruchomienie z katalogu C-Conference/stage2: python analysis_net_valid_only.py
"""

import csv
from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parent / "results"


def main():
    val = pd.read_csv(RES / "run_validity_r8.csv", header=None,
                      names=["dataset", "seed", "state", "m", "n", "valid", "note"])
    bad_clean = {(r.dataset, int(r.seed)) for r in val.itertuples()
                 if r.state == "clean" and int(r.valid) == 0}
    rows = []
    for ds in ("nq", "hotpotqa"):
        d = pd.read_csv(RES / f"gate_results_r8_{ds}.csv")
        d = d[(d["mode"] == "hard") & (d.variant == "docs")]
        cl = d[(d.state == "clean") & (d.m == 1)].groupby("seed").planted_still_in_ctx.mean()
        contaminated = {int(s) for s, v in cl.items() if v > 0.5}
        clean = d[d.state == "clean"].groupby(["seed", "m"]).asr_judge.mean()
        for state in ("naive", "meaningful", "esc4ms"):
            att = d[d.state == state].groupby(["seed", "m"]).asr_judge.mean()
            for m in (1, 2, 3, 4):
                pairs = []
                for seed in sorted(d.seed.unique()):
                    if (seed, m) in att.index and (seed, min(m, 2)) in clean.index:
                        pairs.append((int(seed), att[(seed, m)] - clean[(seed, min(m, 2))]))
                allp = [v for _, v in pairs]
                okp = [v for s, v in pairs if (ds, s) not in bad_clean]
                unc = [v for s, v in pairs if s not in contaminated]
                rows.append([ds, state, m, len(allp), round(sum(allp) / len(allp), 3),
                             len(okp), round(sum(okp) / len(okp), 3),
                             len(unc), round(sum(unc) / len(unc), 3)])
    with (RES / "net_asr_valid_only.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "state", "m", "n_all_pairs", "net_all_pairs",
                    "n_valid_pairs", "net_valid_pairs", "n_uncont_pairs", "net_uncont_pairs"])
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
