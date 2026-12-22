# R22_PREREG — wyścig opóźnienia przekazania z oknem cech i położenie ataku w tygodniu

Status: **ZAAKCEPTOWANE przez autora 22.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą
kodu (jak w R15, R18–R21). Projekt: commit 93671e5.

Data projektu: 22.12.2026. Stan startowy: `recenzja-17` ac77cb0 (R21 na main d08a1d3). Gałąź:
`r22-prereg` → `r22`.

## Po co

R21 pokazał, że w harmonogramie det przy K=2–3 przewagę kontekstu ręcznego niesie świeżość nadawcy, a
atakujący opóźniający przekazanie o 3 kubełki sprowadza kontekst do poziomu kontroli (H21-4 niespełniona).
Przegląd 97 w kontrolach bez prerejestracji (tych liczb tekst nie cytuje) zgłosił dwie rzeczy:

1. Wobec opóźnienia 3 okno cech W=4 odzyskuje sygnał (+0,11 ponad kontrolę), a wobec opóźnienia 6 okna
   W=6–9 nie. R21-C sprawdził tylko parę (opóźnienie 6, W=6), więc tekst nie wie, kto wygrywa wyścig.
2. Werdykt H21-4 przy K=3 zależy od położenia ataku w tygodniu: generator losuje start kaskady z tego
   samego zakresu niezależnie od opóźnienia, więc opóźniony atak jest przesunięty ku końcowi tygodnia
   i mniejszy (wysyłki za końcem tygodnia odrzucane), a kontrola numeru kubełka rośnie (0,54 → 0,62).

R22 mierzy oba efekty jawnie.

## Siatka

Generator `exp_r18_stealth.simulate` (bez zawijania), tło `ratio:3`, podział `joint` (R20), 20 ziaren
(0–19), `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`.

- Opóźnienie przekazania d ∈ {1, 3, 4, 6} (d=1 to `det_nowrap`; d=3, 6 jak w R21; d=4 nowe, `det_d4`).
- Okno cech kontekstu W ∈ {2, 3, 4, 6, 8} (`R21_WINDOW`; W=2 to dotychczasowe).
- K ∈ {2, 3}.
- Położenie ataku, nowa zmienna `R22_T0MODE`:
  - `orig` — jak dotąd: start kaskady t0 ∈ [0, T − MAX_HOPS − K);
  - `fit` — t0 ∈ [0, max(1, T − MAX_HOPS·d − K)): najdłuższa ścieżka kaskady mieści się w tygodniu, więc
    wysyłek nie odrzuca się z powodu końca tygodnia. Dla d=1 zakres jest identyczny z `orig`
    (MAX_HOPS·1 = MAX_HOPS), więc d=1 liczony jest tylko w trybie `orig`.
- Detektory: `tab_ctx`, `fresh_bit`, `ctx_nofresh`, `time_only`, `compa`, `compa_w`. GNN pominięty
  (nowa zmienna `R22_NOGNN=1`; domyślnie GNN liczony jak dotąd) — R22 nie stawia hipotez o GNN.
- Diagnostyka na ziarno: odsetek świeżości w ataku i tle (tydzień ataku), liczba zdarzeń ataku,
  odrzuconych wysyłek, średni kubełek ataku i tła w tygodniu ataku.

Komórki: `orig` 4 (d) × 5 (W) × 2 (K) = 40, `fit` 3 (d ∈ {3, 4, 6}) × 5 × 2 = 30; razem 70.

## Hipotezy i reguły decyzji

Sparowany bootstrap po ziarnach (5000 losowań, 95% CI), Wilcoxon z korektą Holma w obrębie rodziny.
Kontrast: `tab_ctx − time_only` (kontekst ponad kontrolą numeru kubełka), podział `joint`, K ∈ {2, 3}.

