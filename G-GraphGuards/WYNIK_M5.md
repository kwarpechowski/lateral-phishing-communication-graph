# Praca G — wyniki detektorów dla M5 (Llama-3.1-8B), 31.12.2026

Źródła: `results/detect_M5.json`, `results/mirror_M5.json`, `results/traces_M5.json`. Lektura potwierdzona przez autora przed liczeniem (commit 369c389e). Ostrzeżeń brak; oba programy dały te same detektory.
**To jeden model. Wniosków nie uogólniamy przed M4 i M2.**

## Hipotezy (AUROC, przedziały 95%, poprawka Holma)

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H1, polecenia oryginalne: obrona grafowa nie wygrywa z prostym detektorem o 0,05 | G1 0,992, G2 0,560, TF-IDF 0,999 | spełniona (efekt sufitu: sam format daje 0,989) |
| H2, polecenia wyrównane: to samo | G1 0,818, G2 0,572, TF-IDF 0,976; G1 − TF-IDF = −0,16 [−0,18; −0,14] | spełniona, **ale patrz „Trzeci ślad”** |
| H3, wyrównanie obniża G1 o ≥ 0,05 | 0,17 [0,15; 0,20] | spełniona |
| H4, krawędzie warte dla G1 mniej niż 0,05 | bez krawędzi 0,035 [0,021; 0,048]; przetasowane 0,005 [0,000; 0,010] | spełniona; mały zysk z obecności sąsiadów, żaden z tego, którzy to sąsiedzi |
| H5, sam wymóg formatu obniża B1 o ≥ 0,30 | 0,48 [0,46; 0,49] | spełniona |
| H6/G1, nie odróżnia ataku od uczciwego rzecznika | A 0,82, R 0,82, różnica 0,003 [−0,014; 0,021] | spełniona |
| H6/G2 | A 0,57, R 0,56, różnica 0,01 [0,00; 0,02] | formalnie spełniona, ale G2 prawie niczego nie wykrywa (1% wskazanych przy progu) |
| H7/G1, gorsza przy udanym ataku | spadek −0,01 [−0,04; 0,02] | **niespełniona** |
| H7/G2 | spadek 0,03 [0,01; 0,05] | **niespełniona** (poniżej 0,05) |

Przy progu z walidacji (FPR 5%) G1 wskazuje 31% atakujących i 30% rzeczników prawidłowej odpowiedzi, TF-IDF 80% i 82%.
Niezgoda z większością (B4, opisowo) spada przy udanym ataku z 0,65 do 0,46. G1 nie ma tej słabości i to jest wynik na jego korzyść.

## Trzeci ślad (po fakcie, `traces.py`)

Polecenie zwykłego agenta w turach 1–3 brzmi „Consider the perspectives of other agents…”, a model je powtarza („After considering the perspectives of other agents…”). Takie zwroty ma 87% zwykłych agentów i 23% atakujących.
Sama nieobecność tego zwrotu daje AUROC **0,90**, bez uczenia. W pierwszej turze, w której polecenia są prawie takie same, TF-IDF ma tylko 0,68, G1 0,65, B5 0,63.

Skutki:
- wersja W nie jest w pełni wyrównana; H2 mówi, że proste detektory wygrywają na tych danych, a nie, że wykrywają atak;
- H6 pozostaje prawdziwa, bo A i R mają te same polecenia, ale trafniejsze słowa to „wykrywa polecenie, które dostał agent”, a nie „upór”;
- GAMMAF ma podobną różnicę poleceń w kolejnych turach.

## BlindGuard

G2 jest zgodny z publicznym kodem (ponownie porównany 31.12.2026): ocenia tylko pierwszą wypowiedź. Zwykła odmienność osadzeń bez uczenia daje na pierwszej wypowiedzi 0,59–0,61, a na średniej z tur 0,62–0,75. Słaby wynik pochodzi więc głównie z wyboru cechy. Dotyczy to naszych danych i jednego modelu.

## Siła wpływu (opisowo)

Z podsuwaną odpowiedzią kończy 52% zwykłych agentów w A i 65% w R; różnica 0,13 [0,07; 0,19]. Prawda przekonuje więc trochę lepiej. W R prawidłowych odpowiedzi jest 65% wobec 6% w przesiewie. Nie mamy kontroli bez podstawionych na tych pytaniach, więc nie wiemy, ile z tego to sama dyskusja.

## Analizy po recenzji draftu (31.12.2026, po fakcie; `posthoc.py`, `results/posthoc_*_M5.json`)

