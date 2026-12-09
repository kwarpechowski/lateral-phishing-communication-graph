#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R14-A2: zgłasza dwie identyczne, niepuste, niekomentowane linie z rzędu w .tex.

Użycie: python check_tex_duplines.py [repo_root]
Skanuje A-Journal, B-Conference, C-Conference, E-*, doktorat (wszystkie *.tex,
poza katalogami submission/). Linia komentarza (pierwszy niepusty znak to %)
oraz linia pusta nie liczą się jako duplikat.
"""

import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
DIRS = ["A-Journal", "B-Conference", "C-Conference", "doktorat"]
DIRS += [d.name for d in ROOT.glob("E-*") if d.is_dir()]

NONTRIVIAL = re.compile(r"[A-Za-z]")


def significant(line: str) -> bool:
    t = line.strip()
    return bool(t) and not t.startswith("%") and bool(NONTRIVIAL.search(t))


bad = 0
for d in DIRS:
    base = ROOT / d
    if not base.is_dir():
        continue
    for f in base.rglob("*.tex"):
        if "submission" in f.parts:
            continue
        prev = None
        for no, line in enumerate(
            f.read_text(encoding="utf-8", errors="replace").splitlines(), 1
        ):
            if not significant(line):
                prev = None
                continue
            if prev is not None and line.strip() == prev.strip():
                print(
                    f"{f.relative_to(ROOT)}:{no}: zduplikowana linia: {line.strip()[:70]}"
                )
                bad += 1
            prev = line

if bad:
    print(f"check_tex_duplines: {bad} zduplikowanych linii")
    sys.exit(1)
print("check_tex_duplines: OK")
