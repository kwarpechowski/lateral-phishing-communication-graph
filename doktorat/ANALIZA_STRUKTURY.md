# Struktura i objętość rozprawy na tle porównywalnych rozpraw doktorskich

Stan na 20.12.2026. Liczby dla porównywanych prac wyciągnięte z ich PDF-ów (`pdfinfo`, `pdftotext`).
Liczby rysunków, tabel i pozycji bibliografii są przybliżone (zliczanie podpisów i numerowanych wpisów).

## Porównywane prace

| Rozprawa | Instytucja, rok | Temat | Strony | Słowa | Rysunki | Tabele | Bibliografia |
|---|---|---|---|---|---|---|---|
| **G. Ho**, *Thwarting Sophisticated Enterprise Attacks: Data-Driven Methods and Insights* | UC Berkeley, 2020 | spear phishing, **lateral phishing**, ruch boczny w organizacji | 146 | ~60 tys. | ~23 | ~16 | ~135 |
| **K. Filus**, *Wyjaśnialność i bezpieczeństwo systemów inteligentnych* | IITiS PAN, 2023 | bezpieczeństwo i wyjaśnialność ML | 209 | ~60 tys. | ~39 | ~15 | ~300 |
| **P. Biczyk**, *Wykrywanie zmian danych wejściowych będących celowymi modyfikacjami…* | Politechnika Śląska, 2024 | wykrywanie ataków adwersaryjnych na ML | 137 | ~33 tys. | ~17 | ~23 | ~87 |
| **G. Stringhini**, *Stepping Up the Cybersecurity Game* | UC Santa Barbara, 2014 | wykrywanie nadużyć w usługach internetowych | 248 (wg katalogu UCSB) | — | — | — | — |
| **Ta rozprawa** | — | lateral phishing, graf wiedzy, GraphRAG | **118** | **~43 tys.** | **6** | **19** | **106** |

Najbliższa tematycznie jest rozprawa Ho: ten sam problem (ataki wewnątrz organizacji, lateral phishing),
ta sama skala wyniku (kilka artykułów konferencyjnych złożonych w monografię).

## Struktura porównywanych prac

**Ho (Berkeley).** Wstęp → **dwie części** (I: obrona na granicy organizacji, II: atakujący wewnątrz),
każda otwierana rozdziałem *Introduction and Related Work* → rozdziały empiryczne o **powtarzalnym
schemacie**: *Introduction, Attack Taxonomy / Security Model, Data(sets), Detector Design, Evaluation,
Discussion and Limitations, Chapter Summary* → Zakończenie (3 strony) → Bibliografia (11 stron) →
**dodatki per rozdział** (26 stron): wektory cech, szczegóły implementacji, dodatkowe podejścia,
dodatkowe rysunki, synteza realistycznych ataków, szczegóły ewaluacji odniesienia.

**Biczyk (Pol. Śl.).** *Cele i opis pracy* (motywacja, cele i założenia) → **rozdział podstaw
teoretycznych i taksonomii** (25 stron) → opis metody → eksperymenty z **osobną sekcją „Opis danych
i środowiska eksperymentalnego” (20 stron)** → podsumowanie z **rekomendacjami implementacyjnymi**
i kierunkami rozwoju.

**Filus (IITiS PAN).** Wstęp → **„Analiza tematu” (30 stron)**: podstawy AI, wyjaśnialność,
bezpieczeństwo, testowanie i ocena algorytmów → rozdziały tematyczne → podsumowanie →
**lista publikacji** jako dodatek; streszczenia PL/EN.

## Co wynika dla tej rozprawy

1. **Objętość tekstu jest w normie, objętość ilustracji nie.** 43 tys. słów mieści się między Biczykiem
   (33 tys.) a Ho i Filus (60 tys.). Ale 6 rysunków wobec 17–39 to największa różnica: wyniki są
   prawie wyłącznie w tabelach. Ho ilustruje każdy wynik rysunkiem (rozkłady, krzywe, przebieg ataku).
2. **Brakuje rozdziału podstaw.** Przegląd literatury ma 7 stron. U Filus i Biczyka podstawy i przegląd
   to 25–30 stron, u Ho przegląd jest rozbity na wstępy części (po ~4 strony) i tła rozdziałów.
   Recenzent spoza wąskiej dziedziny nie ma tu wprowadzenia do grafów temporalnych, multipleksów,
   GraphRAG ani metryk detekcji przy niskiej prewalencji.
3. **Rozdziały empiryczne nie mają wspólnego szkieletu.** Rozdziały 4–6 mają różne układy; nie ma
   w nich wydzielonych sekcji *Dane* ani *Dyskusja i ograniczenia* (ograniczenia są zebrane dopiero
   w rozdz. 8). Ho stosuje ten sam schemat w każdym rozdziale.
