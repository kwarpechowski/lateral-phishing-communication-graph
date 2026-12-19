# Recenzja i poprawki artykułów A–C (19.12.2026)

Gałąź `recenzja-artykuly-abc`. Pełna recenzja: dokument „Recenzja artykułów A–C (JNCA, JISA, TDSC)”.
Czerwone elementy (`\textcolor{red}{...}`) w C pozostały bajt w bajt bez zmian (7 bloków, sprawdzone skryptem).

## A-Journal (JNCA)

- Liczby i kierunki twierdzeń: Enron stealthy 0,99 przypisane właściwemu detektorowi (wolumetryczny COMPA,
  nie kontekst); nieaktualne liczby w Dyskusji (0,91/0,83 → wartości z Tab. stealth); „above” przy remisie
  0,89 = 0,89; liczba ziaren 5 → 20 (dwa miejsca); werdykty fuzji R15 z liczbą reżimów (23/26, 15/26, 10/11).
- Złagodzone nadtwierdzenia: model statyczny „nie może” czytać fali → czyta ją przez cechy kodujące czas
  (bit rytmu); sygnatura wstrzyknięcia ograniczona, nie usunięta; „four safeguards” → „the following safeguards”;
  highlight z zastrzeżeniem rzadkiego tła.
- Ograniczenie o rytmie-wyroczni przepisane (główne detektory używają rytmu estymowanego, wyrocznia tylko
  w wierszach kontrolnych).
- Literatura metodologiczna: Poursafaei 2022 (EdgeBank), Sommer i Paxson 2010, GraphMixer (Cong 2023),
  Bouthillier 2021, Cliff 1993; IC3 2025 (3,05 mld USD, 24 768 skarg).

## B-Journal (JISA)

Błędy merytoryczne i obliczeniowe:
- **pAUC@5%** (`exp_baselines.py::pauc`): funkcja zwracała 0, gdy pierwszy niezerowy punkt ROC leżał
  powyżej 5% FPR (blok remisów przekraczający budżet) — zerowała pAUC detektorów z remisami (np. kontakty
  0,000 przy czułości 0,083 @5%; multipleks+rytm 0 w 65% ziaren). Poprawione (odcinek ROC przez blok
  remisów = ułamkowe rozstrzygnięcie), eksperyment powtórzony: wszystkie pozostałe kolumny identyczne
  co do bitu; nowe pAUC w Tab. 3–4 (np. 0,049 → 0,134; wyrocznia 0,494 → 0,529), szansa = 0,025.
- **„new-sender FP 100% → 0%”** było liczone innym progiem niż reszta pracy (kwantyl 0,99 wszystkich
  wyników, remisy w całości) — artefakt remisów, który praca sama krytykuje w Sec. 5.2.7. Dodana metryka
  w konwencji oczekiwanego budżetu (`exp_multiplex.py`, nowe kolumny `fpx_*`, `fpshare_*`; stare kolumny
  odtworzone co do bitu): przy FPR 1% legalni nowi nadawcy to 59% fałszywych alarmów detektora kontaktów
  i 0% multipleksu. Przy fabrykacji ≥ 10% ich udział w alarmach multipleksu wraca do 60–77% (≥ kontakty) —
  nowy, uczciwy wniosek. Abstrakt, Tab. 3 i 5, wnioski przepisane; odczyt deterministyczny (100%) zostawiony
  w nawiasie jako reguła „nieznany nadawca → alarm”.
- Audyt off-hours (Sec. 5.3, Dyskusja): liczby nieaktualne (0,02/0,006/0; 0,14/„dokładnie 0”) → z
  `exp_enron_leak_audit_late.csv`: multipleks 0,17/0,13/0,09/0,07, sama warstwa czasowa 0,02–0,03.
- Rys. 4 pokazywał tylko pełny multipleks, a podpis mówił o warstwie rytmu → wykres regenerowany
  (`plot_figures.py::fig_enron_audit`: oba modele × oba okna rytmu), podpis przepisany.
- Rys. 2: tytuł „real OSINT categories” przy syntetycznych warstwach → „synthetic OSINT layers”.
- Tab. 1, wiersz mimikry: zła sekcja (5.2.7) i liczby bez źródła → nowa Tab. S-mimicry w suplemencie
  (`gen_supp_tables.py`, z `exp_sensitivity_perseed.csv`): 0,86 → 0,79 (25%) → 0,65–0,68 (80–100%).
- Sec. 5.4: porównanie między mieszankami (0,06/0,26 z mieszanki nowych nadawców przy pomiarze na
  mieszance ablacyjnej) → właściwe wartości tej samej mieszanki (0,00/0,10).
