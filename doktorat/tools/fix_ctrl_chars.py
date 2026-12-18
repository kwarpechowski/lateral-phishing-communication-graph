# -*- coding: utf-8 -*-
"""Etap 0: naprawa znakow sterujacych w zrodlach rozprawy.
Zamienia doslowne CR/TAB wewnatrz linii na poprawne sekwencje LaTeX
(\r -> \\r, tab w \texttt -> \t), nie ruszajac koncow linii."""

from pathlib import Path

for p in Path(".").glob("rozdzial_*.tex"):
    raw = p.read_bytes()
    # rozbij linje zachowujac koncowki (CRLF)
    parts = raw.split(b"\r\n")
    changed = False
    for i, seg in enumerate(parts):
        if b"\r" in seg:  # CR wewnatrz linii
            seg2 = seg.replace(b"sek.~\r", b"sek.~\\r").replace(b"\r", b"\\r")
            if seg2 != seg:
                print(f"{p.name}: CR w linii -> poprawione ({seg[:40]}...)")
                parts[i] = seg2
                changed = True
        if b"\t" in seg:
            seg2 = seg.replace(b" \texttt", b"\\texttt") if False else seg
            # tabulator pozostalby tylko w niepoprawionych miejscach
            if b"\t" in seg2:
                print(f"{p.name}: TAB w linii {seg[:40]}...")
                parts[i] = seg2.replace(b"\t", b"\\t")
                changed = True
    if changed:
        p.write_bytes(b"\r\n".join(parts))
print("done")
