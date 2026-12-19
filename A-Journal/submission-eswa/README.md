# Pakiet zgłoszeniowy artykułu A do Expert Systems with Applications

ESWA stosuje recenzję podwójnie anonimową: strona tytułowa i zanonimizowany manuskrypt idą jako osobne pliki.
Ten katalog generuje `../make_eswa_submission.py` (z kopii roboczej, po skompilowaniu suplementu).
Nie edytuj go ręcznie: zmiany wprowadzaj w `A-Journal/` i wygeneruj pakiet ponownie.

## Co gdzie wgrać w Editorial Manager

| Pozycja w EM | Plik |
|---|---|
| Manuscript (LaTeX, zanonimizowany) | `main.tex`, `en/*.tex`, `tables/*.tex`, `bibliography.bib`, `cas-sc.cls`, `cas-common.sty`, `cas-model2-names.bst` oraz `main.pdf` |
| Figures (osobne pliki) | `figures/*.pdf` |
| Supplementary material (zanonimizowany) | `supplementary.pdf` (źródło: `supplementary.tex`) |
| Title page (nie trafia do recenzentów) | `separate-items/title_page.pdf` (źródło `.tex`) |
| Highlights | `separate-items/highlights.docx` |
| Cover letter | `separate-items/cover_letter_eswa.docx` |
| Declaration of interest | wygenerować w Elsevier Declarations Tool (declarations.elsevier.com) |

## Co zrobił skrypt

- włączył tryb anonimowy (brak autorów, afiliacji, ORCID, CRediT i oświadczenia o konfliktach interesów; DOI rekordu Zenodo ukryte),
- usunął wszystkie komentarze LaTeX-a z przesyłanych źródeł,
- zastąpił odwołania do suplementu numerami, więc `main.tex` kompiluje się samodzielnie,
- usunął z kopii bibliografii własny rekord Zenodo i komentarze robocze.

## Przed wysłaniem

1. Opublikować nową wersję rekordu Zenodo z fuzją detektorów (Sec. 5.6 i Supplementary S9); ESWA wymaga zdeponowania danych i podania linku przy zgłoszeniu. Potem zaktualizować DOI i `version` w `bibliography.bib` (wpis `warpechowski2026zenodo`) i w `title_page.tex`.
2. Wypełnić Declarations Tool i dołączyć wygenerowany plik .docx.
3. W EM wpisać słowa kluczowe (7) i link do danych.