- Abstrakt: „rytm rozstrzyga (0,57 → 0,79)” przypisywał rytmowi zysk z kontaktów → 0,65 → 0,79.
- Zepsute zdanie w akapicie o LLM (komentarz `% TODO` połknął „Two personas share an edge in a”).
- Selekcja w przód: „0,74 before any layer” — procedura trzyma warstwę kontaktów jako bazę; doprecyzowane.
- Fabrykacja: „residual shrinks (0,69/0,71)” przy rosnących wartościach → opis z porównaniem do kontaktów.
- Tab. 6: „indep. contrib.” = 1 − AUC kontaktów (bo trzy warstwy strukturalne dają AUC 1,00) — dopisane.
- Inne: „causal OSINT contribution” złagodzone; „earlier reading” (ślad wersji); „deterministic
  temperature-0”; „each persona spot-checked”; numeracja ograniczeń (Finally przed Fourth); „TF-IDF is a
  lower bound”; „level a real deployment can expect”; późna fuzja „never falls below” tylko w AUC;
  model zagrożeń „tc undefined-or-zero” dla przejętego konta; cytowania w formie \citet.
- Literatura metodologiczna: Sommer i Paxson 2010, Arp P1/P9 w ograniczeniach, Bouthillier 2021,
  Chernozhukov 2018 (cross-fitting), Hardt 2016 (progi per grupa); IC3 2025.
- `wc_abstract.py`: każde `\!\to\!` → „ to ” (wcześniej „!to!” w abstract_plain.txt).
- Highlights: dopisany kontekst syntetycznej organizacji i 50% fabrykacji (≤ 85 znaków).

## C-Conference (TDSC)

- Pojedynczy pasaż „jedyny stan tłumiony przez bramkę” — prawda tylko w metryce text-match (jeden
  przebieg); pod sędzią (5 ziaren) netto 0,15 → 0,14–0,15, płaskie w m na obu korpusach. Poprawione w
  wkładzie 4, RQ2b (ii), „Two metrics”, Tab. III, Rys. 2–3, RQ2c (iii), HotpotQA.
- Sprzeczność wewnętrzna: akapit HotpotQA i Dyskusja twierdziły „indistinguishable” (plik
  `rq2_detection_hotpot.csv`, którego nie ma w paczce) wbrew pomiarowi pięciu ziaren (AUC 0,81) →
  „rankuje, lecz nie filtruje”.
- Czułość detekcji klastrów 0,005/0,019 (mieszanka średniej i mediany ziaren) → wartości zbiorcze z
  `detection_summary_r8_*.json`: 0,004/0,017 (jak w rozprawie).
- Ablacja zakresu bramki: „net ASR 0,36–0,38” było surowym ASR → „judge ASR (raw) 0,35–0,38”;
  0,88 → 0,91 (planted-in-context W, m=1).
- Abstrakt/wnioski: „AUC 0,56–0,65 / ≈ chance” → cechy istnienia ≈ 0,50, resztkowy sygnał 0,56–0,68
  przypisany artefaktowi etykiety; RQ1 0,56–0,65 → 0,56–0,64; dopisane, że brak kontroli warstwowanej.
- Walidacja sędziego: κ (1,00 / 0,68), opis próby systematycznej (17 wierszy, 6/24/21), skale
  Landis–Koch i McHugh, brak bazy człowiek–człowiek (Zheng 2023), ryzyko autopreferencji (Panickssery 2024),
  text-match jako górna granica (StrongREJECT).
- Literatura: Liang 2026 „GraphRAG Under Fire” (ten sam układ: PoisonedRAG na MS GraphRAG i LightRAG)
  dodany i luka zawężona; RobustRAG jako hipoteza; Sommer i Paxson; Cliff 1993.
- Ograniczenia: „not a modelling artefact” złagodzone do odczytu, który replikacja z drugą ofiarą
  (czerwony blok, bez zmian) przetestuje; „Sec.~RQ2c” → `\ref` poza czerwonymi blokami.

## Powtórzone eksperymenty (wszystkie kolumny poza poprawionymi identyczne co do bitu)

- `code/experiments/exp_baselines.py` (13 s) → `exp_baselines*.csv` (tylko `pauc5`).
- `code/experiments/exp_multiplex.py` (65 s) → `exp_multiplex*.csv` (nowe kolumny).
- `exp_late_fusion.py` uruchomiony kontrolnie: błąd pAUC go nie dotyczył; inne wersje scikit-learn
  dawały drobne różnice w reżimie tell-tale, więc pliki referencyjne zostawiono bez zmian.

## Runda 2 (gałąź `recenzja-runda-9`)

- **A:** „best detector in 13 of 15 regime cells” na SNAP nie zgadzało się z tab. S9
  (10 reżimów SNAP) → „punkt powyżej najlepszego detektora we wszystkich 10, CI bez
  zera w 6”.
- **C, RQ1:** kontrola warstwowana artefaktu etykiety (nowy skrypt
  `code/experiments/exp_fab_stratified.py`, wynik `code/results/exp_fab_stratified.csv`):
  w obrębie warstw liczby wspólnych społeczności (1, 2, 3, ≥4) wsparcie strukturalne
  ma AUC 0,497–0,509 (surowe 0,564–0,641); także z tą samą organizacją jako drugą
  warstwą. Wynik wpisany do RQ1, abstraktu i dostępności danych.
- **C, język:** ujednolicona pisownia amerykańska (wcześniej mieszana: artefact/artifact,
  organisation/organization, neighbour, labelling, favour, behaviour, modelling).