4. **Dodatki są krótkie** (A+B ≈ 5 stron) wobec 26 stron u Ho. Szczegóły implementacji, parametry,
   pełne wyniki per reżim i opisy paczek reprodukcyjnych naturalnie tam pasują i odciążają rozdziały.
5. **Brak rekomendacji wdrożeniowych jako osobnej sekcji** (Biczyk ma je w podsumowaniu); u nas są
   rozproszone w rozdz. 7 („Implikacje operacyjne dla SOC”).
6. **Bibliografia** (106) jest w normie dla monografii zbudowanej z artykułów (Biczyk 87, Ho 135);
   rozbudowa rozdziału podstaw naturalnie podniesie ją do ~140–160.

## Proponowany plan (cel: ~150–165 stron, ~60 tys. słów, ~20 rysunków)

| Krok | Zmiana | Przyrost (szac.) | Źródło treści |
|---|---|---|---|
| 1 | **Nowy rozdział 2 „Podstawy”** (grafy komunikacji i zdarzenia, grafy temporalne i GNN, multipleks, RAG/GraphRAG i PPR, metryki przy niskiej prewalencji, protokoły ewaluacji i wycieki); obecny przegląd staje się rozdz. 3 i dostaje **tabelę porównawczą prac** (metoda, dane, wynik, granice) | +18–22 s. | książka (rozdz. 2, 3, 8, 21, 22), zweryfikowane źródła |
| 2 | **Wspólny szkielet rozdziałów 4–6**: wydzielone sekcje *Dane i środowisko eksperymentalne* oraz *Dyskusja i ograniczenia* przed podsumowaniem rozdziału | +8–10 s. | obecny tekst (przeniesienia) + opis danych z paczek |
| 3 | **Rysunki z plików wyników** (~14 nowych): krzywa fan-out, hierarchia detektorów w reżimach skrytości, panel fuzji (mapa 26 reżimów), przegląd fabrykacji, narażenie per szczebel, ASR wobec progu bramki, próg $b^*/\Delta$, dawka w pętli na żywo, schematy przepływu (model zagrożeń, potok ewaluacji) | +12–15 s. | `code/results/*.csv`, generatory w repozytorium |
| 4 | **Dodatki per rozdział** (B: kaskada, C: multipleks, D: graf wiedzy, E: paczki reprodukcyjne i środowisko) z pełnymi wynikami per reżim, parametrami, szczegółami implementacji | +12–15 s. | paczki Zenodo, `code/results` |
| 5 | Sekcja **„Rekomendacje wdrożeniowe”** w zakończeniu (jak u Biczyka) | +2–3 s. | rozdz. 7 rozprawy, książka (rozdz. 12) |
| 6 | Ewentualnie **podział na części** (jak u Ho): I — podstawy i rama formalna, II — graf komunikacji i graf wiedzy, III — synteza | 0 s. | układ |

Zasady bez zmian: liczby wyłącznie z plików wyników i generatorów; czerwone bloki w rozdz. 6 i 8
oraz znacznik w 6.8 nietknięte; praca na osobnej gałęzi.

## Stan po realizacji planu (20.12.2026)

| | Przed | Po | Porównanie |
|---|---|---|---|
| Strony | 118 | 158 | Ho 146, Biczyk 137, Filus 209 |
| Słowa | ~43 tys. | ~54 tys. | Ho ~60 tys., Biczyk ~33 tys. |
| Rysunki | 6 |       20 | Ho ~23, Biczyk ~17 |
| Tabele | 19 |       31 | Ho ~16, Biczyk ~23 |
| Cytowane pozycje | 106 |      127 | Ho ~135, Biczyk ~87 |

Zrealizowane: (1) rozdział 2 „Podstawy” i podział na trzy części; (2) tabela porównawcza
najbliższych prac w przeglądzie literatury; (3) sekcje „Dane i środowisko eksperymentalne” oraz
„Dyskusja i ograniczenia” w rozdziałach empirycznych; (4) 14 nowych rysunków (5 z suplementu
artykułu A, 6 z pracy E, 3 nowe z `code/results` przez `figures/gen_figures_rozprawa.py`);
(5) dodatek C (szczegóły rozdziału kaskadowego) i dodatek o paczkach reprodukcyjnych;
(6) sekcja „Rekomendacje wdrożeniowe” w zakończeniu. Dodatkowo: globalne łamanie nazw plików
w `\texttt` i szerokie tabele dopasowane do strony (przepełnienia wierszy: 29 → 12).
