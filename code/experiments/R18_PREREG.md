# R18_PREREG — projekt przebiegów kontrolnych po recenzjach rozprawy (iteracje 65–78)

Status: **PROJEKT do akceptacji autora.** Po akceptacji ten plik zostaje zatwierdzony
(commit z dopiskiem „zaakceptowane”) PRZED pierwszą zmianą kodu eksperymentów, tak jak w R15
(znacznik czasu prerejestracji < pierwszy kod < pierwsze wyniki).

Data projektu: 21.12.2026. Stan startowy: main `fd64a42`. Gałąź: `r18-prereg`.

## Po co te przebiegi

Recenzje rozprawy (gałęzie recenzja-11 i recenzja-12) znalazły pięć miejsc, w których tekst
musiał *ujawnić* słabość konstrukcji zamiast ją usunąć. Każdy blok poniżej usuwa jedną z nich
albo rozstrzyga, czy ujawnione zastrzeżenie zmienia wniosek.

| Blok | Problem ujawniony w rozprawie | Gdzie w tekście |
|---|---|---|
| R18-A | Generator `emp` na grafie studyjnym: odstępy z osobnego pilota tła o jednostajnych kubełkach (nie z tła ocenianego przebiegu), pierwsza wysyłka w kubełku infekcji, kubełki zawijane modulo tydzień. KS ataku wobec tła 0,30–0,54 (na grafach realnych 0,04–0,08). | tab. 5.3, uw. 4.19, słownik, sekcja 5.8 |
| R18-B | Uprząż skryta: tło = 3 × liczba zdarzeń ataku, więc gęstość tła zależy od K; kontrast tab. 5.2→5.3 miesza gęstość ataku i tła. | sekcja 5.8 (akapit otwierający), 5.11 |
| R18-C | Skala: GNN 120 epok przy 19 firmach, 80 przy 30 i 200; 5 wobec 3 ziaren; różnice czułości w rozrzucie. | 1.x (RQ2), 5.10, tab. C.x, 8.x, 9.x |
| R18-D | Atak chirurgiczny (p_inf = 0) ma wysyłki co 8 kubełków, więc nie ma burstu; nie wiadomo, ile wykrywalności dałby prawdziwy burst. | tab. 5.5, RQ2 |
| R18-E | Protokół matched-core nie zapisuje gęstości tła ani liczby ataków; rozprawa podaje dla Enronu tylko ograniczenie z kodu (≤0,15 wiad./kubełek), dla SNAP wartości z odtworzenia generatora. | słownik, 5.11, 8.4, 9.1, dod. C.5 |

Zasady wspólne (jak w R14–R17):
- ziarna i liczba ziaren ustalone tu, przed uruchomieniem; brak doboru ziaren po wynikach;
- wyniki: pliki `code/results/r18_*.csv` + pliki per ziarno; nic nie nadpisuje istniejących plików;
- statystyka: sparowany bootstrap po ziarnach (5000 losowań, 95% CI), Wilcoxon + delta Cliffa
  dla kontrastów; korekta Holma w obrębie bloku;
- czułość@1% w konwencji deterministycznej (`_recall_at_fpr`), jak w rozdziale 5;
- każda hipoteza ma z góry zapisaną regułę decyzji i skutek dla tekstu rozprawy;
- przebiegi Enronu (R18-E) wymagają maildira — uruchamia autor na drugim komputerze.

---

## R18-A — generator `emp` dopasowany do tła ocenianego przebiegu

**Plik:** `experiments/exp_cascade_stealth.py` (`_benign_gap_pool`, `_simulate_stealth`).

**Zmiana generatora (wariant `emp2`):**
1. *Pula odstępów z tła tego samego przebiegu.* Najpierw generowane jest tło (jak teraz:
   rytm 85/15, trzy tygodnie). Pula odstępów = odstępy między kolejnymi wysyłkami tego samego
   nadawcy **w tygodniach historii (0–1)** tego ziarna — przyczynowo, bez tygodnia ataku.
   Pula per nadawca, gdy nadawca ma ≥5 odstępów; w przeciwnym razie pula globalna
   (ta sama reguła co na grafach realnych).
2. *Pierwsza wysyłka po infekcji.* Odstęp pierwszej wysyłki losowany z puli (≥1 kubełek),
   a nie 0. Dotychczasowy wariant (pierwszy odstęp 0) zostaje jako kontrola `emp_g0`.
3. *Bez zawijania.* Wysyłka, która wypadłaby za koniec tygodnia ataku, jest odrzucana
   (nie zawijana modulo 28). Liczba odrzuconych wysyłek jest zapisywana (`n_dropped`).
   Ta sama zmiana w wariancie `det`: wariant `det_nowrap`.

**Instrumentacja starego generatora (bez zmiany wyników):** dla `det` i `emp` w obecnej
postaci zapisać odsetek wysyłek zawiniętych (`wrap_share`) i odsetek wysyłek w kubełku
infekcji (`same_bucket_share`). To liczby, których rozprawa dziś nie ma.