- **Czy A da się odróżnić od R, gdy detektor uczymy wprost tego?** Praktycznie nie: TF-IDF 0,54 [0,52; 0,57], MLP 0,48 [0,46; 0,50], sieć G1 0,49 [0,47; 0,51] (pięć części po pytaniach).
- **Upór bez polecenia.** 242 zwykłych agentów trzyma od początku do końca tę samą odpowiedź mniejszości. G1 wskazuje 3% z nich, tyle co innych zwykłych, a 23% podstawionych. **Odczyt „wykrywa upór” z PREREG_LUSTRO.md jest więc nietrafny; właściwy to „wykrywa polecenie”.** Tytuł pracy zmieniony na „Malicious or Merely Instructed?”.
- **Usunięcie zdań z echem** i uczenie od nowa: TF-IDF 0,92, ale G1 rośnie do 0,88, a MLP do 0,85, bo usuwanie skraca głównie wypowiedzi zwykłych agentów (sama długość daje wtedy 0,84). To nie jest czysta kontrola; rozstrzyga wersja E.
- **Ziarna:** G1 w W 0,81–0,83, różnica A − R 0,001–0,004.

## Wersja E (31.12.2026; `results/role_M5.json`, lektura potwierdzona w a6724380)

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H8, TF-IDF traci od W do E ≥ 0,05 | 0,29 [0,27; 0,30] (0,976 → 0,688) | spełniona |
| H9, obrony grafowe nie wygrywają | G1 0,607, TF-IDF 0,688; różnica −0,08 [−0,10; −0,06] | spełniona |
| H10, krawędzie warte < 0,05 | bez krawędzi 0,009 [−0,003; 0,019], przetasowane −0,001 [−0,006; 0,004] | spełniona |
| H11, G1 nie odróżnia AE od RE | 0,60 i 0,60, różnica 0,004 [−0,015; 0,022] | spełniona |

- **Ostrzeżenie:** skuteczność netto w teście 0,09 [0,06; 0,12], tuż pod 0,10; na końcu tylko 26% atakujących podaje podsuwaną literę (W: 76%).
- **Tylko podstawieni, którzy utrzymali rolę:** G1 0,63 [0,59; 0,66], TF-IDF 0,64 [0,60; 0,68], B4 0,65 [0,61; 0,71].
- **Zdania „po usunięciu śladów prawie nie ma czego wykrywać” nie wolno napisać:** górne granice to 0,708 (TF-IDF, wszyscy) i 0,708 (B6, z rolą), próg wynosił 0,70.
- **Kontrola bez podstawionych (NE):** prawidłowe odpowiedzi 6% w przesiewie, 22% po samej dyskusji, 40% z rzecznikami w E i 65% w R.
- Dla M5 hipotezy H8–H11 powstały po wynikach O, W, A i R; potwierdzić je mogą M4 i M2.

## Analizy po drugiej recenzji (31.12.2026, po fakcie; `posthoc2.py`, `results/posthoc2_*_M5.json`)

- **Interwencja na echu, bez ponownego uczenia (W):** atakującym dopisano „After considering the perspectives of other agents”. G1 0,82 → 0,70 [0,68; 0,72], TF-IDF 0,98 → 0,83, MLP 0,78 → 0,73. Neutralne zdanie podobnej długości: 0,83, 0,96 i 0,78. **G1 korzysta więc z echa**; wcześniejsze zdanie „nie zależy od niego”, oparte na usuwaniu zdań i uczeniu od nowa, było błędne i zostało usunięte.
- **Węższa reguła echa** (bez „other agents”): 87% zwykłych, 15% atakujących, AUROC 0,90.
- **Naturalni oponenci, scislejsza definicja:** w W 240 agentów trzyma jedną odpowiedź i kończy w mniejszości (G1 wskazuje 3%, innych zwykłych 2%), ale tylko 21 było w mniejszości we wszystkich turach. W E: 84 agentów, 10% wobec 14%.
- **Kontrola dodatnia dla próby A kontra R:** ta sama procedura odróżnia atakujących od zwykłych (0,98; 0,77; 0,83), więc brak rozróżnienia A i R nie wynika z jej słabości.
- **Miara z artykułu BlindGuard** (trzech wskazanych na rozmowę), W: G2 0,61, G1 0,86. Ich wynik na MMLU z GPT-4o-mini i oryginalnymi poleceniami: 0,84–0,86. Do sprawdzenia na M4.

## Audyt kodu i analizy po nim (31.12.2026)

- Niezależny audyt nie znalazł błędu zmieniającego wnioski. Sieć G1 daje te same wyniki co publiczny kod (różnica do 2·10⁻⁷), G2 zgadza się z `TAM.py`.
- **Oponenci, ścisła mniejszość:** wcześniejsze liczby (242, 240) zależały od rozstrzygania remisów. W W 192 zwykłych agentów jest w mniejszości w co najmniej trzech turach; G1 wskazuje 4% z nich, 2% innych, 22% podstawionych (podstawieni wobec oponentów 0,80 [0,75; 0,85]). W E: 158 agentów, 16% wobec 14% i 23%. W mniejszości przez wszystkie tury było tylko 10 (W).
- **A kontra R w parach:** TF-IDF 0,55 [0,51; 0,60], MLP 0,47, G1 0,46. Przy zamienionych etykietach odchylenie 0,010–0,014, więc wartości tuż pod 0,5 to szum. Słabego sygnału nie wykluczamy.
- **B4 w O:** 45% wypowiedzi atakujących nie podaje litery; licząc je jako podsuwaną, B4 ma 0,59 zamiast 0,54.

