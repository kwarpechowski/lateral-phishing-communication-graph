# -*- coding: utf-8 -*-
"""BJ1/R6: liczba slow abstraktu + dlugosci highlights + abstract_plain.txt."""

import io
import re

src = io.open("main.tex", encoding="utf-8").read()
m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", src, re.S)
abstract = re.sub(r"\s+", " ", m.group(1)).strip()
plain = re.sub(r"\\\$|\$|\\emph|\\texttt|\\FPR", "", abstract)
plain = plain.replace("\\%", "%")  # BJ8: \% -> % (wczesniej usuwalo znak procentu)
plain = re.sub(r"[{}\\]", "", plain)
# BJ3/R2: czysty plain-text (bez artefaktow LaTeX w formularzu zgloszeniowym)
plain = plain.replace("150~personas", "150 personas")
plain = plain.replace("(100!to!0)", "(100% to 0%)")
plain = plain.replace("!to!", " to ")  # recenzja A-C: kazde \!\to\! -> " to "
plain = plain.replace("FPR~1", "FPR 1")
plain = plain.replace("~", " ")
n = len(plain.split())
print("abstract words:", n)
io.open("abstract_plain.txt", "w", encoding="utf-8", newline="\n").write(plain + "\n")

h = re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", src, re.S)
items = re.findall(r"\\item (.+)", h.group(1))
for i, item in enumerate(items, 1):
    print("H%d: %d znakow: %s" % (i, len(item), item[:70]))
io.open("highlights.txt", "w", encoding="utf-8", newline="\n").write(
    "\n".join(items).replace("\\%", "%") + "\n"
)
print("wrote abstract_plain.txt + highlights.txt")
