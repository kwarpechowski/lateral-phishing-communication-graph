# -*- coding: utf-8 -*-
"""Etap 1: check_numbers.py — kontrola recznie wpisanych ulamkow.
Szuka wzorow 0{,}XX (i 0{,}X) w streszczeniu (main.tex), rozdz. 1, 7, 8,
ktore NIE sa wywolaniami makr (\\C..., \\Stealth..., \\Mpx...).
Wypisuje: plik, linie, wartosc. Docelowo: pusta lista albo pozycje
uzasadnione w RAPORT_POPRAWEK.md."""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # doktorat/
TARGETS = [
    HERE / "main.tex",
    HERE / "rozdzial_1_wstep.tex",
    HERE / "rozdzial_7_synteza.tex",
    HERE / "rozdzial_8_zakonczenie.tex",
]
# liczby dopuszczalne recznie (nie moga byc makrem): sredniki, daty, statystyki opisowe w 8.x
ALLOW = re.compile(r"(CZEKA|DO SPRAWDZENIA|fpr|FPR|p[{}=]|seed|ziarn|20[0-9]{2})")


def main():
    hits = []
    for p in TARGETS:
        if not p.exists():
            continue
        for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for m in re.finditer(r"0\{,\}\d{1,3}", ln):
                start = max(0, m.start() - 40)
                ctx = ln[start : m.end() + 20]
                # makro? sprawdz czy bezposrednio przed liczba jest backslash-makro
                if re.search(r"\\\w+\{?$", ln[: m.start()]):
                    continue
                hits.append((p.name, i, m.group(0), ctx.strip()[:80]))
    if not hits:
        print("OK: brak recznie wpisanych ulamkow poza makrami")
        return 0
    for h in hits:
        print(f"{h[0]}:{h[1]}  {h[2]}   ...{h[3]}...")
    return 1


if __name__ == "__main__":
    sys.exit(main())
