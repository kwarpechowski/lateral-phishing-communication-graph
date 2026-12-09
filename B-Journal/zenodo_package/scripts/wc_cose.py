# -*- coding: utf-8 -*-
"""BJ5: licznik słów wg reguł Computers & Security — DETERMINISTYCZNIE ze
źródeł (.tex/.bbl), bez pdftotext (łamanie stron silnika nie zmienia wyniku).

Liczy OSOBNO i łącznie (suma = limit C&S 12 000; roboczo 11 000–11 500,
twardy sufit 11 500):
  - abstrakt (środowisko abstract w main.tex);
  - tekst główny: \begin{document}..back matter, WRAZ z nagłówkami, podpisami
    rysunków/tabel i tekstem tabel (pliki tables/*.tex wstawiane w miejsca
    \csname @@input\endcsname);
  - bibliografię: tekst wyrenderowany z main.bbl.
Deklaracje (back matter) i Vitae raportowane OSOBNO (poza sumą, jak w C&S).
SUPLEMENT raportowany OSOBNO I NIEWLICZONY do sumy (zmiana BJ5 względem BJ4).

Użycie: python scripts/wc_cose.py [--repo DIR]
Wyjście: raport + scripts/wc_cose.json; exit 1 nad 11 500.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HARD_MAX = 12000  # BJ7/JISA: brak limitu dlugosci; sufit jako zabezpieczenie
COUNT_MIN = 11000  # zakres roboczy (JISA nie narzuca limitu)


def strip_comments(src: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", src)


def inline_tables(src: str, base: Path) -> str:
    def rep(m):
        p = base / m.group(1).strip()
        return strip_comments(p.read_text(encoding="utf-8")) if p.exists() else " "

    return re.sub(r"\\csname @@input\\endcsname\s+([\w/.-]+)", rep, src)


def count_words(src: str) -> tuple[int, int]:
    """(słowa, liczba bloków matematycznych). Każdy blok $...$, \[...\],
    equation/align = 1 słowo (liczba/formuła)."""
    n_math = 0

    def math_sub(m):
        nonlocal n_math
        n_math += 1
        return " MathToken "

    s = strip_comments(src)
    s = re.sub(
        r"\\begin\{(equation|align|gather)\*?\}.*?\\end\{\1\*?\}",
        math_sub,
        s,
        flags=re.S,
    )
    s = re.sub(r"\\\[.*?\\\]", math_sub, s, flags=re.S)
    # tylko PRAWDZIWE dolary (pomijamy uciekione \$) — inaczej jeden \$ paruje
    # z nastepnym $ i zjada caly akapit
    s = re.sub(r"(?<!\\)\$[^$]*?(?<!\\)\$", math_sub, s)
    # komendy z argumentami opcjonalnymi znikają; argumenty {..} zostają tekstem
    s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", s)
    s = re.sub(r"\\%", "%", s)
    s = re.sub(r"[{}~&]", " ", s)
    toks = [t for t in s.split() if re.search(r"[0-9A-Za-zÀ-žąćęłńóśźż]", t)]
    return len(toks), n_math


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    repo = Path(args.repo)
    bj = repo / "B-Journal"

    main_tex = strip_comments((bj / "main.tex").read_text(encoding="utf-8"))

    # --- abstrakt ---
    m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", main_tex, re.S)
    abstract_n, abs_math = count_words(m.group(1)) if m else (0, 0)

    # --- tekst główny: body bez back matter (deklaracje) i bez bibliografii ---
    body = main_tex.split(r"\begin{document}", 1)[1]
    # markery po TRESCI (strip_comments usuwa linie %%): deklaracje zaczynaja
    # sie od CRediT, Vitae od \section*{Vitae}, bibliografia od bibliographystyle
    bm = body.find(r"\section*{CRediT authorship contribution statement}")
    vi = body.find(r"\section*{Vitae}")
    biblio = body.find(r"\bibliographystyle")
    if biblio < 0:
        biblio = len(body)
    end_main = bm if bm >= 0 else biblio
    body_main = body[:end_main]
    back = body[end_main:biblio]
    body_main = inline_tables(body_main, bj)
    main_n, main_math = count_words(body_main)

    decl = vitae = 0
    if back:
        vpos = back.find(r"\section*{Vitae}")
        decl, _ = count_words(back[: vpos if vpos >= 0 else len(back)])
    vi = body.find(r"\section*{Vitae}")
    if vi >= 0:
        vitae, _ = count_words(body[vi:])

    # --- bibliografia z .bbl (tekst wyrenderowany) ---
    bbl_p = bj / "main.bbl"
    refs_n = 0
    if bbl_p.exists():
        b = bbl_p.read_text(encoding="utf-8")
        b = re.sub(r"\\begin\{thebibliography\}.*?\]", " ", b, count=1, flags=re.S)
        b = re.sub(r"\\bibitem([^\{]*)\{[^}]*\}", r" \1 ", b)
        refs_n, _ = count_words(b)

    # --- suplement: raportowany, NIEWLICZONY (BJ5) ---
    supp = strip_comments((bj / "supplementary.tex").read_text(encoding="utf-8"))
    supp = supp.split(r"\begin{document}", 1)[1]
    supp = inline_tables(supp, bj)
    supp_n, _ = count_words(supp)

    # --- highlights (raportowane) ---
    h = re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", main_tex, re.S)
    high_n, _ = count_words(h.group(1)) if h else (0, 0)

    total = abstract_n + main_n + refs_n
    print(f"abstract            : {abstract_n:6d}")
    print(
        f"main text (headings+captions+tables): {main_n:6d}  (math tokens: {main_math + abs_math})"
    )
    print(f"references (.bbl)  : {refs_n:6d}")
    print(
        f"TOTAL (counted) : {total:6d}  (working {COUNT_MIN}-{HARD_MAX}, hard max {HARD_MAX})"
    )
    print(
        f"[reported, not counted] supplement: {supp_n}, declarations: {decl}, vitae: {vitae}, highlights: {high_n}"
    )
    (repo / "scripts" / "wc_cose.json").write_text(
        json.dumps(
            {
                "abstract": abstract_n,
                "main": main_n,
                "refs": refs_n,
                "total": total,
                "supplement_reported_not_counted": supp_n,
                "declarations": decl,
                "vitae": vitae,
                "highlights": high_n,
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    if total > HARD_MAX:
        print(f"wc_cose: FAIL — powyżej twardego sufitu {HARD_MAX}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
