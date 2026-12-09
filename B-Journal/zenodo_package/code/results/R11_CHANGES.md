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

## Tabela przed/po — PEŁNE WYNIKI (po przeliczeniach z poda, 14:50–15:00)

Pełna tabela przed/po w `results/R11_numbers_po.csv`. Najważniejsze zmiany:

### Tab. 3 (hierarchia, cascade blast, attack-week eval)

| Detektor | Przed | Po |
|---|---|---|
| Hand-crafted context | 0.91 | **0.858** (r1 0.108) |
| Static GNN | 0.81 | 0.845 |
| Temporal GNN (est) | **0.92 ± 0.03** | **0.818** (norhythm 0.740; oracle 0.857) |
| 1-hop | 0.86 | 0.816 |
| COMPA | 0.83 | 0.777 (r1 0.257 — nadal najwyższa czujność operacyjna) |
| Library TGN (PyG) | 0.91 | 0.827 |
| Temporal (time-shuffled) | 0.81 | 0.820 — **kontrola shuffle już niczego nie niszczy, bo przewagi nie ma** |
| rhythm-only oracle | 0.50 („slot-indistinguishable") | **0.775** — artefakt błędu A2 |
| rhythm-only est | 0.61–0.69 („dormant marker") | 0.707 |
| time_only (nowy) | — | 0.663 |

### Tab. 4 (stealth, 20 seedów) — kluczowe

| Wiersz | Przed | Po |
|---|---|---|
| COMPA K=1: AUC / czujność | 0.61 / 0.00 | 0.508 / 0.002 |
| ctx K=1 (det): AUC / czujność | ~0.61 / ? | **0.722 / 0.148** |
| temporal GNN K=1 (det) | 0.61 / 0.05 | 0.584 / 0.050 |
| det K=2: ctx vs tgn | ? | **ctx 0.809 > tgn 0.718** |
| det blast: ctx vs tgn | ? | tgn 0.833 > ctx 0.820 |
| benign off-rhythm (tc) | 28–30% (bug A3) | **0.150** (85/15 zgodne z metodologią) |
| ataki off-rhythm (tc) | ~30% | 0.698 (atak przejmuje sygnał rytmu) |
| no-history ataków K=1 | 43% („dormancy marker") | 0.437 — zostaje jako audyt K=1, znika w blast |

### Indukcyjnie (org / scale)

| Skala | Przed | Po |
|---|---|---|
| N=150 org: ctx/compa/tgn | remis 0.89–0.90 | **ctx 0.855** / 0.770 / 0.827 |
| scale240 | ctx 0.90 / tgn 0.81 | **ctx 0.841** / tgn 0.789 |
| scale1600 | ctx 0.92 / tgn 0.83 | **ctx 0.867** / tgn 0.805 |

### FPR harness (10 seedów) i legal cascades (20 seedów)

- blast: ctx 0.853 / compa 0.766 / tgn 0.811; stealthy: **ctx 0.802** / tgn 0.711 / compa 0.533.
- Legal cascades: **temporal GNN najlepszy** (0.860 baseline → 0.879 legal-hard — trudne negatywy pomagają GNN; wcześniej „koszt ≤ 0.013 AUC").

### Uprząż cb po wariantcie 2 (headline, 20 seedów, bez bitu rytmu)

| Detektor | skryty [CI95] | naiwny [CI95] |
|---|---|---|
| 1-hop | 0.522 | 0.699 |
| COMPA | 0.588 | 0.696 |
| hopper | 0.635 | 0.821 |
| anomaly-forest | 0.664 | 0.644 |
| **GCN-statyczny** | **0.786** [0.774–0.797] | 0.787 |
| reczny-kontekst | 0.634 | 0.755 |
| temporalny-GNN | 0.660 | 0.839 |
| temporalny-GNN-uwaga | 0.645 | 0.844 |

Kontrasty (skryty, Wilcoxon n=20): temporal vs COMPA **+0.072, p=0.0004, δ=0.73**
(teza główna POTWIERDZONA); reczny vs COMPA +0.046, p=0.001, δ=0.62; temporal vs
reczny +0.026, p=0.20 (remis); **GCN-statyczny vs temporal +0.126, p<1e-4, δ=0.92**
(static GCN dominuje reżim skryty — zgodnie z przewidywaniem specyfikacji R11-A5
„0.80 vs 0.68"); GCN vs COMPA +0.198, p<1e-4, δ=1.00.

## Wnioski do decyzji autora (reguła 3 — STOP przed A7)

1. **Teza T1 (sygnał odbiorczy > wolumen) WZMOCNIONA**: COMPA w stealth jest
   wszędzie ślepy (0.49–0.61, czujność ~0.00), kontekst odbiorczy 0.61–0.82.
   Wcześniej COMPA miał 0.76–0.83 w blast — po A2/A3 (benign w rytmie) nie ma
   już z czego liczyć sygnału.
2. **„Temporal GNN > ręczny kontekst" NIE POTWIERDZA SIĘ** pod uczciwą oceną:
   w blast-cascade tab_ctx 0.858 > tgn 0.818; indukcyjnie tab_ctx wygrywa na
   każdej skali; w stealth tgn wygrywa tylko od K=3/blast (0.833 vs 0.820),
   przy K≤2 ctx lepszy (0.809 vs 0.718 det K=2). GNN pozostaje najlepszy
   dopiero w legal-cascades (0.86–0.88). Claim abstraktu „0.92±0.03" i zdanie
   o time-shuffle niszczącym przewagę przepadają.
3. **Bit rytmu po A2/A3 jest silnym sygnałem sam w sobie** (oracle 0.77–0.79,
   est 0.48–0.71) — zdanie abstraktu „slot-indistinguishable… stays at chance"
   było artefaktem błędu A2 i musi wypaść. Wiersze norhythm pokazują, że
   sygnał odbiorczy żyje bez bitu (ctx_norhythm 0.813 w blast vs 0.858 z bitem).
4. **W uprzęży cb (bez bitu rytmu) statyczny GCN wygrywa reżim skryty** (0.786
   vs 0.660 temporal) — wcześniej ten wynik był maskowany odwróconym bitem
   wyroczni; kontrast główny (sygnał odbiorczy > wolumen) pozostaje mocny.
5. Czujność operacyjna COMPA (0.26–0.29) pozostaje najwyższa w blast —
   claim „0.36 vs 0.25" do weryfikacji w A7: obecnie 0.257 (COMPA) vs 0.103
   (GNN) — kierunek zachowany, wartość 0.36 nieaktualna.

**Rekomendacja**: przepisać tezę A z „temporal GNN wykrywa to, czego wolumen
nie widzi" na „sygnał ODBIORCZY (kontekst ręczny, wzmocniony czasem) wykrywa
to, czego wolumen nie widzi; nauczony temporal GNN nie daje już przewagi nad
cechami ręcznymi pod uczciwą oceną, pozostaje najlepszy wobec fal legalnych".
Abstrakt i Tab. 3/4 do przepisania po akceptacji.

## Tabela przed/po — (poprzednia wersja robocza)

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

## Otwarte punkty — zamknięte w Rundzie 11

1. ✅ Pełne przeliczenia — wykonane na podzie Runpod (`r11-recompute`, 32 vCPU,
   zakończony i terminowany; koszt ~$7.7). Stealth 10 bloków × 20 seedów po
   restarcie z `n_jobs=1`/`OMP=1`: ~14 min/blok (wcześniej thread-thrash).
2. ✅ Przepisanie tekstu A (A7) — wykonane po akceptacji autora (abstrakt,
   highlights, Tab. 3/4/5 akapity i podpisy, rigor, stability, realgraphs,
   label noise, base rate, conclusion; rytm transdukcyjny nie dotyczy A).
3. ✅ Synchronizacja: rozprawa rozdz. 4 (hierarchia/stealth/bit rytmu/
   baselines/stabilność/rygor/fan-out/baza/SNAP-bounded), rozdz. 7 (synteza
   sygnału, kontrast), rozdz. 8 (RQ1, zakończenie), README (Odkrycia A + A3).
   Rozdz. 5 (multipleks) bez zmian — liczby B nie były przeliczane w R11.
4. ✅ `pytest code/tests code/cascadebench/tests` — 19 passed (pełna suite,
   po guardzie test_causality i fixie reload w combined run); sanity 15 passed
   po finalnych zmianach (gen_tables nie jest importowany przez testy).
5. ✅ Build LaTeX: A main.pdf (267 KB) + supplementary.pdf (136 KB),
   B main.pdf, rozprawa main.pdf (528 KB) — tectonic; archive.org bywał 503
   (przejściowe, wiażą sie z bundlem tectonic-default, nie z zrodłami).
6. PDFy prac A/B i rozprawy wypchniete do repo (-force-add przez gitignore *.pdf).

Dodatkowo zamknięte (2. iteracja R11):
- figury A przeliczone z nowych danych (fig_cascade_detectors/scale/enron/fpr/
  realgraphs/stealth/graph); fig_enron naprawiony (filtr timing=det po R9);
  skopiowane do A-Journal/figures; supplementary.pdf przebudowany z nowymi figurami.
- redakcja myślników: wszystkie „---" usunięte z results/methodology/conclusion/main
  A (49+9+4+8 linii → 0); abstrakt przepisany bez utraty treści.
- komentarz roboczy w results.tex (stare 0.72/0.097) zaktualizowany do liczb R11.

Pozostałe do decyzji autora (poza zakresem R11):
- dopieszczanie E (venue SaTML/AISec/NDSS-WS), wysyłka A (JNCA) i D (Neurocomputing),
- TODO w main.tex: grant (L172) i Zenodo (L177) przed wysyłką,
- Overfull \hbox 117pt przy \maketitle (puste boxy, anchor hyperref) — występuje
  też na HEAD pod tectonic 0.15; bez wizualnego efektu, benign.
