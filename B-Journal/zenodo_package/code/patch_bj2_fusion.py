# -*- coding: utf-8 -*-
"""Patch BJ2: (1) week_axis.week_rhythm + sender_idx (bug M0b: fuzja miala
nadawce na [2], nie [0]); (2) exp_content_fusion na warstwach Tab. 1
(realne OSINT z build_layers zamiast parametrycznej nakladki build_overlay)
+ per-seed dump do CI (M6)."""

import io

# 1) week_axis: sender_idx
p = "experiments/week_axis.py"
src = io.open(p, encoding="utf-8").read()
src = src.replace(
    "def week_rhythm(hist, eval_rows, bucket_idx: int):",
    "def week_rhythm(hist, eval_rows, bucket_idx: int, sender_idx: int = 0):",
)
src = src.replace(
    """    hist   : sekwencja (sender, abs_kubel) z tygodni 0..1 (hist_rows)
    eval_rows: wiersze zdarzen eval; nadawca na pozycji 0, kubel absolutny
               (juz przez eval_abs_bucket) na pozycji bucket_idx""",
    """    hist   : sekwencja (sender, abs_kubel) z tygodni 0..1 (hist_rows)
    eval_rows: wiersze zdarzen eval; nadawca na pozycji sender_idx (domyslnie 0),
               kubel absolutny (juz przez eval_abs_bucket) na pozycji bucket_idx""",
)
src = src.replace(
    "    stream += [\n        (r[0], r[bucket_idx]) for r in eval_rows\n    ]",
    "    stream += [\n        (r[sender_idx], r[bucket_idx]) for r in eval_rows\n    ]",
)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("week_axis: sender_idx OK")

# 2) exp_content_fusion: sender_idx=2 + realne warstwy Tab. 1 + perseed
p = "experiments/exp_content_fusion.py"
src = io.open(p, encoding="utf-8").read()
src = src.replace(
    'OSINT = ["osint_mailing_list", "osint_oss_project", "osint_affiliation"]',
    """# BJ2/M6: warstwy z Tab. 1 (realne pola blizniaka c3-c8), jak w reszcie papieru;
# poprzednio parametryczna nakladka build_overlay (3 warstwy).
OSINT = [
    "osint_conference",
    "osint_certification",
    "osint_skill",
    "osint_routine",
    "osint_event",
    "osint_pretext",
    "osint_platform",
    "interest_sim",
]""",
)
src = src.replace(
    """    base = build_layers()
    ov, _ = build_overlay(seed=seed, p_cross=0.5, fabrication_rate=0.0)
    layers = {"contact": base["contact"], **ov}""",
    """    base = build_layers()
    layers = {"contact": base["contact"], **{L: base[L] for L in OSINT}}""",
)
src = src.replace(
    "    rhythm_est = week_rhythm(hist_rows(twins, seed), rows, bucket_idx=5)",
    "    # BJ2/M0b FIX: nadawca w wierszu fuzji jest na pozycji 2 (tekst na 0)\n"
    "    rhythm_est = week_rhythm(hist_rows(twins, seed), rows, bucket_idx=5, sender_idx=2)",
)
# per-seed dump do CI
if "perseed" not in src:
    src = src.replace(
        """def main():""",
        """def main():
    import csv as _csv""",
        1,
    )
    src = src.replace(
        """    print(f"[content-fusion] wrote {out}")""",
        """    out_ps = RESULTS / "exp_content_fusion_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = _csv.writer(f)
        w.writerow(["seed", "regime", "content_auc", "mux_auc", "fusion_auc"])
        for seed, per in _perseed.items():
            for reg, vals in per.items():
                w.writerow([seed, reg] + [round(v, 4) for v in vals])
    print(f"[content-fusion] per-seed -> {out_ps}")

    print(f"[content-fusion] wrote {out}")""",
    )
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("content_fusion: warstwy Tab.1 + sender_idx=2 OK (perseed DOPISE)")