**Siatka:** K ∈ {1, 2, 3, 5, blast}; timing ∈ {det, det_nowrap, emp (stary), emp_g0
(nowa pula, odstęp 0), emp2}; 20 ziaren (0–19), WEEKS = 3 — jak tab. 5.3.
Detektory: jak tab. 5.3 (COMPA, kontekst ręczny, GNN temporalny, kontrola samego numeru
kubełka, rhythm-only est./oracle). Dodatkowo KS odstępów ataku wobec tła i sonda czasowa
(GBM) — liczone **tylko w tygodniu ataku** (dziś: po wszystkich tygodniach).

**Hipotezy i reguły decyzji:**
- **H18-A1 (sygnatura usunięta):** w `emp2` KS ataku wobec tła tygodnia ataku ≤ 0,10 przy
  każdym K. *Tak* → tekst mówi, że wariant emp2 usuwa sygnaturę odstępów (jak na grafach
  realnych). *Nie* → tekst podaje KS emp2 i zostawia zastrzeżenie.
- **H18-A2 (kontrast odbiorczy przeżywa):** w `emp2` dolna granica 95% CI różnicy
  AUC (GNN temporalny − COMPA) oraz (kontekst − COMPA) > 0 przy K = 2 i 3
  (punkty kontrastu z sekcji 5.8). *Tak* → wniosek z sekcji 5.8 zostaje bez zastrzeżenia
  o generatorze. *Nie* → wniosek zawężony do harmonogramu det.
- **H18-A3 (kontrola kubełka):** w `emp2` kontrola samego numeru kubełka ma AUC ≤ 0,55
  przy każdym K (dziś emp: 0,60 i 0,63 przy K = 1, 2 — skutek pierwszej wysyłki w kubełku
  infekcji). Niespełnienie raportujemy jako resztkową sygnaturę.

**Skutek dla tekstu:** tab. 5.3 dostaje kolumny emp2 (wariant główny emp zastąpiony emp2,
stary emp do dodatku C jako kontrola); uw. 4.19 i słownik przepisane według wyniku H18-A1.

---

## R18-B — gęstość tła w uprzęży skrytej

**Plik:** `experiments/exp_cascade_stealth.py` (pętla `for _ in range(3 * n_att)`).

**Zmiana:** parametr `BG_MODE`:
- `ratio:ρ` — tło = ρ × n_att, ρ ∈ {3 (stan obecny), 10, 30};
- `fixed` — tło o stałej liczbie zdarzeń, niezależnej od K: C = 3 × średnia liczba zdarzeń
  ataku blastu (det) dla danego ziarna, policzona przez wygenerowanie blastu tym samym
  ziarnem. Ta sama liczba dla wszystkich K, więc tło jest identyczne między wierszami K.

**Siatka:** K ∈ {1, 2, 3, 5, blast} × BG_MODE ∈ {ratio:3, ratio:10, ratio:30, fixed};
timing: det i emp2 (z R18-A); 20 ziaren. Zapisywane: n_att, n_bg, tło na kubełek w tygodniu
ataku, prewalencja w zbiorze ocenianym.

**Hipotezy:**
- **H18-B1 (gęstość pomaga wolumetrii):** AUC COMPA w reżimie skrytym (K = 2, 3) rośnie
  z gęstością: dolna granica CI różnicy (ratio:30 − ratio:3) > 0. To przewidywanie
  wyjaśnienia gęstościowego z sekcji 5.11 (na grafach realnych przy pełnej gęstości COMPA
  0,98–0,99).
- **H18-B2 (kontrast pod stałym tłem):** w trybie `fixed` różnica (kontekst − COMPA) przy
  K = 2 ma dolną granicę CI > 0. *Tak* → spadek kontrastu między tab. 5.2 i 5.3 nie jest
  artefaktem zmiennej gęstości tła. *Nie* → tekst sekcji 5.8 przypisuje część kontrastu
  gęstości tła.

**Skutek dla tekstu:** nowa tabela w dodatku C (AUC i czułość@1% × gęstość); akapit
otwierający sekcję 5.8 i „lekcja gęstości” w 5.11 dostają wynik z grafu studyjnego, a nie
tylko z porównania protokołów na grafach realnych.

---

## R18-C — skala przy równym budżecie treningu

**Plik:** `experiments/exp_cascade.py` (l. 588: `_train_tgn(ef, batches, 80 if SCALE_N else 120)`).

**Zmiana:** zmienna `R18_EPOCHS` nadpisuje liczbę epok niezależnie od skali.

**Siatka:** skala ∈ {19 organizacji (domyślna), scaleN=240 (30 org.), scaleN=1600 (200 org.)};
epoki ∈ {80, 120} przy każdej skali; **10 ziaren (0–9)** przy każdej skali; WEEKS = 3,
podział indukcyjny po organizacjach (jak tab. d-skala).

