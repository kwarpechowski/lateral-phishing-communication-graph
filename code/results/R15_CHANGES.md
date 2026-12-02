# R15_CHANGES — fuzja out-of-fold, prawdziwe grafy, metryki incydentowe w A

Runda 15, start 1.12.2026, stan main: 189cdb7.

## Część 0 — porządki po R14 (main)

| Punkt | Zmiana | Commit |
|---|---|---|
| 0.1 | korekta dat 28.12.2026/2026-07-28 → 1.12.2026 w R14_PREREG/RESULTS/CHANGES (z adnotacją przy każdej) | R15-0.1 |
| 0.2 | shipped → sekcja „Eksploracyjne" w R14_RESULTS (wybrany po wynikach testowych, nie cytować jako wynik główny); usunięty szacunek „~96%*"; R14_PROPOSAL adresat C → A/rozprawa | R15-0.2 |
| 0.3 | **Odnotowane:** commit ac98167 (R14) zaciągnął zmianę `C-Conference/stage2/r8_watchdog.py` (tylko komentarz) — prawdopodobnie zmiana sesji C; **nie cofnięto**, świadomie pozostawione | (ten plik) |
| 0.4 | nazwy dumpów: `{mode}_{variant}_{regime}_seed{N}.parquet` (default/tuned/shipped/oof) — koniec nadpisywania wariantów | R15-0.4+0.5 |
| 0.5 | anomalia B3 zdiagnozowana: `max(1, round(budget/1000·N))` przy N≈66 legalnych (stealth K=1) zawala budżety 1/5/10 do 1 alarmu → identyczne progi; FIX: próg kwantylowy `quantile(legal, 1−budget/1000)`; r14_incident przeliczony, przed/po: `r14_incident_before05.csv` | R15-0.4+0.5 |

### 0.5 przed/po (stealth K=1, detected_frac, mean po 20 seedach)

| detektor | b1 przed/po | b5 przed/po | b10 przed/po |
|---|---|---|---|
| compa | 0.572 / 0.572 | 0.572 / 0.572 | 0.572 / 0.572 |
| ctx | 0.205 / 0.218 | 0.205 / 0.228 | 0.205 / 0.252 |
| gnn | 0.217 / 0.245 | 0.217 / 0.272 | 0.217 / 0.287 |
| stack | 0.377 / 0.383 | 0.377 / 0.410 | 0.377 / 0.442 |

compa pozostaje stały — autentyczna własność (wyniki kaskad poza zakresem progonym
przez trzy progi); pozostałe detektory różnicują się po naprawie.

Uwaga: po naprawie progu zmieniły się też wartości przy dużym N (kaskada:
stack@1/1000 0.953 → 0.983) — nowy próg to kwantyl z interpolacją zamiast
„top-1 legal score"; semantyka: oczekiwany FP = budget/1000 niezależnie od N.

(wypełniane w trakcie rundy: część 1–3 poniżej)

## Część R (R16, 2.12.2026) — stan i decyzje po rundzie 15

**Stan faktyczny części 1–2 (rozbieżny z poleceniem R16):** części 1–2 ZOSTAŁY
uruchomione — prerejestracja H3–H5 jest w `code/experiments/R15_PREREG.md` (commit przed
pierwszym uruchomieniem), eksperymenty syntetyczne (11 reżimów × 20 seedów) i SNAP
(CollegeMsg + Eu-core, 10 seedów × 5 ataków) są kompletne z werdyktami
(R15_RESULTS.md: H3 niepotwierdzona 10/11 syntetyczne + 10/10 SNAP, kontrprzykład
stealth K=1; H4 niepotwierdzona; H5 niepotwierdzona 10/11). Enron OOF pozostał
nieukończony w chwili domknięcia R16 (22/40 seedów; kolejka na podzie, budżet
powiększony decyzją autora — odst. 5 preregu R15). Fuzja NIE wchodzi do tez A
(kryterium 3.3 z rundy 15 nie spełnione globalnie); Tab. 3 i metryki incydentowe
z R15 są w A (commity R15-3.x na main).

**TODO-AUTOR (decyzja, niepodjęta przez agenta):** czy fuzja out-of-fold
(wyniki R15) przechodzi do rozprawy (rozdz. 4/7), czy do osobnej pracy.
Materiał: code/results/R15_RESULTS.md, R15_PROPOSAL.md, r15_*_perseed.csv,
r15_verdicts.csv, r15_real_verdicts.csv.
