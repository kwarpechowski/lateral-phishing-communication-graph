# R11_CHANGES — dziennik zmian Rundy 11

Stan wyjściowy: `main` @ `f04365d` (30.11.2026). Zakres: A (`A-Journal/`), B
(`B-Conference/`), kod `code/`. Wszystkie liczby poniżej z `code/results/*.csv`
wygenerowanych przez zacommitowany kod (reguła 1).

## Decyzje podjęte w rundzie

| ID | Decyzja | Uzasadnienie |
|---|---|---|
| A5 | **wariant 2**: bit rytmu usunięty z uprzęży cb (rhythm_off, kolumna 0.5), kontrole oracle cb usunięte, statyczny GCN dodany do kontrastów headline | uprząż cb jest jedno-okresowa: estymator zwraca tam same NaN (brak tygodni historii — `rhythm_est.py` dokumentuje to strukturalnie), a bit z wyroczni jest odwracany przez mimikrę ataku (45–48% ataków w rytmie vs 18–20% legalnych → sam bit AUC 0.64 wskazuje atak przez bycie w rytmie). Wariant 1 (oś tygodni w cascadebench + reorganizacja protokołu benign) odrzucony: przebudowa całego harnessu zamiast usunięcia artefaktu. Mimikra/off_hours pozostają w generatorze (rozkład czasu bez zmian); opis mimikry rytmu do usunięcia z tekstu A (A7). |
| A6 | **Enron bounded pominięty w tabeli** | tylko 1 seed / 8 ataków (za mało na CI, przeciwieństwo deklarowanego minimum 6 seedów); SNAP bounded (CollegeMsg + Eu-core, po 10 seedów) raportowany; Enron unbounded (6 seedów) bez zmian. Agregat Enron rebuilt: blast/stealthy (stare przebiegi, brak per-seed plików) + adaptive_* z per-seed R9. |
| A1 (fix) | `org_map` przekazany jawnie do `split_events` | przy `python exp_cascade.py` moduł jest `__main__`; import `exp_cascade` w `eval_split` tworzył drugi egzemplarz z pustym `_ORG_CACHE` w trybie scale → pusty zbiór testowy (org240/org1600 padały). |

## Bramka kontrolna (R11-A4, `results/R11_gate.csv`, 5 seedów, WEEKS=3)

Warunki bramki i wynik (PASS = kontynuacja pełnych przeliczeń):

| Warunek | Wartość | Status |
|---|---|---|
| time_only na tygodniu ataku < 0.75 | cascade 0.663; det_K1 0.429; det_K999 **0.726**; emp_K1 0.627; emp_K999 0.604 | PASS (det_K999 przy granicy — patrz uwaga niżej) |
| benign in-rhythm (wyrocznia) 0.80–0.90 | 0.837–0.857 we wszystkich konfiguracjach | PASS |
| sam bit est ≤ oracle + 0.02 | wszędzie est < oracle (np. cascade 0.707 vs 0.775; det_K1 0.498 vs 0.813) | PASS |
| NaN rytmu est w tygodniu ataku (raport) | cascade/K999: 0.00/0.00; stealth K1: ataki 0.46, benign 0.40–0.47 | raportowane |

**Uwaga do time_only:** det_K999 = 0.726. Struktura czasu wewnątrz tygodnia ataku
pochodzi stąd, że atak rozmieszczany jest sekwencyjnie (t0 + hop), a benign
równomiernie — LightGBM na surowym numerze kubełka częściowo to widzi. Wartość
poniżej progu alarmowego 0.75; do tabel włączony jako jawny wiersz kontrolny.

**Zmiana hierarchii detektorów (reguła 3 rundy — powiadomienie przed A7):**

