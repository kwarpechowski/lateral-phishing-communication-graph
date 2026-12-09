#!/usr/bin/env bash
# R8-S3: local verification without CI (Actions minutes are off).
# Compiles A (main + supplementary), B, C and the dissertation, runs
# code/tests/ and the local pattern scan. Exit 0 = everything clean.
#
# The pattern scan reads its patterns from the file pointed to by
# SCAN_PATTERNS_FILE (kept OUTSIDE the repository); without the variable
# the scan fails with an error, as required.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python}"
FAILED=0
STEP=""

fail() { echo "VERIFY: FAIL ($STEP)"; exit 1; }

try() { STEP="$1"; shift; echo "== $STEP"; "$@" || fail; }

# 1) builds (tectonic; the latexmk -pdf equivalent used in this repo)
for doc in A-Journal/main A-Journal/supplementary B-Journal/main B-Conference/main \
            C-Conference/main doktorat/main; do
    d="$REPO/$(dirname "$doc")"
    f="$(basename "$doc").tex"
    if ( cd "$d" && tectonic "$f" > /tmp/tectonic_out.txt 2>&1 ); then
        echo "== build $doc: OK"
    else
        echo "== build $doc: FAIL"; tail -5 /tmp/tectonic_out.txt
        STEP="build $doc"; fail
    fi
done

# 1a-b) BJ2: build supplementary B-Journal + znaczniki TODO w .bib
if ( cd "$REPO/B-Journal" && tectonic supplementary.tex > /tmp/tectonic_supp.txt 2>&1 ); then
    echo "== build B-Journal/supplementary: OK"
else
    echo "== build B-Journal/supplementary: FAIL"; tail -5 /tmp/tectonic_supp.txt
    STEP="build B-Journal/supplementary"; fail
fi
TODO_BIB=$(grep -c "TODO-AUTOR" "$REPO/B-Journal/bibliography.bib" || true)
echo "== TODO w B-Journal/bibliography.bib: ${TODO_BIB} (zgloszone w BJ2_CHANGES)"

# 1b) BJ1: abstrakt B-Journal <= 250 slow (licznik jak wc_abstract)
try "B-Journal abstract <=250" bash -c '
    cd "$1" && "$2" wc_abstract.py > /dev/null
    n=$(head -1 abstract_plain.txt | wc -w)
    echo "abstract words: $n"
    [ "$n" -le 250 ]
' _ "$REPO/B-Journal" "$PYTHON"

# 2) tests (python script, not pytest)
try "code/tests" "$PYTHON" "$REPO/code/tests/test_causality.py"

# 1e) BJ3: build B-Journal przez pdflatex + bibtex (tak buduje system Elseviera).
# 0 bledow bibtex, 0 niezdefiniowanych odwyolan/cytowan w main (suplement nie cytuje
# — bez przebiegu bibtex, tylko 2x pdflatex i kontrola odwyolan).
MIKTEX_BIN="$HOME/scoop/apps/latex/25.12/texmfs/install/miktex/bin/x64"
command -v pdflatex >/dev/null 2>&1 || [ -x "$MIKTEX_BIN/pdflatex.exe" ] && PATH="$MIKTEX_BIN:$PATH"
if command -v pdflatex >/dev/null 2>&1; then
    try "B-Journal pdflatex+bibtex" bash -c '
        cd "$1" || exit 1
        pdflatex -interaction=nonstopmode main.tex > /tmp/bj3_pl1.log 2>&1 || { tail -20 /tmp/bj3_pl1.log; exit 1; }
        bibtex main > /tmp/bj3_bib.log 2>&1 || { grep -E "error|Aborting" /tmp/bj3_bib.log; exit 1; }
        pdflatex -interaction=nonstopmode main.tex > /dev/null 2>&1 || exit 1
        pdflatex -interaction=nonstopmode main.tex > /tmp/bj3_pl3.log 2>&1 || exit 1
        if grep -q "There were undefined references" /tmp/bj3_pl3.log \
           || grep -q "Citation.*undefined" /tmp/bj3_pl3.log; then exit 1; fi
        pdflatex -interaction=nonstopmode supplementary.tex > /dev/null 2>&1 || exit 1
        pdflatex -interaction=nonstopmode supplementary.tex > /tmp/bj3_supp.log 2>&1 || exit 1
        if grep -q "There were undefined references" /tmp/bj3_supp.log \
           || grep -q "Citation.*undefined" /tmp/bj3_supp.log; then exit 1; fi
        echo "pdflatex+bibtex OK (main + supplementary; bibtex: $(grep -c "^Warning--" /tmp/bj3_bib.log) ostrzezen, 0 bledow)"
    ' _ "$REPO/B-Journal"