- **C, abstrakt:** skrócony do ok. 243 słów (po rundzie 1 przekraczał 250).
- **Rozprawa:** poprawki z B i C przeniesione do rozdz. 5, 6 i 8 (szczegóły:
  `doktorat/RAPORT_POPRAWEK.md`, „Runda 8”).
- **C, długość:** po dopisaniu kontroli warstwowanej tekst wychodził na 11 stron (dwie pozycje
  bibliografii, styl `ieeetr`); zdanie o kontroli i zdanie o RobustRAG skrócone — znów 10 stron.
- **README:** dopisany wiersz `exp_fab_stratified.py` → `exp_fab_stratified.csv`.

## Runda 3 (gałąź `recenzja-runda-10`) — audyt mechaniczny

- **Tabele z plików wyników:** `gen_tables.py` i `gen_supp_tables.py` uruchomione na bieżących CSV;
  wszystkie tabele w `A-Journal/tables` i `B-Journal/tables` odtwarzają się bez różnic. Jedyna
  „różnica” to kolizja nazw w generatorze: `baselines()` (A) i `baselines_b()` (B) piszą do tego samego
  `code/gen_tables/tab_baselines.tex`, wygrywa ostatni — kopie w artykułach są poprawne.
- **Makra rozprawy:** `tools/make_numbers.py` odtwarza `liczby.tex` bez zmian; `judge_kappa.py`
  potwierdza κ 1,00 / 0,68.
- **C — tabele wobec plików:** Tab. I (`exp_fab_edge_detection.csv`), II (`exp_rag_poison.csv`,
  92,5% = 116,6/126), III (`gate_results_f100.csv`), V (`exp_kg_poisoning.csv`) zgodne co do
  trzeciego miejsca.
- **C — `check_numbers_r9.py`:** wzorzec dla zakresu ataku jednopasażowego odwoływał się do zdania
  usuniętego w rundzie 1; zdanie podaje teraz pełny zakres w m (NQ 0,14–0,15, HotpotQA 0,13–0,15),
  a wzorzec je czyta. Kontrola: 0 rozbieżności.
- **C — RQ3:** „existence features stay at 0.52” (podpis Tab. V i tekst) było prawdą tylko dla dwóch
  fabrykatorów zachowujących rozkłady brzegowe; przy fabrykatorze zachowującym ścieżki stopień
  daje 0,71. Doprecyzowane; abstrakt podaje też spadek do 0,56 przy fabrykatorze ścieżkowym
  (~249 słów, 10 stron).
- **DOI:** 104 cytowane DOI w A, B, C i rozprawie (własny parser z nawiasami) — wszystkie
  rozwiązują się, tytuły zgodne, żadnych wycofań ani korekt; 15 DOI spoza Crossref (arXiv, Zenodo)
  bez sprawdzenia wycofań.

## Seria 4 (gałąź `recenzja-runda-11-A`) — A po odrzuceniu bez recenzji (JNCA)

JNCA odsiewa zgłoszenia przed recenzją pod kątem dopasowania, oryginalności, znaczenia, jakości
technicznej i jasności. Wymogi formalne A były spełnione (abstrakt < 250 słów, highlights ≤ 85 znaków),
więc najpewniej zadziałało pierwsze wrażenie z pierwszej strony:
- abstrakt i 3 z 5 highlights brzmiały jak wynik negatywny („the claim is bounded”, „not
  operationally solved”, „triage instruments, not autonomous defenses”), bez jasnej metody;
- wstęp w stylu rozdziału rozprawy („Our thesis”, „sub-thesis T1/T2”), zdanie „the learning models are
  standard tools; the contribution is the framing” i akapit uzasadniający dopasowanie do czasopisma;
- pierwsza strona pełna wielonazwiskowych cytowań (styl `longnamesfirst`), gęsty żargon („carriers”,
  „message-path harness”, „matched-core”).

Zmiany (wyniki bez zmian):
- tytuł: „Detecting Lateral Phishing on Organizational Communication Graphs: Cascade Signals, Rank
  Fusion, and Leak-Aware Evaluation”; skrócony tytuł roboczy;
- abstrakt przepisany wokół pozytywnej, uczciwej tezy: „żaden detektor nie wygrywa wszędzie; fuzja
  rangowa jest najlepsza lub remisuje w 23 z 26 reżimów, więc obrońca nie musi znać reżimu” (228 słów);
- highlights: kaskada, przewaga nad wolumenem przy rzadkim tle, gęste strumienie i adaptacyjny insider,
  fuzja 23/26, pułapka rytmu;
- wstęp: „We argue”, hipotezy T1/T2 zamiast „sub-thesis”, akapit „In brief” z mapą reżimów i fuzją,
  cztery wkłady (model kaskady, mapa reżimów, fuzja rangowa, protokół leak-aware);
- wnioski skrócone i uporządkowane (RQ1, RQ2, rekomendacja fuzji, ograniczenia);
- `natbib` bez `longnamesfirst` („Ho et al. (2019)” zamiast ośmiu nazwisk); 28 stron;
- „~98% accuracy”: ostrożniejsze sformułowanie (Tan i in. 2020 dotyczy stron WWW).
