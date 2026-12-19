# Archiwum Zenodo pracy A: wersja 3 (fuzja detektorów, przeliczone H5)

**Stan 19.12.2026: wersja 3 opublikowana, DOI `10.5281/zenodo.25426278`; wpisana do
`bibliography.bib` i `title_page.tex`. Dalsza część to zapis procedury.**

Rekord na Zenodo ma już dwie wersje: v1 `10.5281/zenodo.24708875` (1.12.2026) i v2
`10.5281/zenodo.24785740` (3.12.2026, plik `A_JNCA_reproducibility_package_2026-12-03.zip`);
concept DOI wszystkich wersji: `10.5281/zenodo.24708874`. Repozytorium cytuje v1
(`warpechowski2026zenodo` w `bibliography.bib`, `title_page.tex`). Nowy pakiet zawiera
przeliczony `r15_verdicts.csv` (H5 9/11) i jest zbudowany z tego samego commita co manuskrypt
ESWA, więc publikujemy go jako wersję 3.

## 1. Zbuduj archiwum (lokalnie)

```bash
git switch <gałąź z aktualnym A>   # code/ i scripts/ bez niezacommitowanych zmian
python3 A-Journal/make_zenodo_archive.py
```

Wynik: `A-Journal/A_reproducibility_package_v3_<data>.zip` (około 94 MB) oraz rozpakowana
kopia w `A-Journal/zenodo_package/` (oba w `.gitignore`). W archiwum są `README-ZENODO.md`
(z numerem commita), `CHANGES-ZENODO.md` i `MANIFEST.sha256`. Kontrola integralności po
rozpakowaniu: `shasum -a 256 -c MANIFEST.sha256 --quiet`.

Część dotycząca fuzji:
- kod: `code/experiments/exp_r15.py`, `exp_r15_real.py`, preregistracja `R15_PREREG.md`;
- analiza: `code/analysis/r15_analysis.py`, `r15_analysis_real.py`, `a_incident.py`;
- wyniki: `code/results/r15_*` (CSV per seed, werdykty, `r15_*.tgz`), `code/results/scores/`
  (580 plików z rangami OOF), `code/results/a_incident.csv`;
- tabele: `code/gen_tables/tab_fusion.tex`, `tab_incident.tex`.

## 2. Opublikuj nową wersję na zenodo.org (robisz to sam)

1. Zaloguj się na zenodo.org na to samo konto (ORCID), z którego powstała wersja 1.
2. Otwórz rekord `10.5281/zenodo.24708875` i kliknij **New version**. Nie twórz nowego
   rekordu: nowa wersja zachowuje wspólny „concept DOI” i powiązanie z wersjami 1 i 2.
3. **Files:** usuń plik z wersji 2 i wgraj nowy zip.
4. **Metadane:**
   - *Version:* `3`;
   - *Publication date:* dzisiejsza;
   - *Title:* zostaw obecny albo zmień na
     „Reproducibility package for: Detecting Lateral Phishing on Organizational
     Communication Graphs: Cascade Signals, Detector Fusion, and Leak-Aware Evaluation”.
     Jeśli zmienisz tytuł, zmienię też `title` we wpisie bibliografii (krok b);
   - *Description:* krótko, na przykład pierwszy akapit `README-ZENODO.md` i lista zmian
     z `CHANGES-ZENODO.md`;
   - *Licence, autorzy, afiliacje, słowa kluczowe:* jak w wersji 2, chyba że chcesz je zmienić;
   - *Related works:* nie dodawaj jeszcze odnośnika do artykułu w ESWA (praca nie jest przyjęta).
5. Opcjonalnie: **Reserve DOI** przed publikacją, jeśli chcesz najpierw wpisać DOI do plików.
6. **Publish.** Publikacji wersji nie da się cofnąć; pliki można później zmienić tylko
   przez kolejną wersję.

## 3. Prześlij mi po publikacji

- DOI nowej wersji (np. `10.5281/zenodo.XXXXXXXX`; to DOI wersji, nie concept DOI),
- informację, czy zmieniłeś tytuł rekordu.

Wtedy (zadanie b) zaktualizuję `doi` i `version` we wpisie `warpechowski2026zenodo`
(`bibliography.bib`) i w `title_page.tex`, wygeneruję ponownie `submission-eswa/` i PDF-y
oraz sprawdzę, że DOI nie trafia do zanonimizowanych plików.

## Anonimowość

Rekord Zenodo jest publiczny i podpisany nazwiskami. W zanonimizowanym manuskrypcie DOI jest
ukryte (robi to `make_eswa_submission.py`), a pełny link trafia tylko na stronę tytułową.
Przy polu z linkiem do danych w Editorial Manager sprawdź, czy jest widoczne dla recenzentów;
jeśli tak, a czasopismo nie wymaga linku już przy zgłoszeniu, wpisz go w uwagach do redakcji.
