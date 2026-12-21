# R18_RESULTS — wyniki przebiegów kontrolnych

Prerejestracja: `experiments/R18_PREREG.md` (zaakceptowana 51a20c3; ustalenia i decyzje autora
przed wynikami: 2150b9c, d7512b6, 755b235, a745852). Kod: main 55d0c18. Przebiegi: 21.12.2026,
14:55–16:27, Apple M1 Pro, `code/.venv-r18` (wersje z `requirements.txt`), `PYTHONHASHSEED=0`,
jeden wątek na proces. Werdykty: `r18_verdicts.csv` (skrypt `experiments/r18_analyze.py`).

## Kontrola odtworzenia (wiersze `legacy`, R18-A)

- Harmonogram `det`: detektory LightGBM identyczne z `exp_cascade_stealth_weeks3_perseed.csv`
  w 1000/1000 wierszy (20 ziaren × 5 K × 10 detektorów). GNN: pojedyncze ziarna różnią się
  (maks. |ΔAUC| 0,08, średnio 0,005), średnia różnica 0,000 — skutek innej architektury procesora.
- Harmonogram `emp`: LightGBM identyczny tylko w 29% wierszy (maks. |ΔAUC| 0,11) — zgodnie
  z ustaleniem 1 (stary generator `emp` zależał od `PYTHONHASHSEED`).

## R18-A — generator `emp`

Generator dotychczasowy (`legacy`, 20 ziaren, `r18_legacy_generator_shares.csv`):

| | K=1 | K=2 | K=3 | K=5 | blast |
|---|---|---|---|---|---|
| emp: wysyłki w kubełku infekcji | 100% | 52% | 39% | 29% | 25% |
| emp: wysyłki zawinięte modulo tydzień | 0 | 0,5% | 1,8% | 5,3% | 3,7% |
| det: wysyłki zawinięte | 0 | 0,4% | 1,2% | 2,5% | 0 |

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H18-A1: KS (tydzień ataku) emp2 ≤ 0,10 | K=2: 0,19 [0,16; 0,21]; K=3: 0,18; K=5: 0,21; blast: 0,22; K=1: brak odstępów ataku | **niespełniona** (K=1 nie dotyczy) |
| H18-A2: GNN − COMPA > 0 (emp2) | K=2: +0,21 [0,16; 0,26]; K=3: +0,22 [0,19; 0,25] | **spełniona** |
| H18-A2: kontekst − COMPA > 0 (emp2) | K=2: +0,04 [−0,01; 0,09]; K=3: +0,03 [−0,00; 0,07] (p Holma 0,19) | **niespełniona** |
| H18-A3: time_only emp2 ≤ 0,55 | 0,58–0,67 przy każdym K | **niespełniona** |

Uwagi opisowe:
- emp2 odrzuca wiele wysyłek za końcem tygodnia (K=2: 68 odrzuconych na 61 doręczonych),
  prewalencja w tygodniu ataku 0,18–0,29 wobec 0,50 w det (decyzja autora 2).
- Wariant `emp_g0` (pula z tła tego przebiegu, pierwszy odstęp 0) ma niższy KS (0,14–0,17) niż
  emp2; sama pula z tła przebiegu zmniejsza KS względem starego `emp` (0,25–0,38).
- time_only > 0,55 występuje też w `det` (0,54–0,73): to cecha umieszczenia ataku w tygodniu
  (zakres t0), nie samego harmonogramu emp.

## R18-B — gęstość tła w uprzęży skrytej

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H18-B1: COMPA (tło ×30 − tło ×3) > 0 | det K=2: +0,07 [0,05; 0,09]; K=3: +0,06; emp2 K=2: +0,08; K=3: +0,07 | **spełniona** |
| H18-B2: kontekst − COMPA > 0 przy stałym tle (K=2) | det: +0,18 [0,16; 0,20]; emp2: +0,08 [0,06; 0,09] | **spełniona** |

Przy tle ×30 (99–334 wiadomości tła na kubełek w tygodniu ataku przy K = 2–5) COMPA w reżimie
skrytym rośnie do 0,60–0,68 (det), a przewaga sygnału odbiorczego maleje (det K=5: GNN 0,73, kontekst 0,73,
COMPA 0,68). Przy stałym tle niezależnym od K kontrast odbiorczy zostaje.

## R18-C — skala przy równym budżecie (10 ziaren, podział po organizacjach)

| | 19 org. | 30 org. | 200 org. |
|---|---|---|---|
| GNN AUC (80 / 120 ep.) | 0,82 / 0,82 | 0,80 / 0,80 | 0,80 / 0,80 |
| GNN cz.@1% (80 / 120 ep.) | 0,11 / 0,09 | 0,07 / 0,08 | 0,06 / 0,06 |
| kontekst AUC | 0,84 | 0,84 | 0,87 |
| COMPA AUC / cz.@1% | 0,75 / 0,23 | 0,76 / 0,23 | 0,80 / 0,25 |

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H18-C1: cz.@1% GNN (19 − 200 org., 120 ep.) > 0 | +0,03 [−0,01; 0,06] | **niespełniona** — brak dowodu degradacji |
| H18-C2: 120 − 80 epok (opis) | 19 org.: −0,02 [−0,05; 0,01]; 30: +0,01; 200: +0,00 | epoki bez wpływu |
| H18-C3: kontekst − GNN (AUC, 200 org., 120 ep.) > 0 | +0,063 [0,062; 0,064] | **spełniona** |

