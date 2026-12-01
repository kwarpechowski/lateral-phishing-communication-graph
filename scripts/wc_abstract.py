# -*- coding: utf-8 -*-
"""Liczy slowa abstraktu A (bez LaTeX-owych artefaktow)."""

import re

import sys
from pathlib import Path
s = (Path(__file__).resolve().parent.parent / "A-Journal" / "main.tex").read_text(encoding="utf-8")
b = s[s.find(r"\begin{abstract}") + 16 : s.find(r"\end{abstract}")]
b = re.sub(r"%.*", "", b)  # komentarze
b = re.sub(r"\$\S\S?to\S\S?\$", " to ", b)  # \to w math
b = re.sub(r"\$[^$]*\$", " N ", b)  # caly math -> 1 token N
b = re.sub(r"\\[A-Za-z]+", " ", b)  # komendy latex
b = re.sub(r"[{}~]", " ", b)
words = [w for w in b.split() if re.search(r"[A-Za-z0-9]", w)]
print("words:", len(words))
