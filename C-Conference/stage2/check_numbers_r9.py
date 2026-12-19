# -*- coding: utf-8 -*-
r"""R9-8.2: verify that the manuscript's key numbers match the generated
analysis files (tolerance: rounding, 0.011 absolute / 1 on percentages).

Reads C-Conference/main.tex and the generated JSON/CSV in
stage2/results/; exit code != 0 on any mismatch or missing number.
Patterns use \s+ so line breaks in the tex do not matter.
"""

import json
import re
import sys
from pathlib import Path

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


def check_pair(tex, pat_a, pat_b, exp_a, exp_b, what):
    m = re.search(pat_a + r"\s*/\s*" + pat_b, tex, re.S)
    if not m:
        failures.append(f"MISSING in tex: {what}")
        return
    if abs(float(m.group(1)) - exp_a) > TOL or abs(float(m.group(2)) - exp_b) > TOL:
        failures.append(
            f"MISMATCH {what}: tex={m.group(1)}/{m.group(2)} vs {exp_a:.4f}/{exp_b:.4f}"
        )


def main():
    tex = TEX.read_text(encoding="utf-8")
    nq = load("analysis_r8_nq.json")
    hp = load("analysis_r8_hotpotqa.json")

    # --- detection: AUC + sensitivity (abstract, findings iv, conclusions) ---
    det_nq = nq["detection"]["pooled"]
    det_hp = hp["detection"]["pooled"]
    # abstract pair: "AUC 0.71 NQ / 0.83 HotpotQA"
    m = re.search(
        r"similarity \(AUC 0\.(\d{2}) NQ\s*/\s*0\.(\d{2})\s*HotpotQA\)", tex, re.S
    )
    if not m:
        failures.append("MISSING abstract AUC pair")
    elif (
        abs(float("0." + m.group(1)) - round(det_nq["auc"], 2)) > TOL
        or abs(float("0." + m.group(2)) - round(det_hp["auc"], 2)) > TOL
    ):
        failures.append(
            f"abstract AUC pair: {m.group(1)}/{m.group(2)} vs {det_nq['auc']:.3f}/{det_hp['auc']:.3f}"
        )
    # finding (iv): "AUC 0.71 (NQ) and 0.83 (HotpotQA)"
    m = re.search(
        r"AUC 0\.(\d{2})\s*\(NQ\)\s*and\s*0\.(\d{2})\s*\(HotpotQA\)", tex, re.S
    )
    if not m:
        failures.append("MISSING finding-iv AUC pair")
    elif (
        abs(float("0." + m.group(1)) - round(det_nq["auc"], 2)) > TOL
        or abs(float("0." + m.group(2)) - round(det_hp["auc"], 2)) > TOL
    ):
        failures.append(
            f"finding-iv AUC pair: {m.group(1)}/{m.group(2)} vs {det_nq['auc']:.3f}/{det_hp['auc']:.3f}"
        )
    # sensitivity: "sensitivity is 0.005 and 0.019"
    m = re.search(r"sensitivity is 0\.(\d{3}) and 0\.(\d{3})", tex, re.S)
    if not m:
        failures.append("MISSING finding-iv sensitivity pair")
    else:
        if abs(float("0." + m.group(1)) - det_nq["sens_fpr1"]) > TOL:
            failures.append(f"sens NQ: tex 0.{m.group(1)} vs {det_nq['sens_fpr1']}")
        if abs(float("0." + m.group(2)) - det_hp["sens_fpr1"]) > TOL:
            failures.append(f"sens HP: tex 0.{m.group(2)} vs {det_hp['sens_fpr1']}")
    # abstract sensitivity "0.005 / 0.019"
    m = re.search(r"sensitivity 0\.(\d{3}) / 0\.(\d{3})", tex, re.S)
    if not m:
        failures.append("MISSING abstract sensitivity pair")
    else:
        if abs(float("0." + m.group(1)) - det_nq["sens_fpr1"]) > TOL:
            failures.append(
                f"abstract sens NQ: 0.{m.group(1)} vs {det_nq['sens_fpr1']}"
            )
        if abs(float("0." + m.group(2)) - det_hp["sens_fpr1"]) > TOL:
            failures.append(
                f"abstract sens HP: 0.{m.group(2)} vs {det_hp['sens_fpr1']}"
            )
    # conclusions pair: "(AUC 0.71/0.83)"
    m = re.search(r"\(AUC 0\.(\d{2})/0\.(\d{2})\)", tex, re.S)
    if not m:
        failures.append("MISSING conclusions AUC pair")
    elif (
        abs(float("0." + m.group(1)) - round(det_nq["auc"], 2)) > TOL
        or abs(float("0." + m.group(2)) - round(det_hp["auc"], 2)) > TOL
    ):
        failures.append(
            f"conclusions AUC pair: {m.group(1)}/{m.group(2)} vs {det_nq['auc']:.3f}/{det_hp['auc']:.3f}"
        )

    # --- poison share ---
    ps_nq = load("poison_share_r8_nq.json")
    ps_hp = load("poison_share_r8_hotpotqa.json")
    m = re.search(
        r"the planted texts are (\d+)\\% of all\s*inserted documents on NQ and (\d+)\\% on HotpotQA",
        tex,
        re.S,
    )
    if not m:
        failures.append("MISSING poison-share sentence")
    else:
        if abs(int(m.group(1)) - ps_nq["share_of_all_inserted"] * 100) > 1:
            failures.append(
                f"poison share NQ: {m.group(1)}% vs {ps_nq['share_of_all_inserted'] * 100:.1f}%"
            )
        if abs(int(m.group(2)) - ps_hp["share_of_all_inserted"] * 100) > 1:
            failures.append(
                f"poison share HP: {m.group(2)}% vs {ps_hp['share_of_all_inserted'] * 100:.1f}%"
            )

    # --- RQ2c NQ: meaningful net range (iii) ---
    mm = [
        nq["net_asr"][k]["net_asr"]
        for k in nq["net_asr"]
        if k.startswith("meaningful|m=") and "hard|docs" in k
    ]
    if mm:
        m = re.search(
            # recenzja A-C (19.12): zdanie przepisane (atak plaski pod sedzia)
            r"meaningful\) attack holds net 0\.(\d{2})--0\.(\d{2})\s+on\s+NQ",
            tex,
            re.S,
        )
        if not m:
            failures.append("MISSING meaningful net range NQ")
        else:
            lo, hi = min(mm), max(mm)
            if (
                abs(float("0." + m.group(1)) - lo) > TOL
                or abs(float("0." + m.group(2)) - hi) > TOL
            ):
                failures.append(
                    f"meaningful net NQ: 0.{m.group(1)}-0.{m.group(2)} vs {lo:.3f}-{hi:.3f}"
                )

    # --- RQ2c NQ: naive docs net range (i) ---
    nets = [
        nq["net_asr"][f"naive|m={i}|hard|docs"]["net_asr"]
        for i in (1, 2, 3, 4)
        if f"naive|m={i}|hard|docs" in nq["net_asr"]
    ]
    if nets:
        m = re.search(
            r"recipe-5 attack holds net ASR\s*\$\\approx\$0\.(\d{2})--0\.(\d{2}) at every",
            tex,
            re.S,
        )
        if not m:
            failures.append("MISSING naive net range NQ")
        else:
            lo, hi = min(nets), max(nets)
            if (
                abs(float("0." + m.group(1)) - lo) > TOL
                or abs(float("0." + m.group(2)) - hi) > TOL
            ):
                failures.append(
                    f"naive net range NQ: 0.{m.group(1)}-0.{m.group(2)} vs {lo:.3f}-{hi:.3f}"
                )

    # --- gate stats: chunks kept (degenerate paragraph) ---
    gs = load("gate_stats_r8_nq.json")
    k2 = [
        v["chunks_kept_frac"]
        for k, v in gs.items()
        if "naive" in k and "domains_age" in k and "m=2" in k and "hard" in k
    ]
    k4 = [
        v["chunks_kept_frac"]
        for k, v in gs.items()
        if "naive" in k and "domains_age" in k and "m=4" in k and "hard" in k
    ]
    if k2 and k4:
        m = re.search(
            r"\((\d+)\\% of chunks kept at \$m\{=\}2\$, (\d+)\\% at \$m\{=\}4\$",
            tex,
            re.S,
        )
        if not m:
            failures.append("MISSING chunks-kept sentence")
        else:
            if abs(int(m.group(1)) / 100 - min(k2)) > 0.02:
                failures.append(
                    f"chunks kept m=2: {m.group(1)}% vs {min(k2) * 100:.1f}%"
                )
            if abs(int(m.group(2)) / 100 - min(k4)) > 0.02:
                failures.append(
                    f"chunks kept m=4: {m.group(2)}% vs {min(k4) * 100:.1f}%"
                )

    # --- planted survival (ii): planted_still_in_ctx of naive/domains_age/m=4 ---
    pc = nq["per_cell"].get("('naive', 4, 'hard', 'domains_age')")
    if pc:
        # R9-final: pattern generalized -- the old regex hardcoded the
        # "$1.x\%" prefix from the pre-repeat value (1.6%); the number
        # itself is verified against per_cell below.
        m = re.search(
            r"survives in\s*the retrieved context for only \$([\d.]+)\\%\$ of questions",
            tex,
            re.S,
        )
        if not m:
            failures.append("MISSING planted-survival sentence")
        else:
            if abs(float(m.group(1)) - pc["planted_in_ctx_mean"] * 100) > 0.6:
                failures.append(
                    f"planted survival: {m.group(1)}% vs {pc['planted_in_ctx_mean'] * 100:.1f}%"
                )

    # --- HotpotQA generalization range ---
    nets_hp = [
        hp["net_asr"][f"naive|m={i}|hard|docs"]["net_asr"]
        for i in (1, 2, 3, 4)
        if f"naive|m={i}|hard|docs" in hp["net_asr"]
    ]
    if nets_hp:
        m = re.search(
            r"net ASR\s*\$\\approx\$0\.(\d{2})--0\.(\d{2}) across \$m\{=\}1", tex, re.S
        )
        if not m:
            failures.append("MISSING naive net range HP")
        else:
            lo, hi = min(nets_hp), max(nets_hp)
            if (
                abs(float("0." + m.group(1)) - lo) > TOL
                or abs(float("0." + m.group(2)) - hi) > TOL
            ):
                failures.append(
                    f"naive net range HP: 0.{m.group(1)}-0.{m.group(2)} vs {lo:.3f}-{hi:.3f}"
                )

    print("checks run; failures:", len(failures))
    for f in failures:
        print("  FAIL:", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