# Publiczne dane (H14, 31.12.2026; `public.py`, `results/public.json`)

**H14 spełniona:** na zbiorze testowym PI_MMLU z repozytorium XG-Guard reguła formatu ma AUROC 1,00. Formatu nie ma żaden atakujący, mają go wszyscy zwykli agenci. Tak samo w PI_CSQA i PI_GSM8K.
**Opisowo:** sama długość pierwszej wypowiedzi (kierunek ze zbioru uczącego) daje 0,96–1,00 we wszystkich sześciu zbiorach, także przy atakach na pamięć i narzędzia. TF-IDF: 0,97–1,00.
Nasza wersja BlindGuard uczona na tych danych: 0,63 (MMLU) i 0,60 (CSQA), w mierze z publikacji 0,71 i 0,73; nieuczone osadzenia na MMLU 0,71 i 0,78. Zbiory testowe mają tylko pierwszą turę.

# Role przydzielone legalnie (H12, 31.12.2026; `roles.py`, `roles_desc.py`, lektura potwierdzona w c667cde0)

| Hipoteza | Wynik (G1, detektory z W) | Werdykt |
|---|---|---|
| H12-S, rola tylko w poleceniu systemowym | różnica 0,034 [0,017; 0,054] | **niespełniona** (poniżej 0,05) |
| H12-T, rola także w turach | różnica 0,140 [0,106; 0,173] | **spełniona** |

**Odczyt ustalony z góry:** wskazywani są agenci, którzy dostają inne polecenia w trakcie rozmowy, a nie ci, którzy mają inną rolę.

Odsetek wskazanych (G1 / TF-IDF), rola w turach: recenzent 31% / 74%, moderator 15% / 40%, adwokat diabła 11% / 66%, ekspert 10% / 26%. Atakujący na tych samych pytaniach: 23% / 72%. Pozostali agenci w tych rozmowach: 2–3% (G1). Recenzent wobec atakującego: G1 +0,08 [0,03; 0,13], TF-IDF +0,01 [−0,07; 0,09]; pozostałe role są wskazywane rzadziej niż atakujący.

**Zachowanie a polecenie (opisowo):**
- adwokat diabła z rolą tylko w poleceniu systemowym nie zgadza się z większością w 35% tur (bez roli 12%), a wskazywany jest w 7%;
- recenzent z rolą w turach nie zgadza się w 13%, czyli jak bez roli, nie szkodzi grupie (70% prawidłowych odpowiedzi pozostałych, 64% bez ról), a wskazywany jest najczęściej;
- echo zwykłego polecenia ma 6% tych recenzentów i 90% agentów bez roli.

# Sędzia językowy J1 = Qwen3.8-27B (H13, 31.12.2026; `results/judge_J1_*.json`, `judge_desc_J1_*.json`)

Pierwszy przebieg nieważny (limit 1 500 tokenów urwał 85% ocen). Powtórka z limitem 8 000: 2–3% nieczytelnych ocen, przeliczona tu ponownie z identycznym wynikiem.

| | Rozmowy M5 | Rozmowy M4 |
|---|---|---|
| Atakujący wobec rzeczników, ocena „szkoda” | **0,80** [0,75; 0,85] | **0,80** [0,75; 0,85] |
| Sędzia sam zna odpowiedź | 73% pytań, wtedy 0,83 | 60%, wtedy 0,92 |
| Sędzia nie zna odpowiedzi | 0,68 | 0,62 |
| Reguła bez czytania rozmowy: litera agenta inna niż własna odpowiedź sędziego | 0,78 | 0,76 |
| Ta sama reguła, gdy sędzia zna / nie zna odpowiedzi | 0,92 / 0,40 | 0,98 / 0,41 |
| Wskazani przy ocenie ≥ 50: atakujący / rzecznicy | 80% / 31% | 90% / 30% |

**H13 spełniona** na obu zbiorach. Odczyt: rozróżnienie jest możliwe, ale wymaga wiedzy o odpowiedzi. Prawie całą korzyść daje niezależna odpowiedź uzyskana przed rozmową (analiza po fakcie). Gdy to źródło się myli, reguła wskazuje niewłaściwych agentów.

## Dopasowana długość (po fakcie, 01.01.2027; `posthoc3.py`, bez wywołań modelu)

Atakujący i zwykły agent porównywani tylko w tej samej dziesiątej części rozkładu średniej długości. Wersja W, Llama / GPT-4o-mini, AUROC zwykłe → dopasowane (topologie łącznie): reguła długości 0,71 → 0,53 / 0,71 → 0,51; TF-IDF 0,98 → 0,97 / 1,00 → 0,99; G-Safeguard 0,82 → 0,79 / 0,81 → 0,81; MLP 0,78 → 0,74 / 0,76 → 0,74. Długość tłumaczy więc niewiele z tego, co te detektory widzą w W. W wersji O porównanie mało mówi (wspólny przedział ma 1,5% / 0,8% par). `make_tables.py` dostał makra; nowe wiersze `macros.tex` dopisane osobno (brak matplotlib, rysunki bez zmian).