**Hipotezy:**
- **H18-C1 (degradacja punktu pracy GNN):** przy 120 epokach różnica czułości@1% GNN
  (19 org. − 200 org.) ma dolną granicę 95% CI > 0 (bootstrap niesparowany po ziarnach,
  bo grafy różnią się między skalami). *Tak* → przywracamy „degraduje ze skalą” z adnotacją
  o równym budżecie. *Nie* → tekst mówi „brak dowodu degradacji przy równym budżecie” i usuwa
  obserwację kierunkową z RQ2.
- **H18-C2 (rola epok):** przy każdej skali różnica (120 − 80 epok) czułości GNN — raport
  opisowy z CI, bez reguły decyzji.
- **H18-C3 (przewaga kontekstu w AUC):** kontekst ręczny − GNN w AUC > 0 (dolna granica CI)
  przy 200 org. i 120 epokach. Rozstrzyga, czy „kontekst prowadzi na każdej skali” przeżywa
  równy budżet.

**Skutek dla tekstu:** tab. d-skala z równymi epokami i 10 ziarnami; RQ2 w rozdz. 1, 5, 8, 9.

---

## R18-D — burst prawdziwy wobec rozłożonego w ataku chirurgicznym

**Plik:** `experiments/exp_cb_stealth.py`, `surgical_sweep()` (`CascadeStrategy(fanout=F, p_infect=0.0, spread=8)`).

**Siatka:** spread ∈ {0, 8} (0: wszystkie wysyłki w jednym kubełku — prawdziwy burst;
8: stan obecny); fan-out F ∈ {1, 2, 3, 5}; p_inf = 0; off_hours = 0,15; 20 ziaren;
panel detektorów jak tab. 5.5. Wyniki: `r18_surgical_spread.csv` + per ziarno.

**Hipotezy:**
- **H18-D1:** przy F ≥ 2 AUC COMPA dla spread = 0 > spread = 8 (sparowany bootstrap po
  ziarnach, dolna granica CI > 0). Mierzy, ile wykrywalności daje sam burst ponad łączną
  aktywność nadawcy.
- **H18-D2:** przy spread = 8 ręczne cechy odbiorcze pozostają na poziomie losowym
  (|AUC − 0,5| ≤ 0,05) — replikacja tab. 5.5; przy spread = 0 raport opisowy.

**Skutek dla tekstu:** RQ2 może rozróżnić „łączną aktywność” i „burst”: tab. 5.5 dostaje
blok spread = 0; zdanie z syntezy o martwym polu fan-out 1 dostaje oba warianty.

---

## R18-E — instrumentacja gęstości w protokole matched-core

**Pliki:** `experiments/exp_cascade_realtime_enron.py`, `experiments/exp_cascade_realgraphs.py`.

**Zmiana (bez zmiany wyników):** dopisać do plików per ziarno kolumny `n_attack`, `n_benign`,
`bg_msgs_per_bucket_axis` (tło / liczba kubełków osi), `bg_msgs_per_bucket_active`
(tło / kubełki z ≥1 zdarzeniem tła) i `n_neg_test`.

**Kryterium akceptacji (determinizm):** AUC i czułość każdego detektora w każdym ziarnie
identyczne do 4 miejsc po przecinku z istniejącymi plikami (`exp_cascade_realtime_enron.csv`,
`exp_cascade_realgraphs.csv`). Jakakolwiek różnica → STOP i raport przed użyciem liczb.

**Ziarna:** Enron 0–7 (maildir — uruchamia autor), SNAP 0–9 (można tutaj).

**Skutek dla tekstu:** w słowniku, 5.11, 8.4, 9.1 i dod. C.5 ograniczenie „≤0,15” i wartości
„22–39 / 740–1080” zastąpione zmierzonymi kolumnami z plików wyników.

---

## Kolejność i koszt

1. **R18-E** (SNAP tutaj, Enron na drugim komputerze) — najtańszy, czysta instrumentacja.
2. **Pilot czasowy:** po 2 ziarna z R18-A (K = 2, emp2), R18-B (ratio:30), R18-C (1600, 120 epok)
   i R18-D (F = 5, spread 0) — zmierzyć czas na ziarno i dopisać szacunek tutaj
   (pilot nie wchodzi do wyników).
3. **R18-A** → **R18-B** (B używa emp2 z A) → **R18-D** → **R18-C** (najdroższy: 1600 kont × 120 epok × 10 ziaren).

## Czego te przebiegi nie rozstrzygają

- Gęstości tła na grafach realnych w protokole pełnej gęstości (już zmierzona: ≈228 Enron,
  75–103 SNAP) ani reguły remisów.
- Generatora adresatów w reżimie adaptacyjnym (look-ahead adresatów 4–13%) — osobny problem,
  już ujawniony.
- Czerwonych bloków rozdziałów 6 i 8 (przebiegi w toku, poza R18).
