# -*- coding: utf-8 -*-
"""BJ1/R5: przyblizona liczba slow tekstu glownego (bez komentarzy, preamble, tabel)."""

import io
import re

src = io.open("main.tex", encoding="utf-8").read()
# od begin{document}
src = src[src.find(r"\begin{document}") :]
# usun komentarze
src = re.sub(r"(?<!\\)%.*", "", src)
# usun srodowiska tabel/figur (liczby i podpisy nie sa tekstem glownym)
for env in (
    "table",
    "figure",
    "figure*",
    "tabular",
    "tikzpicture",
    "highlights",
    "keywords",
):
    src = re.sub(
        r"\\begin\{" + env + r"\}.*?\\end\{" + env + r"\}", " ", src, flags=re.S
    )
src = re.sub(r"\\begin\{abstract\}.*?\\end\{abstract\}", " ", src, flags=re.S)
# usun polecenia z argumentami opcjonalnymi (citep, ref, label)
src = re.sub(
    r"\\(citep?|ref|label|eqref|url|ead|credit|orcidauthor|affiliation)\*?(\[[^\]]*\])?\{[^{}]*\}",
    "X",
    src,
)
# reszte polecan bezargumentowych usun
src = re.sub(r"\\[a-zA-Z]+\*?", " ", src)
src = re.sub(r"[{}$&~^_]", " ", src)
words = [w for w in re.split(r"\s+", src) if re.search(r"[A-Za-z]", w)]
print("body words (approx):", len(words))