## R18-D — burst prawdziwy wobec rozłożonego (fan-out F, p_inf = 0, 20 ziaren)

| AUC | F=1 | F=2 | F=3 | F=5 |
|---|---|---|---|---|
| COMPA, spread 0 / 8 | 0,50 / 0,50 | 0,73 / 0,68 | 0,84 / 0,75 | 0,89 / 0,83 |
| kontekst ręczny, spread 0 / 8 | 0,49 / 0,49 | 0,71 / 0,52 | 0,77 / 0,50 | 0,84 / 0,53 |
| hopper, spread 0 / 8 | 0,50 / 0,50 | 0,68 / 0,51 | 0,84 / 0,49 | 0,89 / 0,51 |
| GNN, spread 0 / 8 | 0,57 / 0,57 | 0,76 / 0,73 | 0,85 / 0,83 | 0,95 / 0,93 |

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H18-D1: COMPA spread 0 − 8 > 0 (F ≥ 2) | +0,05 [0,02; 0,09], +0,08, +0,07 | **spełniona** |
| H18-D2: kontekst przy spread 8 na poziomie losowym | 0,49–0,53 (reguła: odchylenie od 0,5 ≤ 0,05) | **spełniona** |

Poza hipotezami: prawdziwy burst podnosi też ręczny kontekst i hopper z poziomu losowego do
0,68–0,89 — przy wysyłkach w jednym kubełku fala jest widoczna po stronie odbiorców.

## R18-E — gęstość tła w protokole matched-core (tylko kolumny gęstości, decyzja autora 1)

| Graf, reżim | Zdarzenia ataku | Tło na kubełek osi | Tło na kubełek z ≥1 wylosowaną wiadomością tła |
|---|---|---|---|
| Enron, skryty (det / emp) | 101–143 / 70–152 | 0,03–0,06 | 1,2–1,3 |
| Enron, blast | 1997–4218 | 0,82–1,73 | 4,1–7,1 |
| email-Eu-core, skryty | 176–250 | 19–27 | 19–27 |
| email-Eu-core, blast | 6489–7300 | 695–782 | 695–782 |
| CollegeMsg, skryty | 332–390 | 36–42 | 36–42 |
| CollegeMsg, blast | 9022–11 055 | 967–1184 | 967–1184 |

Oś Enronu: 7304 kubełki (3489 z ruchem w całym korpusie; mianownik ostatniej kolumny to kubełki z tłem wylosowanym w danym przebiegu); strumień 1 666 924 zdarzeń (jak w rozprawie). AUC GNN
na matched-core SNAP rozbiega się na tej architekturze (120/300 wierszy NaN) — nie wchodzi do wyników.

## Skutki dla tekstu rozprawy (według sekcji „Skutek dla tekstu” prerejestracji)

1. **Generator emp (tab. 5.3, uw. 4.19, słownik).** Stary generator: odsetki wysyłek w kubełku
   infekcji i zawinięć (tabela wyżej) zastępują ujawnienie bez liczb. emp2 nie usuwa sygnatury
   odstępów (KS 0,18–0,22), więc zastrzeżenie o generatorze zostaje, z liczbami. Pod emp2 kontrast
   GNN − COMPA przeżywa (+0,21–0,22), kontrast kontekst − COMPA nie jest istotny — wniosek
   z sekcji 5.8 dla kontekstu ręcznego zawęzić do harmonogramu det.
2. **Gęstość tła (sekcja 5.8, 5.11).** Wyjaśnienie gęstościowe ma teraz potwierdzenie na grafie
   studyjnym (H18-B1), a kontrast odbiorczy nie jest artefaktem zmiennej gęstości tła (H18-B2).
3. **Skala (RQ2 w rozdz. 1, 5, 8, 9; tab. d-skala).** Usunąć „punkt pracy modelu nauczonego jest
   przy 30 i 200 firmach niższy” jako obserwację: przy równym budżecie brak dowodu degradacji.
   Przewaga kontekstu ręcznego w AUC przy 200 firmach zostaje (H18-C3).
4. **Burst (tab. 5.5, RQ2, synteza).** Łączna aktywność nadawcy (spread 8) daje COMPA 0,68–0,83;
   prawdziwy burst dodaje 0,05–0,08 i dodatkowo czyni falę widoczną dla cech odbiorczych.
5. **Matched-core (słownik, 5.11, 8.4, 9.1, dod. C.5).** Ograniczenie „≤0,15” i wartości SNAP
   zastąpić zmierzonymi kolumnami (tabela wyżej).
6. **Zależność od `PYTHONHASHSEED`** — ujawnić w dodatku o reprodukowalności i w README paczek.

## Odstępstwa od „Skutku dla tekstu” (decyzja po wynikach, 21.12.2026)

- Tab. 5.3 zachowuje dotychczasowy emp jako wariant główny; emp2 jest w tab. C.9 obok niego
  (H18-A1 niespełniona, emp2 zmienia wielkość ataku, więc nie jest czystszym wariantem głównym).
- Tab. d-skala (C.4) i tab. 5.5 bez zmian; odpowiedniki przy równym budżecie i z prawdziwym burstem
  to tab. C.11 i C.12, z odsyłaczami w tekście. Tab. C.10 podaje AUC i czułość@1%.
