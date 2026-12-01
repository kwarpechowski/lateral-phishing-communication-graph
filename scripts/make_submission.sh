#!/usr/bin/env bash
# R12: buduje katalogi submission/ bez komentarzy roboczych (A-Journal, B-Conference).
# Uzycie: scripts/make_submission.sh [A-Journal] [B-Conference]
# Po zbudowaniu porownuje tekst submission-PDF z oryginalnym (pypdf); rozny tekst = FAIL.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${PYTHON:-python}"
TECTONIC="${TECTONIC:-$REPO/_tools/tectonic.exe}"
[ -x "$TECTONIC" ] || TECTONIC="tectonic"

make_one() {
    local DIR="$1" MAIN="$2"
    local SRC="$REPO/$DIR" DST="$REPO/$DIR/submission"
    echo "== $DIR/submission"
    rm -rf "$DST"; mkdir -p "$DST"
    # tex bez komentarzy
    find "$SRC" -maxdepth 2 -name '*.tex' -not -path '*/submission/*' | while read -r f; do
        rel="${f#"$SRC"/}"
        mkdir -p "$DST/$(dirname "$rel")"
        "$PYTHON" "$REPO/scripts/strip_comments.py" "$f" "$DST/$rel"
    done
    # pozostale pliki builda (bbl/cls/bst/tabele/figury/highlights)
    for pat in '*.bbl' '*.cls' '*.bst' '*.bib' '*.sty' '*.aux'; do
        for f in "$SRC"/$pat; do
            [ -f "$f" ] && cp "$f" "$DST/"
        done
    done
    for d in figures tables thumbnails; do
        [ -d "$SRC/$d" ] && cp -r "$SRC/$d" "$DST/"
    done
    [ -f "$SRC/highlights.txt" ] && cp "$SRC/highlights.txt" "$DST/"
    # build
    ( cd "$DST" && "$TECTONIC" "$MAIN.tex" > /tmp/r12_sub_build.txt 2>&1 ) \
        || { echo "BUILD FAIL"; tail -5 /tmp/r12_sub_build.txt; exit 1; }
    echo "   build OK: $DST/$MAIN.pdf"
    # porownanie tekstu z oryginalnym PDF
    "$PYTHON" - "$SRC/$MAIN.pdf" "$DST/$MAIN.pdf" <<'EOF'
import sys
import pypdf

def text(p):
    r = pypdf.PdfReader(p)
    return " ".join((pg.extract_text() or "") for pg in r.pages)

a = " ".join(text(sys.argv[1]).split())
b = " ".join(text(sys.argv[2]).split())
if a == b:
    print("   text identical to original: OK")
else:
    print("   TEXT DIFFERS: FAIL")
    for i, (x, y) in enumerate(zip(a.split(), b.split())):
        if x != y:
            print("   first diff at word", i, ":", x, "!=", y)
            break
    sys.exit(1)
EOF
}

DOCS="${*:-A-Journal B-Conference}"
for d in $DOCS; do
    case "$d" in
        A-Journal) make_one A-Journal main ;;
        B-Conference) make_one B-Conference main ;;
        *) echo "unknown: $d"; exit 1 ;;
    esac
done
echo "make_submission: OK"
