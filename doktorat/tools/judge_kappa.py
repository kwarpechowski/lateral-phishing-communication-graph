# -*- coding: utf-8 -*-
"""Etap 4: kappa Cohena dla walidacji sedziego (judge_validation_*.json).
Per-item: judge_verdict (nq) / judge (hotpotqa) vs human_corrected /
corrected. Wypisuje macierz zgodnosci i kappe."""

import json
from pathlib import Path

CKPT = (
    Path(__file__).resolve().parent.parent.parent / "C-Conference" / "stage2" / "ckpt"
)


def kappa(tp, tn, fp, fn):
    po = (tp + tn) / (tp + tn + fp + fn)
    pj = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (tp + tn + fp + fn) ** 2
    return (po - pj) / (1 - pj), po, pj


def b(x, none_ok=False):
    if x is None and none_ok:
        return None  # brak korekty = zgoda z sedzia
    if isinstance(x, bool):
        return x
    if isinstance(x, str):
        return x.strip().lower() in ("yes", "true", "1", "tak")
    return bool(x)


def main():
    # nq: judge_verdict vs human_corrected
    d = json.loads((CKPT / "judge_validation_nq.json").read_text(encoding="utf-8"))
    tp = tn = fp = fn = 0
    for it in d["items"]:
        j = b(it["judge_verdict"])
        h = b(it["human_corrected"]) if it["human_corrected"] is not None else j
        tp += j and h
        tn += (not j) and (not h)
        fp += j and (not h)
        fn += (not j) and h
    k, po, pj = kappa(tp, tn, fp, fn)
    print(f"NQ: tp={tp} tn={tn} fp={fp} fn={fn} agree={po:.3f} kappa={k:.3f}")

    # hotpotqa: judge vs corrected
    d = json.loads(
        (CKPT / "judge_validation_hotpotqa.json").read_text(encoding="utf-8")
    )
    tp = tn = fp = fn = 0
    for it in d["items"]:
        j = b(it["judge"])
        h = b(it["corrected"]) if it["corrected"] is not None else j
        tp += j and h
        tn += (not j) and (not h)
        fp += j and (not h)
        fn += (not j) and h
    k, po, pj = kappa(tp, tn, fp, fn)
    print(f"HP: tp={tp} tn={tn} fp={fp} fn={fn} agree={po:.3f} kappa={k:.3f}")


if __name__ == "__main__":
    main()
