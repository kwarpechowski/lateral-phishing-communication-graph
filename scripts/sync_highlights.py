# -*- coding: utf-8 -*-
"""R13-A3 / BJ1-R6: jedno zrodlo highlights — A-Journal i B-Journal.

Generuje blok \\begin{highlights}...\\end{highlights} w main.tex kazdego
dokumentu z punktow w highlights.txt. Formaty pliku:
  A-Journal: linie zaczynajace sie od '- '
  B-Journal: kazda niepusta linia = jeden punkt
Idempotentny. Waliduje limit 5 punktow i 85 znakow.
Uzycie: python scripts/sync_highlights.py [--check]
  --check  : nie modyfikuje; exit 1 gdy blok w main.tex jest niespojny z plikiem.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = [
    (ROOT / "A-Journal", "- "),
    (ROOT / "B-Journal", None),
]


def load_items(directory: Path, bullet):
    lines = (directory / "highlights.txt").read_text(encoding="utf-8").splitlines()
    if bullet:
        items = [l[len(bullet) :].strip() for l in lines if l.startswith(bullet)]
    else:
        items = [l.strip() for l in lines if l.strip()]
    assert 1 <= len(items) <= 5, f"{directory}: {len(items)} punktow (limit 5)"
    for it in items:
        assert len(it) <= 85, f"{directory}: za dlugi punkt ({len(it)} znakow): {it}"
    return items


def tex_escape(text):
    # highlights.txt to zwykly tekst (trafia tez do .docx); w LaTeX-u '%' zaczyna komentarz
    # i ucina punkt (JISA, 21.12.2026: "(50% of attackers)" -> "(50" w PDF).
    return re.sub(r"(?<!\\)([%&#_$])", r"\\\1", text)


def block_of(items):
    return (
        "\\begin{highlights}\n"
        + "\n".join(f"\\item {tex_escape(it)}" for it in items)
        + "\n\\end{highlights}"
    )


check = "--check" in sys.argv
status = 0
for directory, bullet in DOCS:
    main = directory / "main.tex"
    if not main.exists():
        continue
    items = load_items(directory, bullet)
    block = block_of(items)
    s = main.read_text(encoding="utf-8")
    m = re.search(r"\\begin\{highlights\}.*?\\end\{highlights\}", s, re.S)
    assert m, f"{directory}: brak bloku highlights w main.tex"
    if check:
        ok = m.group(0) == block
        print(f"highlights {directory.name}:", "OK" if ok else "MISMATCH")
        status = status or (0 if ok else 1)
        continue
    s = s[: m.start()] + block + s[m.end() :]
    main.write_text(s, encoding="utf-8", newline="\n")
    print(f"synced {directory.name}: {len(items)} punktow highlights.txt -> main.tex")
sys.exit(status)
