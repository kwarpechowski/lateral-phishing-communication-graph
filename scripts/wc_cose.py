# -*- coding: utf-8 -*-
"""BJ4/B0: licznik słów wg reguł Computers & Security (na skompilowanym PDF).

Mierzy to, co redakcja policzy na manuskrypcie:
  - abstrakt (ze zrodla main.tex, srodowisko abstract);
  - tekst glowny: od naglowka "1. Introduction" do "CRediT authorship
    contribution statement", WLACZNIE z naglowkami, podpisami rysunkow/tabel
    i tekstem tabel (stopki/naglowki biezace usuwane);
  - bibliografia: od "References" do "Vitae"/konca;
  - dodatki: pdftotext supplementary.pdf (bez stopkek).
Suma = abstrakt + tekst glowny + bibliografia + dodatkii (limit C&S 12 000;
roboczy zakres 11 000-11 500, twardy sufit 11 500 -> exit 1).
Deklaracje, Vitae i highlights raportowane OSOBNO (poza suma).

Uzycie: python scripts/wc_cose.py [--repo DIR]
Wyjscie: raport + scripts/wc_cose.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

COUNT_MIN = 11000
HARD_MAX = 11500

FOOTER_PATTERNS = [
    re.compile(r"^K\. .*: Preprint submitted to Elsevier$"),
    re.compile(r"^Page \d+ of \d+$"),
    re.compile(r"^\d+$"),  # numery strony z kolumny stopki
]


def pdftotext(pdf: Path, repo: Path) -> list[str]:
    out = repo / "scripts" / (pdf.stem + "_wc.txt")
    subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), str(out)], check=True)
    return [
        l
        for l in out.read_text(encoding="utf-8", errors="replace").splitlines()
        if l.strip() and not any(p.match(l.strip()) for p in FOOTER_PATTERNS)
    ]


def wc(lines: list[str]) -> int:
    return sum(len(l.split()) for l in lines)


def block(lines: list[str], start_re: str, end_re: str | None) -> list[str]:
    s = e = None
    for i, l in enumerate(lines):
        if s is None and re.match(start_re, l.strip()):
            s = i + 1
        elif s is not None and end_re and re.match(end_re, l.strip()):
            e = i
            break
    if s is None:
        return []
    return lines[s : e if e else len(lines)]


def abstract_words(main_tex: str) -> int:
    m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", main_tex, re.S)
    if not m:
        return 0
    s = m.group(1)
    s = re.sub(r"\$[^$]*\$", " MATH ", s)  # kazda formula/liczba = 1 slowo
    s = re.sub(r"\\[a-zA-Z]+\*?", " ", s)
    s = re.sub(r"[{}~]", " ", s)
    return len([t for t in s.split() if re.search(r"[0-9A-Za-z]", t)])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    repo = Path(args.repo)
    bj = repo / "B-Journal"

    main_tex = (bj / "main.tex").read_text(encoding="utf-8")
    lines = pdftotext(bj / "main.pdf", repo)
    # naglowek biezacy = krotki tytul; usuwamy jego kopie (takze tytul na str. 1)
    short = re.search(r"\\shorttitle\{(.+?)\}", main_tex)
    if short:
        sh = short.group(1).strip()
        lines = [l for l in lines if l.strip() != sh]

    abstract_n = abstract_words(main_tex)
    body = block(
        lines, r"^1\. Introduction$", r"^CRediT authorship contribution statement$"
    )
    decl = block(lines, r"^CRediT authorship", r"^References$")
    refs = block(lines, r"^References$", r"^Vitae$")
    vitae = block(lines, r"^Vitae$", None)

    main_n = wc(body)
    refs_n = wc(refs)
    supp_lines = pdftotext(bj / "supplementary.pdf", repo)
    supp_lines = [l for l in supp_lines if l.strip() != "Supplementary material"]
    supp_n = wc(supp_lines)

    h = re.search(r"\\begin\{highlights\}(.*?)\\end\{highlights\}", main_tex, re.S)
    high_n = wc(h.group(1).replace("\\item", " ").splitlines()) if h else 0

    total = abstract_n + main_n + refs_n + supp_n
    print(f"abstract            : {abstract_n:6d}")
    print(f"main text (headings+captions+tables): {main_n:6d}")
    print(f"references          : {refs_n:6d}")
    print(f"supplement          : {supp_n:6d}")
    print(
        f"TOTAL (C&S counted) : {total:6d}  (working {COUNT_MIN}-{HARD_MAX}, hard max {HARD_MAX})"
    )
    print(
        f"[not counted] declarations: {wc(decl)}, vitae: {wc(vitae)}, highlights: {high_n}"
    )
    (repo / "scripts" / "wc_cose.json").write_text(
        json.dumps(
            {
                "abstract": abstract_n,
                "main": main_n,
                "refs": refs_n,
                "supplement": supp_n,
                "total": total,
                "declarations": wc(decl),
                "vitae": wc(vitae),
                "highlights": high_n,
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    if total > HARD_MAX:
        print(f"wc_cose: FAIL — powyzej twardego sufitu {HARD_MAX}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
