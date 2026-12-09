# -*- coding: utf-8 -*-
"""R13-A2: liczy slowa abstraktu A dwojako.

1) ze zrodla main.tex: komentarze wg (?<!\\\\)%.* (poprzednio %.* obcialo
   linie po '1\\%'), komendy LaTeX-a i caly math ($...$ -> 1 token);
2) z PDF-u (pypdf): tekst abstraktu = slowa miedzy koncem 'Highlights'-naglowka
   a 'Keywords'/pierwszym slowem kluczowym... uproszczenie: cala strona 1 do
   'Keywords' wlacznie z autorskim blokiem tytulowym; liczymy od poczatu
   abstraktu ('Modern email filters...') do 'Keywords:'.
Wypisuje obie liczby.
"""

import re
from pathlib import Path

import pypdf

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "A-Journal" / "main.tex"
PDF = ROOT / "A-Journal" / "main.pdf"

# --- 1) ze zrodla ---
s = MAIN.read_text(encoding="utf-8")
b = s[s.find(r"\begin{abstract}") + 16 : s.find(r"\end{abstract}")]
b = re.sub(r"(?<!\\)%.*", "", b)  # R13: nie rozcina '1\%'
b = re.sub(r"\$[^$]*\$", " N ", b)
b = re.sub(r"\\[A-Za-z]+", " ", b)
b = re.sub(r"[{}~]", " ", b)
words_src = [w for w in b.split() if re.search(r"[A-Za-z0-9]", w)]
n_src = len(words_src)

# --- 2) z PDF-u (abstrakt na str. 2; str. 1 to highlights w trybie preprint) ---
r = pypdf.PdfReader(str(PDF))
txt = ""
for pg in r.pages[:2]:  # abstrakt moze sie zaczac na str. 2
    t = pg.extract_text() or ""
    t = t.replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb00", "ff")
    txt += t + "\n"
start = txt.find("Modern filters stop")
if start < 0:
    start = txt.find("Modern email filters")  # stary pierwszy wers abstraktu
end_m = txt.find("1. Introduction")
if end_m < 0:
    end_m = txt.find("Introduction")
seg = txt[start : end_m if end_m > start else len(txt)]
words_pdf = [w for w in seg.split() if re.search(r"[A-Za-z0-9]", w)]
n_pdf = len(words_pdf)

print(f"abstract words (source/tex): {n_src}")
print(f"abstract words (pdf/pypdf): {n_pdf}")
