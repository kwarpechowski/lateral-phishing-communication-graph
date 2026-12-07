# -*- coding: utf-8 -*-
"""BJ2: normalizuj fragmenty tabel B-Journal/tables/*.tex do LF + trailing newline."""

import glob
import io

fixed = []
for f in glob.glob("tables/*.tex"):
    data = io.open(f, encoding="utf-8", newline="").read()
    clean = data.replace("\r\n", "\n").replace("\r", "")
    if clean and not clean.endswith("\n"):
        clean += "\n"
    if clean != data:
        io.open(f, "w", encoding="utf-8", newline="\n").write(clean)
        fixed.append(f)
print("naprawione:", fixed)
