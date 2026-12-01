#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""R12: usuwa komentarze LaTeX-a z pliku (emulujac zachowanie TeX-a).

Zasady:
- '%' rozpoczynajacy komentarz (nie poprzedzony backslashem) jest usuwany
  razem z reszta linii ORAZ znakiem nowej linii (dokladnie tak robi TeX:
  komentarz 'zjada' newline, wiec wyjscie jest identyczne).
- Pliki bez realnych srodowisk verbatim (sprawdzone w R12).
"""

import re
import sys

pat = re.compile(r"(?<!\\)%[^\n]*\n?")


def strip(src: str) -> str:
    out = pat.sub("", src)
    # nie zostawiaj podwojnych pustych linii po usunieciu bloku komentarzy
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out


if __name__ == "__main__":
    src = open(sys.argv[1], encoding="utf-8").read()
    open(sys.argv[2], "w", encoding="utf-8", newline="\n").write(strip(src))
