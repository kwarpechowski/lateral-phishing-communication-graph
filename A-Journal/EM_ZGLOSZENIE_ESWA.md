# Zgłoszenie artykułu A do Expert Systems with Applications: przewodnik po Editorial Manager

**Stan 19.12.2026: ZGŁOSZONE.** Numer w EM: ESWA-S-26-77954 (Full length article, sekcja 3.3 Data Security).
Konto autora: kwarpechowski@kozminski.edu.pl. Wgrane: main.pdf (anonimowy), title_page.pdf, cover_letter_eswa.docx,
highlights.docx, supplementary.pdf, declarationStatement.docx (Declarations Tool: brak interesów), orcid_information.docx
(ESWA wymaga pozycji „ORCID Information”). Słowa kluczowe w EM: 6 (limit EM; pominięte „cascade dynamics”).
Abstrakt w EM wpisany ręcznie (EM wstawiał highlights). Współautorzy dostają od EM link do zatwierdzenia.

Stan na 19.12.2026, gałąź `eswa-A-build-check`. Pliki są w `A-Journal/submission-eswa/`
(PDF-y nie są w gicie; po świeżym klonie zbuduj je według `submission-eswa/README.md`).
Nazwy pozycji w EM mogą się trochę różnić od podanych niżej; liczy się typ pliku.

## 0. Przed rozpoczęciem

- [ ] Paweł Kuraś zgadza się na zgłoszenie (list przewodni stwierdza, że wszyscy autorzy je zatwierdzili).
- [ ] Declarations Tool (declarations.elsevier.com): oświadczenie o konfliktach interesów dla
      trzech autorów; wynik (.docx) dołączasz jako „Declaration of Interest Statement”.
      Treść zgodna z manuskryptem: brak konfliktów interesów, brak finansowania.
- [ ] Konto w EM ESWA. Zgłasza autor korespondencyjny (Kamil Warpechowski).

## 1. Typ artykułu

„Full Length Article” (research paper). Tak opisuje go list przewodni.

## 2. Pliki do wgrania

| Typ pliku w EM | Plik | Uwagi |
|---|---|---|
| Manuscript (anonimowy) | `submission-eswa/main.pdf` | 28 stron, bez autorów, ORCID i DOI |
| LaTeX source files | `A-Journal/eswa_latex_sources_anon.zip` | 33 pliki: `main.tex`, `en/`, `tables/`, `figures/`, `bibliography.bib`, klasy CAS; kompiluje się samodzielnie. Jeśli EM nie przyjmie ZIP-a, wgraj pliki pojedynczo z `submission-eswa/` |
| Figure | `submission-eswa/figures/*.pdf` | 7 plików, jeśli EM wymaga rysunków osobno |
| Supplementary material (anonimowy) | `submission-eswa/supplementary.pdf` | 11 stron |
| Title page (z danymi autorów) | `submission-eswa/separate-items/title_page.pdf` | jedyny plik z nazwiskami, ORCID, CRediT i DOI danych; recenzenci go nie widzą |
| Highlights | `submission-eswa/separate-items/highlights.docx` | 5 punktów, każdy ≤ 85 znaków |
| Cover letter | `submission-eswa/separate-items/cover_letter_eswa.docx` | |
| Declaration of Interest Statement | plik z Declarations Tool | |

Nie wgrywaj `A-Journal/main.pdf` ani `A-Journal/supplementary.pdf`: to wersje z nazwiskami.

## 3. Pola formularza

**Title:** Detecting Lateral Phishing on Organizational Communication Graphs: Cascade Signals, Detector Fusion, and Leak-Aware Evaluation

**Abstract:** skopiuj z `submission-eswa/separate-items/abstract_plain.txt` (237 słów).

**Keywords** (7, jak w manuskrypcie):
1. lateral phishing
2. Business Email Compromise
3. organizational communication graph
4. cascade dynamics
5. temporal graph networks
6. detector fusion
7. leak-aware evaluation

**Authors** (kolejność, e-mail, ORCID, afiliacja):
1. Kamil Warpechowski (corresponding): kamil.warpechowski@kozminski.edu.pl, 0000-0002-3322-6191;
   Kozminski University, ul. Jagiellońska 57/59, 03-301 Warsaw, Poland; NASK National Research Institute, Warsaw, Poland
2. Bogdan Księżopolski: bogdan.ksiezopolski@kozminski.edu.pl, 0000-0003-1904-3222; Kozminski University
3. Paweł Kuraś: pkuras@kozminski.edu.pl, 0000-0002-8658-0821; Kozminski University

EM wyśle współautorom e-mail z prośbą o potwierdzenie autorstwa.

**CRediT** (jeśli EM pyta osobno; jak na stronie tytułowej):
- Warpechowski: Conceptualization, Methodology, Software, Investigation, Formal analysis, Data curation, Validation, Visualization, Writing – original draft
- Księżopolski: Conceptualization, Supervision, Writing – review & editing
- Kuraś: Supervision

**Funding:** brak („This research did not receive any specific grant…”).

**Data availability / link do danych:** `https://doi.org/10.5281/zenodo.25426278`
(Zenodo, wersja 3). Rekord Zenodo jest publiczny i podpisany nazwiskami. Jeśli pole z linkiem
jest widoczne dla recenzentów, wybierz opcję „data available on request / will be shared”
albo wpisz link w uwagach do redakcji; w manuskrypcie DOI jest ukryte.

**Generative AI:** deklaracja jest w manuskrypcie (sekcja przed bibliografią). Jeśli EM pyta,
zaznacz, że użyto narzędzi AI i że deklaracja jest w tekście.

**Suggested reviewers:** opcjonalne; jeśli podajesz, to bez konfliktu interesów (nie z Kozminski, NASK ani Politechniki Rzeszowskiej).

**Related manuscript / prior submission:**
- praca towarzysząca B w JISA (opisana w liście przewodnim);
- jeśli EM pyta o wcześniejsze zgłoszenie: artykuł był odrzucony w JNCA bez recenzji i ma nowy tytuł.

## 4. Przed kliknięciem „Approve Submission” w EM

- [ ] Otwórz PDF zbudowany przez EM i sprawdź: rysunki, tabele, bibliografię, brak „??”.
- [ ] Upewnij się, że do recenzentów nie trafia strona tytułowa ani wersja z nazwiskami.
- [ ] Sprawdź, czy suplement jest anonimowy (11 stron, bez nazwisk).

## 5. Po zgłoszeniu

- Zapisz numer manuskryptu (ESWA-D-…).
- Powiadom redakcję JISA o statusie A (zadanie d; szkic wiadomości przygotuję na prośbę).