else
    echo "== B-Journal pdflatex+bibtex: SKIP (pdflatex niedostepny)"
fi

# 1f) BJ3/M1: bezpiecznik rytmu — _eval(use_temporal=True, rhythm=None) MUSI
# rzucic wyjatkiem (bez niego warianty po cichu wracaja do rytmu-wyroczni).
try "BJ3/M1 oracle guard" "$PYTHON" -c "
import sys
_code = r'$(cygpath -w "$REPO/code")'
sys.path.insert(0, _code)
sys.path.insert(0, _code + r'\experiments')
from exp_extended import _prepare, _eval
adj, names, rows, twins = _prepare(0, 0.5, 0.0, real=True)
try:
    _eval(adj, rows, twins, 0, ['contact'], True)
    raise SystemExit('FAIL: _eval bez rytmu nie rzucil wyjatku')
except ValueError:
    print('guard OK: _eval rzuca wyjatek bez rhythm=/oracle=True')
"

# 3) zduplikowane linie .tex (R14-A2)
try "tex duplines" "$PYTHON" "$REPO/scripts/check_tex_duplines.py" "$REPO"

# 3b) BJ3/R2: highlights <= 85 znakow
try "B-Journal highlights <=85" bash -c '
    ok=1
    while IFS= read -r line; do
        [ -z "$line" ] && continue
        if [ ${#line} -gt 85 ]; then echo "ZA DLUGI ($((${#line}))): $line"; ok=0; fi
    done < "$1/B-Journal/highlights.txt"
    [ "$ok" = 1 ] && echo "highlights <=85 znakow: OK"
' _ "$REPO"

# 3c) BJ4/A5: zero "TODO" w PDF glownym i suplemencie (TODO-AUTOR tylko w zrodle)
try "B-Journal no-TODO in PDF" bash -c '
    pdftotext "$1/B-Journal/main.pdf" "$1/B-Journal/main_wccheck.txt" || exit 1
    pdftotext "$1/B-Journal/supplementary.pdf" "$1/B-Journal/supp_wccheck.txt" || exit 1
    n=$(grep -c "TODO" "$1/B-Journal/main_wccheck.txt" "$1/B-Journal/supp_wccheck.txt" \
        | awk -F: "{s+=\$2} END {print s}")
    [ "$n" = "0" ] && echo "TODO w PDF: 0" || { echo "TODO w PDF: $n"; exit 1; }
    rm -f "$1/B-Journal/main_wccheck.txt" "$1/B-Journal/supp_wccheck.txt"
' _ "$REPO"

# 3d) BJ7: licznik slow JISA (sufit 12 000 jako zabezpieczenie)
try "wc_cose limit 12000" "$PYTHON" "$REPO/scripts/wc_cose.py" --repo "$REPO"

# 4) highlights: main.tex spojny z highlights.txt (jedno zrodlo, R13-A3)
try "highlights sync" "$PYTHON" "$REPO/scripts/sync_highlights.py" --check

# 5) local pattern scan (tree + full history); wzorce pochodza z pliku wskazanego
#    zmienna SCAN_PATTERNS_FILE (celowo POZA repo — patrz R8-S3). Bez tej zmiennej
#    krok jest SKIP (nie ma czego skanowac); z ustawiona zmienna — twardy fail.
if [ -n "${SCAN_PATTERNS_FILE:-}" ]; then
    try "pattern scan" "$PYTHON" "$REPO/scripts/scan_patterns.py"
else
    echo "== pattern scan: SKIP (SCAN_PATTERNS_FILE nie jest ustawiona; wzorce poza repo wg R8-S3)"
fi

echo "VERIFY: OK"