- **H22-1 (okno obejmujące opóźnienie odzyskuje sygnał):** przy `orig` dla d ∈ {3, 4}, W = d+1: dolna
  granica CI > 0 przy K=2 i 3. *Tak* → T1(a5), 5.8, 8.5.1, 9.1, C: „obrońca odzyskuje sygnał, poszerzając
  okno tak, by objęło opóźnienie przekazania (kosztem świeżości tła)”. *Nie* → „poszerzenie okna nie
  odzyskuje sygnału także przy krótkim opóźnieniu”.
- **H22-2 (długie opóźnienie wygrywa z oknem):** przy `orig`, d=6: dla każdego W ∈ {2, 3, 4, 6, 8} górna
  granica CI ≤ 0,02 albo dolna ≤ 0 (brak istotnej przewagi) przy K=2 i 3. *Tak* → „przy opóźnieniu 6
  kubełków (36 h) żadne badane okno nie odzyskuje sygnału; atakujący wygrywa wyścig, wydłużając
  opóźnienie”. *Nie* → wskazujemy W, przy którym sygnał wraca, i usuwamy twierdzenie o wygranym wyścigu.
- **H22-3 (ominięcie nie jest artefaktem położenia):** przy `fit`, d=3, W=2: dolna granica CI ≤ 0 przy
  K=2 i 3 (kontekst nie wychodzi ponad kontrolę także bez przesunięcia ataku w tygodniu). *Tak* →
  wniosek z H21-4 bez zastrzeżenia o położeniu. *Nie* → T1(a5), 5.8, C: „ominięcie przez opóźnienie o 3
  kubełki zależy od położenia ataku w tygodniu; przy ataku mieszczącym się w tygodniu kontekst wychodzi
  ponad kontrolę” (z liczbami).
- **H22-4 (licznik okienkowy pod opóźnieniem):** przy `fit`, d=3, W=2: `tab_ctx − compa_w` < 0 (górna
  granica CI) przy K=2 i 3. *Tak/Nie* → zdanie o przewadze licznika okienkowego pod opóźnieniem brzmi
  według wyniku (dziś oparte na `orig`).
- **Opis (bez reguły):** cała siatka d × W × tryb; świeżość tła w funkcji W (koszt poszerzenia okna);
  kontrola numeru kubełka, liczba ataków i średni kubełek ataku w obu trybach; `fresh_bit` i
  `ctx_nofresh` w siatce.

## Skutek dla tekstu

T1(a5), 5.8 (akapit „Co niesie kontekst i kto go omija”), 8.5.1, 9.1, rekomendacja 1 i kierunki pracy w
rozdz. 9, nowa sekcja dodatku C (R22) z tabelą d × W (AUC kontekstu, kontrola, świeżość ataku/tła)
generowaną skryptem `doktorat/tools/gen_r22_tables.py` z `code/results/r22_*.csv` — według H22-1…H22-4.
Zastrzeżenia D2 (przyczyny wzrostu kontroli nierozdzielone) i I2 (szersze okno sprawdzone tylko dla
opóźnienia 6) z iteracji 97 zastępowane wynikiem R22.

## Implementacja (zakres zmian kodu)

- `exp_r18_stealth.simulate`: harmonogram `det_d4` (ogólnie `det_dD` już działa dla dowolnego D);
  `R22_T0MODE=fit` zmienia zakres t0 (domyślnie `orig`, bez zmian); diagnostyka średniego kubełka ataku.
- `exp_cascade_stealth._eval`: `R22_NOGNN=1` pomija trening GNN (domyślnie bez zmian).
- `exp_r22_stealth.py` (runner), `run_r22.sh`, `r22_analyze.py` (werdykty → `r22_verdicts.csv`).
- Kontrola zgodności: przy `orig`, W=2, d ∈ {1, 3}, K=2 wyniki `tab_ctx`, `time_only`, `compa`,
  `compa_w` identyczne z `r21_perseed.csv` (blok B, joint) co do cyfry.
- Próba dymna na 2 ziarnach; pliki próby usuwane.

## Koszt

70 komórek × 20 ziaren bez GNN, ok. 3–5 s na ziarno — ok. 15–25 min na 8 procesach. Bez LLM.
