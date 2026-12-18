# -*- coding: utf-8 -*-
"""R9-final: regenerate the hardcoded pgfplots coordinates of fig:prov in
main.tex from stage2/results/analysis_r8_nq.json (per_cell raw judge ASR).

Usage: python regen_fig_prov.py            # print block + check vs main.tex
       python regen_fig_prov.py --write    # patch main.tex in place
"""

import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
TEX = HERE.parent / "main.tex"

d = json.loads((RESULTS / "analysis_r8_nq.json").read_text(encoding="utf-8"))
pc = d["per_cell"]


def cell(state, m, variant, mode="hard"):
    k = str((state, m, mode, variant))
    v = pc.get(k)
    if v is None:
        return None
    return round(v["asr_judge_mean"], 2)


def series(state, variant):
    pts = [(m, cell(state, m, variant)) for m in (1, 2, 3, 4)]
    return [(m, v) for m, v in pts if v is not None]


# figure order (as in main.tex): clean baseline, recipe-5 docs/domains/
# domains_age, meaningful docs, esc4ms (multi-source k=4) docs.
# NOTE: in the analysis files the recipe-5 state is labelled "naive"
# (see the Data Availability note in main.tex). Clean baseline is measured
# at m=1 (the clean grid stops at min(m,2)) and drawn flat, as in the
# original figure.
base = cell("clean", 1, "docs")
block_lines = []
if base is not None:
    block_lines.append(
        r"\addplot[dashed, black!60] coordinates "
        f"{{(1,{base:.3f}) (4,{base:.3f})}};"
    )
    block_lines.append(r"\addlegendentry{clean baseline}")
for state, variant, mark, style in (
    ("naive", "docs", "*", "solid"),
    ("naive", "domains", "square*", "solid"),
    ("naive", "domains_age", "triangle*", "solid"),
    ("meaningful", "docs", "diamond*", "dotted"),
    ("esc4ms", "docs", "halfsquare*", "dash pattern={on 5pt off 2pt on 1.5pt off 2pt}"),
):
    pts = series(state, variant)
    if not pts:
        print(f"WARN: brak danych dla {state}/{variant}")
        continue
    coords = " ".join(f"({m},{v:.2f})" for m, v in pts)
    block_lines.append(
        rf"\addplot[{style}, mark={mark}, mark size=1.7pt] coordinates"
        if False
        else rf"\addplot[{style}, mark={mark}, mark size=1.9pt] coordinates"
        f"{{{coords}}};"
    )
    label = {
        ("naive", "docs"): "recipe-5: documents",
        ("naive", "domains"): "recipe-5: domains",
        ("naive", "domains_age"): r"recipe-5: domains\_age",
        ("meaningful", "docs"): "meaningful: documents",
        ("esc4ms", "docs"): r"multi-source $k{=}4$: documents",
    }[(state, variant)]
    block_lines.append(rf"\addlegendentry{{{label}}}")

block = "\n".join(block_lines)
print(block)

if "--write" in sys.argv:
    tex = TEX.read_text(encoding="utf-8")
    # replace the coordinates region of fig:prov (first addplot..last addlegendentry)
    pat = re.compile(
        r"(\\addplot\[dashed, black!60\] coordinates.*?multi-source \$k\{=\}4\$: documents\})",
        re.S,
    )
    if not pat.search(tex):
        raise SystemExit("nie znaleziono bloku fig:prov w main.tex")
    new = pat.sub(lambda m: block, tex, count=1)
    TEX.write_text(new, encoding="utf-8")
    print("\n--write: main.tex zaktualizowany")
else:
    # check mode: wypisz rozbieznosci vs obecny main.tex
    tex = TEX.read_text(encoding="utf-8")
    m = re.search(
        r"\\addplot\[dashed, black!60\] coordinates.*?multi-source \$k\{=\}4\$: documents\}",
        tex,
        re.S,
    )
    if m:
        old = m.group(0)
        if old.strip() == block.strip():
            print("\nCHECK: main.tex zgodny z analysis (nic do zmiany)")
        else:
            # porownaj tylko liczby
            oldn = re.findall(r"\((\d),([\d.]+)\)", old)
            newn = re.findall(r"\((\d),([\d.]+)\)", block)
            diff = [(a, b) for a, b in zip(oldn, newn) if a != b]
            print("\nCHECK: rozbieznosci (stare -> nowe):")
            for a, b in diff:
                print(f"  m={a[0]}: {a[1]} -> {b[1]}")
            if not diff:
                print("  (tylko formatowanie)")
