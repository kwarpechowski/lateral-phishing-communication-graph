"""R19-E (R19_PREREG.md): sklad atakow na Enronie i czulosc pelnego multipleksu rozbita na kanaly.

Pomiar, bez nowych hipotez. Ten sam generator (exp_enron_events.events_offhours) i ten sam
protokol co tab. 6.5 (exp_enron_temporal_split: podzial po nadawcach, warstwy i rytm z wczesnych
60% w trybie split). Dla kazdego ziarna:
  * odsetek atakow off-graph, ktorych nadawca jest kontaktem ofiary (pelna historia / wczesne 60%),
  * AUC i czulosc@1% warstwy czasowej i pelnego multipleksu osobno dla kanalu przejec i off-graph
    (zbior testowy: legalne testowe + ataki testowe danego kanalu), w obu konwencjach progu.

Uzycie (z katalogu code/): ENRON_MAILDIR=.../maildir python experiments/exp_r19_enron.py
Wyjscie: results/r19_enron_channels_perseed.csv, results/r19_enron_channels.csv
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.metrics import roc_auc_score, roc_curve

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_enron_temporal_split as T  # noqa: E402
from exp_enron_events import events_offhours  # noqa: E402

RESULTS = Path(__file__).resolve().parent.parent / "results"
SEEDS = T.SEEDS  # 20 ziaren, jak tab. 6.5


def recall_det(y, s, t=0.01):
    """Konwencja deterministyczna: najwieksze TPR przy FPR <= t (bez dzielenia remisow)."""
    fpr, tpr, _ = roc_curve(y, s)
    ok = fpr <= t
    return float(tpr[ok].max()) if ok.any() else 0.0


def is_contact(a, b, contact):
    return (b in contact.get(a, set())) or (a in contact.get(b, set()))


def main():
    if not T.ENRON.exists():
        print(f"[r19-E] brak maildira {T.ENRON}")
        return
    (sent, eval_msgs, active_full, active_early, contact, corecip, domain,
     contact_early, corecip_early) = T.parse()
    msgs = {s: [(r, b) for r, b, _e in v] for s, v in eval_msgs.items()}
    perseed = []
    for seed in SEEDS:
        for mode, rhythm, cl, cc in (
            ("split", active_early, contact_early, corecip_early),
            ("leaky", active_full, contact, corecip),
        ):
            ch = []
            rows = events_offhours(msgs, rhythm, contact, seed, 0.0, T.N_BUCKETS, channels=ch)
            ch = np.array(ch)
            y = np.array([r[2] for r in rows])
            # sklad kanalu off-graph (tylko raz na ziarno, niezaleznie od trybu)
            if mode == "split":
                og = [r for r, c in zip(rows, ch) if c == "offgraph"]
                perseed.append([seed, "composition", "n_attack", "", len([1 for c in ch if c != "benign"])])
                perseed.append([seed, "composition", "n_offgraph", "", len(og)])
                perseed.append([seed, "composition", "offgraph_contact_full", "",
                                round(float(np.mean([is_contact(s, v, contact) for s, v, _l, _b in og])), 4) if og else ""])
                perseed.append([seed, "composition", "offgraph_contact_early", "",
                                round(float(np.mean([is_contact(s, v, contact_early) for s, v, _l, _b in og])), 4) if og else ""])
            # podzial jak T._eval (po nadawcach)
            snd = [r[0] for r in rows]
            order = sorted(set(snd))
            te_s = set(np.array(order)[np.random.default_rng(seed).permutation(len(order))[: max(1, len(order) // 3)]])
            te = np.array([x in te_s for x in snd])
            tr = ~te
            for tag, full in (("temporal", False), ("full", True)):
                X = T._feat(rows, cl if full else contact, cc if full else corecip, domain, rhythm, full)
                clf = LGBMClassifier(n_jobs=1, random_state=42, n_estimators=150, verbose=-1).fit(X[tr], y[tr])
                sc = clf.predict_proba(X[te])[:, 1]
                yte, chte = y[te], ch[te]
                for chan in ("all", "takeover", "offgraph"):
                    m = (yte == 0) | (chte == chan) if chan != "all" else np.ones(len(yte), bool)
                    yy, ss = yte[m], sc[m]
                    if yy.min() == yy.max():
                        continue
                    perseed.append([seed, mode, f"{tag}_auc", chan, round(float(roc_auc_score(yy, ss)), 4)])
                    perseed.append([seed, mode, f"{tag}_r1_exp", chan, round(T._recall_at_fpr(yy, ss, 0.01), 4)])
                    perseed.append([seed, mode, f"{tag}_r1_det", chan, round(recall_det(yy, ss, 0.01), 4)])
        print(f"[r19-E] seed {seed} done", flush=True)
    with (RESULTS / "r19_enron_channels_perseed.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seed", "mode", "metric", "channel", "value"])
        w.writerows(perseed)
    agg = defaultdict(list)
    for seed, mode, metric, chan, v in perseed:
        if v != "":
            agg[(mode, metric, chan)].append(float(v))
    with (RESULTS / "r19_enron_channels.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "metric", "channel", "mean", "min", "max", "n_seeds"])
        for (mode, metric, chan), v in sorted(agg.items()):
            w.writerow([mode, metric, chan, round(float(np.mean(v)), 4), round(min(v), 4), round(max(v), 4), len(v)])
    print("[r19-E] -> results/r19_enron_channels{,_perseed}.csv", flush=True)


if __name__ == "__main__":
    from r18_env import ensure_hashseed

    ensure_hashseed()
    main()
