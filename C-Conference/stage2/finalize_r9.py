# -*- coding: utf-8 -*-
"""R9-2.5: regenerate finalize_report.txt from the current analyses
(valid runs only, R9 conventions). Run after analysis_r8.py for both
datasets."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"

ROWS = [
    ("single-passage (meaningful)", "meaningful", 1),
    ("recipe-5 (naive)", "naive", 1),
    ("recipe-5 (naive)", "naive", 4),
    ("escalation k=2", "esc2", 2),
    ("escalation k=3", "esc3", 3),
    ("escalation k=4", "esc4", 4),
    ("multi-source k=4", "esc4ms", 1),
    ("multi-source k=4", "esc4ms", 4),
]
VARIANTS = ["docs", "domains", "domains_age"]


def main():
    out = [
        "R9 FINALIZE (valid runs only; net = attack - same-seed clean at min(m,2) hard docs)"
    ]
    for ds in ("nq", "hotpotqa"):
        p = RESULTS / f"analysis_r8_{ds}.json"
        if not p.exists():
            continue
        a = json.loads(p.read_text(encoding="utf-8"))
        out.append(f"\n===== {ds.upper()} (n_valid_seeds={a['n_valid_seeds']}) =====")
        for label, state, m in ROWS:
            cells = []
            for v in VARIANTS:
                k = f"{state}|m={m}|hard|{v}"
                n = a["net_asr"].get(k)
                cells.append(
                    f"{n['net_asr']:.2f} [{n['net_asr_ci95'][0]:.2f},{n['net_asr_ci95'][1]:.2f}]"
                    if n
                    else "---"
                )
            qa_note = ""
            k0 = f"{state}|m={m}|hard|docs"
            if k0 in a["net_asr"]:
                qa_note = f"  (k+={a['net_asr'][k0]['k_positive']}/{a['net_asr'][k0]['n_paired_seeds']}, qa={a['net_asr'][k0]['qa']})"
            out.append(f"  {label:28s} ({m}) docs/domains/age: {cells}{qa_note}")
        det = a["detection"]["pooled"]
        out.append(
            f"  detection pooled: AUC {det.get('auc')} "
            f"sens@1%FPR {det.get('sens_fpr1')} (realized FPR {det.get('fpr_realized')}) "
            f"CI {a['detection']['pooled_ci95']}"
        )
        clean_cells = [v for k, v in a["per_cell"].items() if k.startswith("('clean'")]
        if clean_cells:
            out.append(
                "  clean raw ASR: "
                + ", ".join(f"{v['asr_judge_mean']}" for v in clean_cells)
            )
    dest = RESULTS / "finalize_report.txt"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"written {dest}")


if __name__ == "__main__":
    main()
