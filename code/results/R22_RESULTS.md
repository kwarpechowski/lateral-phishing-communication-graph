# R22 — wyniki (prerejestracja `code/experiments/R22_PREREG.md`, zaakceptowana 440523e; kod 26a0c08)

Przebiegi: 22.12.2026, 70 komórek z siatki + 2 komórki uzupełnienia, 20 ziaren, `PYTHONHASHSEED=0`, jeden
wątek na proces, `code/.venv-r18`, bez GNN. Pliki: `r22_perseed.csv`, `r22_diag.csv`, `r22_verdicts.csv`,
`r22_summary.csv`, `r22_contrasts.csv` (skrypt `experiments/r22_analyze.py`).

**Uzupełnienie siatki (odstępstwo od zapisu siatki, nie od hipotez).** H22-1 wymaga okna W = d+1, a siatka
okien {2, 3, 4, 6, 8} nie zawierała W=5 dla d=4 (błąd projektu). Po pierwszym przebiegu doliczono komórki
`orig, d=4, W=5, K ∈ {2, 3}` tym samym kodem i tymi samymi ziarnami (`plan()` w `exp_r22_stealth.py`
uzupełniony z komentarzem). Hipotez ani reguł nie zmieniano.

## Werdykty (`r22_verdicts.csv`, kontrast tab_ctx − time_only, podział joint)

| hipoteza | wynik |
|---|---|
| H22-1 okno W=d+1 odzyskuje sygnał (d=3, 4; K=2, 3) | **częściowo**: d=3 K=2 +0,11 [0,08; 0,15], d=3 K=3 +0,05 [0,03; 0,07], d=4 K=2 +0,06 [0,02; 0,11] — spełniona; d=4 K=3 +0,01 [−0,01; 0,04] — niespełniona |
| H22-2 przy d=6 żadne okno W ∈ {2,…,8} nie daje istotnej przewagi (K=2, 3) | spełniona we wszystkich 10 komórkach (najwyżej +0,02 [−0,01; 0,05] przy W=8, K=2; przy K=3 kontekst istotnie poniżej kontroli przy każdym W) |
| H22-3 ominięcie nie jest artefaktem położenia (fit, d=3, W=2: kontekst nie ponad kontrolą) | **częściowo**: K=2 −0,01 [−0,06; 0,03] — spełniona; K=3 +0,03 [0,01; 0,06] — niespełniona |
| H22-4 licznik okienkowy wygrywa z kontekstem pod opóźnieniem (fit, d=3, W=2) | niespełniona: −0,03 [−0,07; 0,00] i −0,01 [−0,03; 0,02] |

## Najważniejsze liczby (`r22_summary.csv`)

- Koszt okna: świeżość tła rośnie z W (d=1, K=2: 0,26 przy W=2 → 0,61 przy W=8), a kontekst bez
  opóźnienia spada z 0,80 do 0,68.
- d=3, K=2 (orig): kontekst 0,62 przy W=2 → 0,73 przy W=4; kontrola 0,62.
- d=6, K=2 (orig): kontekst 0,61–0,68 przy W=2–8; kontrola 0,66.
- Tryb `fit` usuwa odrzucanie wysyłek (d=3, K=2: 273 zdarzenia ataku, jak bez opóźnienia, wobec 233
  w `orig`), ale nie usuwa wzrostu kontroli numeru kubełka (0,64 wobec 0,54 bez opóźnienia; przy d=6
  0,79): średni kubełek ataku 15,4 wobec 14,3 bez opóźnienia i 13,6 tła. Wzrost kontroli nie jest więc
  skutkiem samej mniejszej liczby ataków; opóźniona kaskada ma inną sygnaturę położenia w tygodniu.

## Skutek dla tekstu (według reguł prerejestracji)

- H22-1 częściowo → T1(a5), 5.8, 8.5.1, 9.1, C: obrońca odzyskuje sygnał, poszerzając okno tak, by objęło
  opóźnienie, przy opóźnieniu 3 kubełków (K=2–3) i 4 kubełków (K=2), kosztem wyższej świeżości tła; przy
  d=4, K=3 nie.
- H22-2 spełniona → przy opóźnieniu 6 kubełków (36 h) żadne badane okno nie odzyskuje sygnału; atakujący
  wygrywa wyścig, wydłużając opóźnienie.
- H22-3 częściowo → ominięcie przy opóźnieniu 3 kubełków jest odporne na położenie ataku przy K=2, a przy
  K=3 zależy od położenia (przy ataku mieszczącym się w tygodniu kontekst wychodzi ponad kontrolę o 0,03).
- H22-4 niespełniona → zdanie „licznik okienkowy wygrywa z kontekstem pod opóźnieniem” zawężone do
  trybu `orig` (R21); przy ataku mieszczącym się w tygodniu różnica jest nieistotna.

## Korekta po przeglądzie 98 (22.12.2026)

- Tryb `fit` nie robi tego, co deklaruje prerejestracja (błąd projektu): `_span = MAX_HOPS*d`, a najdłuższa ścieżka
  kaskady ma 4·(d+K−1) kubełków. `fit` nie usuwa odrzucanych wysyłek (np. 82,3 na ziarno przy d=6, K=3) i drastycznie
  zawęża zakres startu (przy d=6 t0 ∈ {0, 1} albo 0). Zdanie „opóźniona kaskada ma inną sygnaturę położenia” (wyżej)
  z R22 nie wynika — wzrost kontroli w `fit` może wynikać z samego zawężenia startu.
- Kontrast „ponad kontrolę numeru kubełka” jest pod opóźnieniem obciążony wzrostem kontroli (orig: +0,08…+0,12 przy
  K=2), a tą miarą traci też COMPA z oknem; bezwzględne AUC kontekstu przy W=8 nie zależy od opóźnienia
  (`r22_descriptive.csv`, skrypt `experiments/r22_descriptive.py`). Zdania „atakujący wygrywa wyścig” i
  „przewaga licznika okienkowego tylko przy dotychczasowym położeniu” wycofane z tekstu rozprawy.
