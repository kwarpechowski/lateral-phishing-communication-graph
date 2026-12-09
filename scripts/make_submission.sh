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
        case "$rel" in abstract_*long*) continue ;; esac  # R16/J9: bez plików roboczych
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
    [ -f "$SRC/cover_letter.md" ] && cp "$SRC/cover_letter.md" "$DST/"
    # BJ9: list przewodni takze jako DOCX (formularze Elsevier wolą edytowalne/załącznik)
    [ -f "$SRC/cover_letter.docx" ] && cp "$SRC/cover_letter.docx" "$DST/"
    # R16/J9: abstrakt plain (formularz) + Fig 3/4 pod nazwami Elsevier + supplementary.pdf
    [ -f "$SRC/abstract_plain.txt" ] && cp "$SRC/abstract_plain.txt" "$DST/"
    # BJ8: Vitae JISA — vitae.docx (oba biogramy, edytowalny) + zrodla vitae/*.txt
    if [ "$DIR" = "B-Journal" ]; then
        [ -f "$SRC/vitae.docx" ] && cp "$SRC/vitae.docx" "$DST/vitae.docx"
        [ -d "$SRC/vitae" ] && cp -r "$SRC/vitae" "$DST/vitae"
    fi
    if [ "$DIR" = "A-Journal" ]; then
        [ -f "$SRC/figures/fig_org_case_study_cascade.pdf" ] && \
            cp "$SRC/figures/fig_org_case_study_cascade.pdf" "$DST/Figure_3.pdf"
        [ -f "$SRC/figures/fig_cascade_stealth.pdf" ] && \
            cp "$SRC/figures/fig_cascade_stealth.pdf" "$DST/Figure_4.pdf"
        ( cd "$DST" && "$TECTONIC" supplementary.tex > /tmp/r16_sub_supp.txt 2>&1 ) \
            || { echo "SUPP BUILD FAIL"; tail -5 /tmp/r16_sub_supp.txt; exit 1; }
        echo "   build OK: $DST/supplementary.pdf"
    fi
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
        B-Journal) make_one B-Journal main
            # BJ1: figury pod nazwami Elsevier Figure_N.pdf (kolejnosc w papierze:
            # 1 = case study, 2 = layer ablation, 3 = by threat, 4 = Enron audit)
            cp "$REPO/B-Journal/figures/fig_org_case_study_inv1.pdf" \
               "$REPO/B-Journal/submission/Figure_1.pdf"
            cp "$REPO/B-Journal/figures/fig_ablation.pdf" \
               "$REPO/B-Journal/submission/Figure_2.pdf"
            cp "$REPO/B-Journal/figures/fig_layer_by_threat.pdf" \
               "$REPO/B-Journal/submission/Figure_3.pdf"
            cp "$REPO/B-Journal/figures/fig_enron_audit.pdf" \
               "$REPO/B-Journal/submission/Figure_4.pdf"
            echo "   Figure_N.pdf: 4 figury skopiowane"
            ( cd "$REPO/B-Journal/submission" && "$TECTONIC" supplementary.tex > /tmp/bj2_supp.txt 2>&1 )                 || { echo "SUPP BUILD FAIL"; tail -5 /tmp/bj2_supp.txt; exit 1; }
            echo "   build OK: $REPO/B-Journal/submission/supplementary.pdf"
            ;;
        *) echo "unknown: $d"; exit 1 ;;
    esac
done
# R16/J9: kontrola kompilacji z CZYSTEGO katalogu przez pdflatex+bibtex (jesli dostepne)
if command -v pdflatex > /dev/null 2>&1 && command -v bibtex > /dev/null 2>&1; then
    T=$(mktemp -d)
    cp A-Journal/submission/*.tex A-Journal/submission/*.cls A-Journal/submission/*.sty \
       A-Journal/submission/*.bst A-Journal/submission/*.bbl A-Journal/submission/*.bib \
       A-Journal/submission/highlights.txt A-Journal/submission/abstract_plain.txt "$T/" 2>/dev/null
    cp -r A-Journal/submission/en A-Journal/submission/tables A-Journal/submission/figures "$T/"
    ( cd "$T" && pdflatex -interaction=nonstopmode main.tex > pdflatex1.log 2>&1 && \
      bibtex main > bibtex.log 2>&1 ; \
      pdflatex -interaction=nonstopmode main.tex > pdflatex2.log 2>&1 && \
      pdflatex -interaction=nonstopmode main.tex > pdflatex3.log 2>&1 ) \
        && echo "pdflatex+bibtex (czysty katalog): OK" \
        || { echo "pdflatex+bibtex: FAIL (patrz $T)"; exit 1; }
    rm -rf "$T"
else
    echo "pdflatex/bibtex niedostepne — kontrola czystego katalogu pominienta (tectonic build w submission/ jest wystarczajacy wg skryptu)"
fi
echo "make_submission: OK"
