# -*- coding: utf-8 -*-
"""R13-A3: jedno zrodlo highlights — plik A-Journal/highlights.txt.

Generuje blok \\begin{highlights}...\\end{highlights} w A-Journal/main.tex
z punktow w highlights.txt (linie zaczynajace sie od '- '). Idempotentny:
przeladowanie pliku main.tex nie zmienia nic, gdy blok jest aktualny.
Uzycie: python scripts/sync_highlights.py [--check]
  --check  : nie modyfikuje; exit 1 gdy blok w main.tex jest niespojny z plikiem.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "A-Journal" / "main.tex"
HL = ROOT / "A-Journal" / "highlights.txt"

items = [
    l[2:].strip()
    for l in HL.read_text(encoding="utf-8").splitlines()
    if l.startswith("- ")
]
assert 1 <= len(items) <= 5, f"highlights.txt: {len(items)} punktow (limit 5)"
for it in items:
    assert len(it) <= 85, f"za dlugi punkt ({len(it)} znakow): {it}"

block = (
    "\\begin{highlights}\n"
    + "\n".join(f"\\item {it}" for it in items)
    + "\n\\end{highlights}"
)

s = MAIN.read_text(encoding="utf-8")
m = re.search(r"\\begin\{highlights\}.*?\\end\{highlights\}", s, re.S)
assert m, "brak bloku highlights w main.tex"

if "--check" in sys.argv:
    ok = m.group(0) == block
    print("highlights:", "OK (main.tex == highlights.txt)" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)

s = s[: m.start()] + block + s[m.end() :]
MAIN.write_text(s, encoding="utf-8", newline="\n")
print(f"synced: {len(items)} punktow highlights.txt -> main.tex")