| Detektor | Przed (ocena jak dotychczas, weeks3) | Po (tydzień ataku, bramka 5 seedów) |
|---|---|---|
| Hand-crafted context (tab_ctx) | 0.91 | **0.858** (norhythm 0.813; oracle 0.882) |
| Temporal GNN (est) | 0.92 ± 0.03 | **0.817** (norhythm 0.741; oracle 0.858) |
| Static GNN | 0.81 | 0.834 (oracle 0.866) |
| COMPA | 0.83 (blast) | 0.777 (czujność operacyjna 0.27 — do potwierdzenia pełnym runem) |
| rhythm-only (oracle) | 0.50 („slot-indistinguishable") | **0.775** — po A2/A3 bit wyroczni jest silnym sygnałem |
| rhythm-only (est) | ~0.61–0.69 („dormant marker") | 0.707 |

Wniosek wstępny: **pod uczciwą oceną na tygodniu ataku ręczny kontekst ≥ temporal
GNN w harnessie kaskady** (0.858 vs 0.817); przewaga temporal GNN nad kontekstem
pozostaje w harnessie stealth K999 (0.840 vs 0.819 det; 0.823 vs 0.786 emp).
Zdanie abstraktu o „slot-indistinguishable… rhythm-only control stays at chance"
było artefaktem błędu A2 (rytm generatora z seeda 0 vs wyrocznia bieżącego
seeda). **Przepisywanie abstraktu wstrzymane** do decyzji autora (reguła 3).

## Tabela przed/po — liczby do tekstu (uzupełniane po pełnych przeliczeniach)

### A / Tab. 3 (hierarchia, `exp_cascade_weeks3.csv`)

| Liczba | Przed | Po |
|---|---|---|
| tab_1hop AUC | 0.86 | (po runie) |
| gnn_static AUC | 0.81 | (po runie) |
| tab_ctx AUC | 0.91 | (po runie) |
| compa AUC / czujność | 0.83 / — | (po runie) |
| tgn_pyg AUC | 0.91 | (po runie) |
| gnn_temporal AUC | 0.92±0.03 | (po runie) |
| gnn_temporal_shuf | 0.81 | (po runie) |
| rhythm-only oracle | 0.50 (ręcznie w results.tex) | (z generatora tabel) |
| „dormancy marker 43%" | obecny | do usunięcia (A7) |

### A / Tab. 4 (stealth, `exp_cascade_stealth_weeks3.csv`)

| Liczba | Przed | Po |
|---|---|---|
| COMPA czujność K=1 | 0.00 | (po runie) |
| temporal vs volume det | +0.07–0.12 AUC, p<0.001, δ≥0.76 | (po runie) |
| emp K=2 | +0.035 (p=0.006, δ=0.43) | (po runie) |

### A / Tab. 5 + kontrasty (uprząż cb, wariant 2)

| Liczba | Przed | Po |
|---|---|---|
| hopper/reczny/temporal bez bitu rytmu | (na odwróconym bicie wyroczni) | (po runie) |
| statyczny GCN w kontrastach | brak | (po runie; przed: 0.80 vs 0.68 w punkcie kontrastu) |

### A / Tab. 6 (realgraphs, A6)

| Liczba | Przed | Po |
|---|---|---|
| SNAP adaptive bounded (college/eu) | brak wierszy w tabeli | 10 seedów, AUC + probe + delay median |
| Enron bounded | (1 seed, poza tabelą) | pominięty + uzasadnienie w tekście |

### B

| Liczba / element | Przed | Po |
|---|---|---|
| tab_inv1 wiersze | „Multiplex + rhythm 0.88" | 0.70 / 0.88 / 0.90 / 0.95 / 0.51 (z generatora) |
| deklaracja AI | w `\ifanon` (znika w recenzji) | zawsze widoczna |
| rytm B | „honest… the only kind a deployment has" | transdukcyjnie z nazwy + zdanie w Methods i Limitations |

## Otwarte punkty

1. Pełne przeliczenia (cascade/org/scale240/scale1600/sweep/fpr/arch/tgn/legal + stealth 10 bloków × 20 seedów) — w toku na podzie Runpod (`r11-recompute`).
2. Przepisanie tekstu A (A7) — **wstrzymane** do akceptacji zmiany hierarchii (reguła 3).
3. Synchronizacja rozprawy + README — po A7.
4. `pytest code/tests code/cascadebench/tests` zielone: 19 passed lokalnie (po guardzie test_causality); pełna komenda zbiera się bez INTERNALERROR.
