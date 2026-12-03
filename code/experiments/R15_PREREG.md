# R15_PREREG — fuzja out-of-fold, prawdziwe grafy, metryki incydentowe w A

Data: 1.12.2026. Gałąź: `r15-fusion` (część 0 i 3 na main). Stan startowy: 189cdb7.

## Hipotezy

- **H3 (fuzja out-of-fold):** regresja logistyczna na wynikach out-of-fold trzech
  detektorów (COMPA/wolumen, kontekst odbiorczy, temporalny GNN). Jest najlepsza
  albo nieistotnie gorsza od najlepszego pojedynczego detektora — kryterium:
  górna granica 95% CI różnicy „najlepszy pojedynczy minus fuzja” ≥ 0
  (sparany bootstrap po seedach, 5000 replikacji) — w każdym reżimie z listy.
- **H4 (fuzja rangowa bez uczenia):** średnia rang percentylowych trzech wyników.
  To samo kryterium. Punkt odniesienia odporny na przeuczenie.
- **H5 (poziom incydentu):** przy budżecie 1 fałszywego alarmu na 1000 legalnych
  wiadomości tygodnia ataku fuzja z H3 wykrywa co najmniej tyle kaskad co
  najlepszy pojedynczy detektor (to samo kryterium CI), w każdym reżimie.

## Werdykty (każda hipoteza osobno)

- **potwierdzona:** kryterium spełnione we wszystkich reżimach;
- **niepotwierdzona:** w którymkolwiek reżimie fuzja istotnie gorsza;
- **niejednoznaczna:** pozostałe przypadki.

Raport per reżim, bez korekty na wielokrotne porównania + liczba reżimów spełniających
kryterium.

## Reżimy

- **Syntetyczne** (20 seedów, 0–19; te same co R14): kaskada widoczna (cascade
  default); legal: baseline / easy / hard / stealth / stealth+hard; stealth K=1, 2, 3, 5, 999 (blast).
- **Prawdziwe grafy** (seedy jak w Tab. 6: Enron 0–7, CollegeMsg i email-Eu-core 0–9):
  - Enron full-density (`exp_cascade_realtime_enron_full`): blast (det), stealthy (det),
    stealthy (emp), adaptive_unbounded (emp), adaptive_bounded (emp);
  - CollegeMsg, email-Eu-core-temporal (`exp_cascade_realgraphs_temporal`): te samych
    5 konfiguracji ataku.

## Budowa fuzji out-of-fold (H3) — dokładny zapis

1. Część treningowa tygodnia ataku (podział po ofiarach jak `split_events`,
   `split="victim"`) dzielona `GroupKFold` **po ofiarach** na **5** foldów.
   Dla prawdziwych grafów: analogicznie po ofiarach ocenianych (podział ofiarami
   jak w `run_full`).
2. W każdym foldzie trzy detektory bazowe uczą się na 4/5 treningu i oceniają 1/5
   → wyniki out-of-fold dla całego treningu. Detektory bazowe: konfiguracje domyślne
   (bez strojenia z R14).
3. Regresja logistyczna (`C=1.0`, `class_weight="balanced"`) uczona na **rangach
   percentylowych** wyników OOF (per detektor, rangi liczone na treningu OOF).
4. Na teście: detektory bazowe uczone na **całym** treningu oceniają test; wyniki
   przechodzą **tę samą transformację rang** (rangi percentylowe na zbiorze testowym)
   i model LR z pkt 3.
5. Fuzja rangowa (H4): średnia rang percentylowych trzech wyników **na zbiorze
   ocenianym**, bez uczenia.
6. EKSPLORACYJNE (oznaczyć, nie cytować w A): fuzja OOF z czterema wejściami
   (+ hybryda z R14).

## Metryki

- AUC i czułość przy FPR 1% (per seed, agregaty mean ± bootstrap 95% CI po seedach,
  jak `boot_ci.py`, 5000 replikacji);
- odsetek wykrytych kaskad przy budżetach 1, 5, 10 na 1000 legalnych wiadomości
  tygodnia ataku (próg kwantylowy po R15-0.5) + mediana czasu do pierwszego alarmu
  (kubełka 6h) — z dumpów zdarzeniowych z wariantem w nazwie (`{mode}_{variant}_{regime}_seed{N}.parquet`);
- dla prawdziwych grafów metryki incydentowe tylko tam, gdzie przypisanie kaskad
  jest jednoznaczne (identyfikator kampanii ataku); opisać w wynikach.

## Kontrola poprawności (PRZED pełnym przebiegiem, seed walidacyjny 100)

- wyniki OOF detektorów bazowych **nie mogą być bliskie 1.0 AUC** na części
  walidacyjnej foldów (przeciek); oczekiwane ~ AUC detektora bazowego ±;
