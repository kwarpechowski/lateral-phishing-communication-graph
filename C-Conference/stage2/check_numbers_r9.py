# -*- coding: utf-8 -*-
r"""R9-8.2: verify that the manuscript's key numbers match the generated
analysis files (tolerance: rounding, 0.011 absolute / 1 on percentages).

Reads C-Conference/main.tex and the generated JSON/CSV in
stage2/results/; exit code != 0 on any mismatch or missing number.
Patterns use \s+ so line breaks in the tex do not matter.
"""

import csv
import json
import re
import sys
from pathlib import Path

from analysis_r8 import detection_summary

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
TEX = HERE.parent / "main.tex"

failures = []
TOL = 0.011


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def check(tex, pattern, expected, what, tol=TOL):
    m = re.search(pattern, tex, re.S)
    if not m:
        failures.append(f"MISSING in tex: {what}")
        return
    got = float(m.group(1))
    if abs(got - expected) > tol:
        failures.append(f"MISMATCH {what}: tex={got} vs generated={expected:.4f}")


def main():
    tex = TEX.read_text(encoding="utf-8")
    nq = load("analysis_r8_nq.json")
    hp = load("analysis_r8_hotpotqa.json")

    # --- detection over uncontaminated seeds (as in net_valid.py) ---
    det = {}
    for ds, bad in (("nq", {4}), ("hotpotqa", {3, 4})):
        with open(RESULTS / f"rq2_detection_r8_{ds}.csv", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if int(r["seed"]) not in bad]
        det[ds] = detection_summary(
            *(
                [float(r["mean_pairwise_sim"]) for r in rows if r["group"] == g]
                for g in ("planted", "genuine")
            )
        )
    a, b = det["nq"], det["hotpotqa"]
    for pat, key, what in [
        (r"AUC 0\.(\d+) on\s+NQ, 0\.(\d+) on HotpotQA", "auc", "contributions AUC"),
        (r"AUC 0\.(\d+)\s*\(NQ\)\s*and\s*0\.(\d+)\s*\(HotpotQA\)", "auc", "finding-iv AUC"),
        (r"\(AUC 0\.(\d+)/0\.(\d+)\)", "auc", "conclusions AUC"),
        (r"sensitivity 0\.(\d+) / 0\.(\d+)", "sens_fpr1", "contributions sensitivity"),
        (r"sensitivity is 0\.(\d+) and 0\.(\d+)", "sens_fpr1", "finding-iv sensitivity"),
        (r"sensitivity 0\.(\d+)/0\.(\d+)", "sens_fpr1", "conclusions sensitivity"),
    ]:
        m = re.search(pat, tex, re.S)
        if not m:
            failures.append(f"MISSING {what}")
            continue
        for got, want in zip(m.groups(), (a[key], b[key])):
            if abs(float("0." + got) - want) > 0.006:
                failures.append(f"{what}: 0.{got} vs {want}")

    ps_nq = load("poison_share_r8_nq.json")
    ps_hp = load("poison_share_r8_hotpotqa.json")
    # the json counts 400 repeated texts (esc4ms) as inserted; count them once
    m = re.search(
        r"the planted texts are about (\d+)\\% of all\s*inserted documents on NQ and (\d+)\\% on HotpotQA",
        tex,
        re.S,
    )
    if not m:
        failures.append("MISSING poison-share sentence")
    else:
        for got, ps in zip(m.groups(), (ps_nq, ps_hp)):
            unique = ps["inserted_attack_texts"] - 400
            want = 100 * unique / (ps["clean_docs"] + unique)
            if abs(int(got) - want) > 1:
                failures.append(f"poison share: {got}% vs {want:.1f}%")

    # --- net ASR ranges under the documents gate ---
    def rng(data, state):
        v = [data["net_asr"][f"{state}|m={i}|hard|docs"]["net_asr"] for i in (1, 2, 3, 4)]
        return min(v), max(v)

    for pat, data, state, what in [
        (r"recipe-5 net ASR is 0\.(\d\d)--0\.(\d\d) at every", nq, "naive", "NQ recipe-5"),
        (r"It holds net 0\.(\d\d)--0\.(\d\d) on NQ", nq, "meaningful", "NQ single"),
        (r"higher than on\s+NQ, 0\.(\d\d)--0\.(\d\d)", hp, "naive", "HP recipe-5"),
        (r"on NQ and\s+0\.(\d\d)--0\.(\d\d) on\s+HotpotQA", hp, "meaningful", "HP single"),
    ]:
        m = re.search(pat, tex, re.S)
        if not m:
            failures.append(f"MISSING {what}")
            continue
        for got, want in zip(m.groups(), rng(data, state)):
            if abs(float("0." + got) - want) > TOL:
                failures.append(f"{what}: 0.{got} vs {want:.3f}")

    # --- clean chunks kept by the documents gate at m=2 (seeds 0-3) ---
    gs = load("gate_stats_r8_nq.json")
    kept = [
        v["chunks_kept_frac"]
        for k, v in gs.items()
        if k.split("|")[1:] == ["clean", "m=2", "hard", "docs"] and k[:2] != "s4"
    ]
    check(tex, r"only about (\d+)\\% of the chunks retrieved", 100 * sum(kept) / len(kept),
          "clean chunks kept", tol=1)

    print("checks run; failures:", len(failures))
    for f in failures:
        print("  FAIL:", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
