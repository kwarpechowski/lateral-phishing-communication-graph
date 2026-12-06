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

# 1b) BJ1: abstrakt B-Journal <= 250 slow (licznik jak wc_abstract)
try "B-Journal abstract <=250" "$PYTHON" -c "
import sys; sys.path.insert(0, '$REPO/B-Journal')
import runpy
runpy.run_path('$REPO/B-Journal/wc_abstract.py')
import io, re
src = io.open('$REPO/B-Journal/abstract_plain.txt', encoding='utf-8').read()
n = len(src.split())
print('abstract words:', n)
assert n <= 250, f'abstract za dlugi: {n} > 250'
"

# 2) tests (python script, not pytest)
try "code/tests" "$PYTHON" "$REPO/code/tests/test_causality.py"

# 3) zduplikowane linie .tex (R14-A2)
try "tex duplines" "$PYTHON" "$REPO/scripts/check_tex_duplines.py" "$REPO"

# 4) highlights: main.tex spojny z highlights.txt (jedno zrodlo, R13-A3)
try "highlights sync" "$PYTHON" "$REPO/scripts/sync_highlights.py" --check

# 5) local pattern scan (tree + full history)
try "pattern scan" "$PYTHON" "$REPO/scripts/scan_patterns.py"

echo "VERIFY: OK"