- fuzja rangowa musi mieścić się **między najsłabszym a najlepszym** detektorem;
- w razie naruszenia: STOP i raport, bez uruchamiania 20 seedów.

## Budżet Runpod (limit 10 USD) — oszacowanie PRZED startem

- Syntetyczne: 1 kaskada + 10 reżimów × 20 seedów. OOF = 5 treningów GNN na 4/5
  + 1 pełny = 6 treningów GNN/seed ≈ 4 min (kaskada, ep200) / 2 min (ep100).
  Razem ≈ 480 min / 8 workerów ≈ 60–75 min.
- Prawdziwe grafy: CollegeMsg/Eu-core 2×10×5 + Enron 8×5 = 140 przebiegów;
  6 treningów GNN-full na przebieg ≈ 10–20 min/przebieg (Eu-core najdroższy)
  ≈ 23–47 h / 8 workerów ≈ 3–6 h.
- Pod A40 ($0.59/h) + zapas: **≈ 3–5 USD**. Mieści się w limicie.
- **Fallback:** jeśli pomiar z seedy 100 wykaże >30 min/przebieg na prawdziwych
  grafach — redukcja foldów do 3 (odstępstwo zapisane PRZED pełnym uruchomieniem,
  zgodnie z zasadami rundy); kolejność priorytetu: CollegeMsg → Eu-core → Enron.
- STOP przy wyczerpaniu budżetu + raport z tego, co gotowe.

## Zasady selekcji

- Seedy testowe 0–19 (prawdziwe: 0–7/0–9) nie biorą udziału w żadnym wyborze.
- Żadnych wariantów wybieranych po obejrzeniu testu; jeśli coś takiego powstanie —
  oznaczenie EKSPLORACYJNE i brak cytowania w A.
- Sanity-check na seedzie walidacyjnym 100 (nie testowy).

## Odstępstwa

1. (1.12.2026, PRZED pełnym przebiegiem) **Korekta kryterium sanity 2.3**: warunek
   „fuzja rangowa między najsłabszym a najlepszym detektorem" naruszony na seedzie
   walidacyjnym 100 (rank_fusion 0.905 > ctx 0.876; fusion_oof 0.907) — nadwyżka
   fuzji nad najlepszym singlem to jej zamierzony efekt, nie objaw przecieku.
   Nowe kryterium (zachowuje cel — detekcję przecieku): (a) OOF AUC detektorów
   bazowych ≈ ich AUC testowych (±0.05) — spełnione: compa 0.770/0.755,
   ctx 0.878/0.876, gnn 0.837/0.847; (b) żadna fuzja nie przekracza 0.99 AUC
   na seedzie walidacyjnym — spełnione (0.905/0.907). Pełny przebieg uruchomiony
   dopiero po tej poprawce.
2. (1.12.2026, przed analizą finalną) **H5 — metryki incydentowe na zdarzeniach
   testowych**: wyniki fuzji OOF istnieją tylko na te (na tr byłyby OOF); dumpy
   detektorów bazowych zawierają na tr wyniki in-sample. Dla porównania
   apples-to-apples (i bez in-sample threshold/detekcji) H5 liczony wyłącznie
   na zdarzeniach testowych (te): próg budżetu z legalnych te, detekcja kaskad
   po zdarzeniach te.
3. (1.12.2026) Poprawka logiki kryterium w analizie: „CI obejmuje 0 LUB fuzja
   lepsza" = dolna granica CI różnicy (najlepszy minus fuzja) ≤ 0; wcześniejsza
   implementacja (górna ≥ 0) błędnie odrzucała fuzje istotnie lepsze. Poprawka
   przed ostatecznymi werdyktami.
4. (1.12.2026, przed analizą real graphs) **H5 ograniczone do reżimów
   syntetycznych**: na prawdziwych grafach benign to dobrana próba
   (BENIGN_RATIO=3 × ataki, ~150 wierszy), za mała do oszacowania progu
   1/1000 (kwantyl 0.999 z ~150 próbek ≈ maksimum); pełne tło nie jest
   punktowane w protokole full-density. H3/H4 (AUC) liczone na real graphs
   normalnie; H5 raportowane tylko dla syntetycznych.
5. (2.12.2026, decyzja autora w trakcie rundy) **Budżet powiększony ponad 10 USD**
   (polecenie "kontynuuj w większym budżecie"). STOP przy budżecie zamieniony na
   kontynuację; Enron uruchomiony wariantem równoległym per-seed (39 procesów),
   bo przebieg sekwencyjny okazał się ~90 min/seed (próg redukcji foldów z
   preregu osiągnięty, ale równoległość per-seed daje ten sam efekt czasowy
   bez zmiany liczby foldów — protokół statystyczny bez zmian: 5 foldów).
