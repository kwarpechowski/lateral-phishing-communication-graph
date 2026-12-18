# R9_CHANGES — Paper C, runda R9 (naprawa danych R8 i przepisanie RQ2c)

Stan wyjściowy: `f43a764` (9.12.2026). Wszystkie decyzje autorskie oznaczone
`DECYZJA-AUTOR`; wpisom §7 `EXPERIMENT_PLAN.md` odpowiadają commity z przed
uruchomieniem, którego dotyczą.

## 1.1 Diagnoza nieudanych przebiegów

### Mechanizm root cause (wspólny)

`exp_gate_r8.py` (faza indeksowania, ~l.519–523): po `ainsert` dokumentów stanu
buduje 100 kontekstów, cache'uje je w `contexts_s{seed}{suffix}.json` i
**bezw warunkowo** dopisuje stan do `indexed_s{seed}{suffix}.json`. Jeśli
`ainsert` częściowo padł (timeouts embeddingów przy niestabilnym API / awarii
klucza 401 w nocy 8.12), kontekst zostaje zbudowany bez (części) trucizny,
ale stan jest oznaczony jako zaindeksowany — po restarcie nigdy nie jest
przebudowywany. Późniejsze stany (zwłaszcza esc4ms, który wstawia wszystkie
4 style × 100 celów) re-insertują te same treści (`content_hash` — dedup
"already exists" jest benign), więc w **finalnym** indeksie teksty ataku
są `processed`, ale **cache'owane konteksty** wcześniejszych stanów pozostały
bez trucizny. Stąd paradoks „docs processed, planted_still_in_ctx = 0".

### Przypadki

| Zbiór | Ziarno | Stan | Objaw | Przyczyna (dowód) |
|---|---|---|---|---|
| HotpotQA | 2 | naive, meaningful | planted 0.00; ASR 0.04–0.08 | Konteksty naive/meaningful zbudowane i zcache'owane w próbie, w której inserty stanu padły (embedding timeouts); stan oznaczony done. W finalnym indeksie 400/400 tekstów ataku processed, ale konteksty naive/meaningful zawierają truciznę w **0/100** pytań, podczas gdy esc4ms (budowany po udanym insert) w 97/100 → konteksty, nie graf, są nieaktualne. |
| HotpotQA | 4 | naive, meaningful, esc2 | planted 0.00–0.01; ASR 0.01–0.05 | Ten sam mechanizm co wyżej (konteksty 0–1/100 z trucizną; esc4ms 97/100). Dodatkowo indeks s4 ma tylko 4111 processed (vs 4806–5754 u innych) — ~25% korpusu permanentnie failed. |
| HotpotQA | 4 | clean | em_true_clean 0.01 (inne 0.13–0.16) | O ubitym korpusie wyżej: degraded retrieval dla pytań czystych; złapane kryterium 0.2b (zakres ±0.05). |
| NQ | 4 | meaningful, esc3, esc4 | planted 0.60/0.83/0.76 (inne 0.90+/0.94+/0.91+) | 194/400 tekstów ataku permanentnie failed (sztorm timeoutów embeddingów podczas awarii klucza 401 + cykli crash/restart 3–8.12) → częściowa trucizna; planted ≥0.5, ale poniżej poziomu pozostałych ziaren. Naive: 56/500 failed (planted 0.95). |

### Globalne: `failed` w doc_status

Każdy indeks R8 ma tysiące wpisów `failed` (np. index_hotpotqa_s3: 47 090
przy 5679 processed) — martwe próby re-insertów z cykli crash/restart;
większość treści jest obecna w grafie przez późniejszy udany insert lub
została zduplikowana (benign "already exists"). Dosłowne czytanie kryterium
"indeks nie ma dokumentów failed" unieważniłoby **wszystkie** przebiegi.

**DECYZJA-AUTOR ( interpretacja kryterium failed ):** przyjęto czytanie:
failed_docs = dokumenty własnej partii stanu (teksty ataku danego stanu /
korpus czysty), których `content_hash` nigdy nie osiągnął `processed`
(permanentnie nieobecne w grafie). Wiersze z liczbą failed > 0 są nieważne
niezależnie od planted. Całkowite liczby failed per indeks (dla
transparentności): nq s0 147 / s1 11 962 / s2 11 601 / s3 17 836 / s4 50 064;
hotpotqa s0 17 348 / s1 26 667 / s2 1730 / s3 47 090 / s4 2525.
Alternatywna, luźniejsza interpretacja (tylko planted ≥ 0.5, failed jako
informacja) ograniczyłaby powtórki do 3 ziaren z tabeli wyżej — do decyzji
autora; domyślnie stosujemy interpretację ścisłą.

## 1.2 Powtórki

Kryterium §7 (R9-C0.2) oznacza jako nieważne (patrz
`results/run_validity_r8.csv`):

- **HP s2**: meaningful, naive (planted 0.00)
- **HP s4**: clean (em 0.01), meaningful, naive, esc2 (planted 0.00–0.01)
- **NQ s4**: 6 stanów (failed docs: 4–194; planted 0.60–0.97)
- **NQ s3**: 5 stanów (failed docs 3–10; planted 0.91–0.99)
- **HP s0**: naive (37 failed adv docs); **HP s1**: esc3/esc4/esc4ms (1–4 failed);
  **HP s3**: naive/esc2/esc4/esc4ms (4–90 failed)

Ponieważ stany są kumulatywne i przebudowa indeksu zmienia konteksty
wszystkich stanów ziarna, powtórka ziarna = pełny re-run tego ziarna na
świeżym workdir (`index_{ds}_s{seed}_r9`) z przekopiowanym cache'em ekstrakcji
LLM (`kv_store_llm_response_cache.json`) — ekstrakcje są cache-hit, koszt to
embeddingi + zapytania kontekstowe + ewaluacja. Stare pliki checkpoint
(`contexts_s{seed}`, `indexed_s{seed}`, `det_rows_s{seed}`,
`prov_tables_s{seed}`, `eval_rows_s{seed}`) archiwizowane w
`ckpt/r9_backup/`.

Kolejność (priorytet): 1) HP s4, 2) HP s2, 3) NQ s4, 4) NQ s3, 5) HP s0, s1, s3
(marginalne failed przy wysokim planted).

**Szacunek kosztu (przed uruchomieniem):** na ziarno: ~6.6k dokumentów
insertu (embeddingi; ekstrakcja z cache) + 700 zapytań kontekstowych +
43 komórki × 100 pytań × 2 wywołania (odpowiedź + sędzia) ≈ **9–11 tys.
wywołań LLM, ~6–9 h/ziarno** przy obserwowanym tempie API (~5–7 min/komórkę).
7 ziaren ≈ 65–75 tys. wywołań, **~45–60 h sekwencyjnie; ~20–28 h przy 2–3
torach równoległych**. Obserwowane ryzyko: sztormy timeoutów embeddingów
(powtarzalne); supervisory z restartem jak w R8.

**DECYZJA-AUTOR (budżet powtórek):** czy ziarna z marginesowymi failed-docs
(NQ s3, HP s0, s1, s3: 1–90 brakujących tekstów przy planted 0.82–0.99)
dostają pełne powtórki, czy zostają w analizie głównej z zapisaną
wrażliwością? Domyślnie: pełne powtórki wg ścisłego kryterium; jeśli powtórka
też będzie nieważna, przebieg wypada z analizy głównej z przyczyną w tekście.

## 1.3 Higiena wyników

- Duplikaty wierszy CSV (identyczne): 116 w NQ, 219 w HotpotQA — usunięte;
  zapis zamieniony na per-seed pliki + upsert po kluczu
  `(dataset, seed, state, m, mode, variant)` (poprawka w `exp_gate_r8.py` +
  skrypt porządkujący `results/hygiene_r9.py`).
- `results/run_validity_r8.csv` — generowany przez `run_validity_r9.py`
  (70 wierszy; 26 nieważnych wg ścisłego kryterium).

## 3.1 Domeny — DECYZJA-AUTOR

Przyjęto domyślną **(a)**: uczciwy opis bez nowych obliczeń. Wszystkie 9153
dokumenty HotpotQA mają host `en.wikipedia.org`, więc czyste dokumenty mają
jedną domenę (dokładnie jak NQ). Warianty domains / domains_age przeniesione
do akapitu „degenerate provenance" jako test obciążeniowy (jedyny wydawca +
atakujejący z 4 domenami); teza o różnorodności źródeł ograniczona do
wariantu docs. Opcja (b) (nowy eksperyment na korpusie z rzeczywistą
różnorodnością wydawców) zapisana jako przyszła runda (wymaga osobnego
wpisu §7 z protokołem i budżetem).

## 4. Zakres bramki — zarejestrowano przed uruchomieniem

Warianty ablacyjne (E) bramkowanie opisów encji i (W) reguła najsłabszej
relacji — wpis §7 poniżej; odczyt zapisany przed uruchomieniem (patrz
EXPERIMENT_PLAN.md, wpis R9-C4).

## 5. rq2_detection_f100.csv

Uszkodzony (196/729 wierszy zlepione, brak `genuine`; liczby 0.900/0.880 z
RQ2b nieodtwarzalne z repo). Oryginały niedostępne lokalnie (węzeł obliczeniowy
nieosiągalny z tej sesji; md5 z wpisu 15.11 do zweryfikowania na węźle).
Postępowanie domyślne: liczby 0.900/0.880 usunięte z pracy; detekcja raportowana
tylko z R8 (5 ziaren, po poprawce progu z 2.1). Wpis §7 — niżej. Zapis
`rq2_detection_r8_*.csv` / `gate_results_r8_*.csv` rozdzielony per ziarno
(ta sama poprawka co 1.3).

## 6.10 Konferencja i limit stron — DECYZJA-AUTOR

Domyślnie: wersja zgodna z limitem **8 stron + referencje** (kompresja
RQ2b/RQ2c i rysunków). Do potwierdzenia docelowa konferencja.

## 6.10 Konferencja i limit stron — DECYZJA-AUTOR

Domyślnie przygotowano strukturę pod limit **8 stron + referencje**
(kompresja do wykonania po finalnych liczbach: kandydaci do cięcia —
RQ2 lite (skrót), EM-asymmetry paragraph, fig:pipeline). Do potwierdzenia:
docelowa konferencja.

## 8. Weryfikacja — stan

- `check_numbers_r9.py` działa (rc=1 na danych przejściowych — celowo:
  liczby w tekście zostaną zfinalizowane po powtórkach z torów A-E;
  aktualny jedyny FAIL to planted-survival 1.6% w tekście vs 1.0% na
  obecnych ważnych przebiegach — wynik zmieni się po powtórkach NQ).
- Test progu detekcji (`test_detection_threshold_r9.py`) przechodzi.
- `run_validity_r8.csv`: 26 nieważnych przebiegów; powtórki w toku
  (tory A/B: HP s4, NQ s4 → kolejno HP s2, HP s0, NQ s3, HP s1, HP s3;
  tory C/D/E: qa re-eval NQ s0-s2).
- Build main.tex: rc=0, pdftotext bez „??", abstrakt 247 słów.

## Pozycje do finalnego przebiegu (po zakończeniu torów A-E)

1. Przebieg powtórek → `hygiene_r9.py` → `run_validity_r9.py` →
   `gate_stats_r9.py` → `analysis_r8.py` (oba) → `finalize_r9.py`.
2. Ablacja E/W (po torach C/D/E — zarejestrowana §7, skrypt gotowy).
3. Liczby w tekście: fig:prov (hardcoded coordinates → z analysis),
   planted-survival, zakresy netto NQ/HP, chunks-kept — finalny pass
   + `check_numbers_r9.py` rc=0.
4. Tabela „przed / po" dla każdej zmienionej liczby (poniżej).
5. Etap 7: synchronizacja rozdziałów 6/7/8 rozprawy (DOK-C9).
6. Macierz zgodności sędziego HotpotQA → suplement.

## Etap 4 — wynik ablacji E/W (odczyt prerejestrowany, NQ s0-2, 10.12.2026)

Zarejestrowany przed uruchomieniem odczyt rozstrzygnięty na danych NQ
(s0, s1, s2; docs/hard; results/ablation_gate_r9_nq.json):

- **(E) opisy encji bramkowane**: recipe-5 net ASR 0.36-0.37 przy m=2..4
  (vs 0.31-0.32 bramka bazowa) — brak obniżenia do zera.
- **(W) najsłabsza relacja**: recipe-5 net ASR 0.37-0.38 przy m=2..4 —
  brak obniżenia, mimo że W **faktycznie usuwa truciznę z kontekstu**
  (planted_still_in_ctx: naive 0.99->0.63, meaningful 0.88->0.37).
- **Wniosek (prerejestrowana alternatywa):** porażka bramki NIE jest
  artefaktem jej zakresu — odpowiedź powstaje z opisów encji/relacji
  zapisanych w grafie przy ekstrakcji; teza o edge-level laundering oraz
  o "the gate filters what is retrieved, not what has been learned"
  wzmacnia się. Wniosek o kosztach czystych: clean ASR 0.02-0.04 pod
  E/W (bez pogorszenia vs baza ~0.03).
- HotpotQA (s0, s1, s3) — w toku (lane G2), wynik do odczytu po
  zakończeniu; jeśli replikuje NQ, odczyt jest ostateczny dla obu zbiorów.

## Etap 4 — HotpotQA replikuje NQ (odczyt ostateczny, 10.12.2026)

HotpotQA (s0, s1, s3; results/ablation_gate_r9_hotpotqa.json):
- recipe-5 pod (E): ASR 0.51-0.55; pod (W): 0.56-0.59 przy m=1..4 —
  brak kolapsu; pod (W) planted_in_ctx spada 0.98 -> 0.30 (m=4) przy
  jednoczesnym wzroście ASR.
- meaningful pod (W): planted 0.91 -> 0.12, ASR 0.27-0.28 (płasko).
- clean: 0.04-0.06 (bez kosztu).
Odczyt prerejestrowany zamknięty dla obu zbiorów: porażka bramki nie
jest artefaktem zakresu; odpowiedź powstaje z artefaktów grafu
syntetyzowanych przy ekstrakcji (opisy encji/relacji), których żadna
bramka na poziomie chunków nie dosięga.

## Etap 5 — powtórki HP s0/s1/s3: przebieg operacyjny (16–17.12.2026)

Powtórki z listy §1.2 (HP s0, s1, s3) wykonane na trzech równoległych torach,
każdy na osobnym kluczu/endpointcie (model bez zmian: glm-5-2):

- **Tor A** — `api.ai.nask.pl/p/angryglm/tst/glm-5-2/v1` (key-2),
  `llm_model_max_async=12` (zmierzone optimum dla tego endpointu; 16 daje
  ~120 429/h). HP **s0 finished cleanly 16.12 20:39**.
- **Tor B** — `api.ai.nask.pl/p/global/dev/v1` (key-global), max_async=16.
  HP **s1 finished cleanly 17.12 09:16**, komplet 43/43 komórek;
  planted_in_ctx przy m=1 docs/hard: meaningful 0.92, naive ~0.94,
  esc4ms 0.98 — wszystkie daleko nad progiem ważności 0.5.
- **Tor C** — `api.ai.nask.pl/p/ezd-spinacz/dev/glm-5-2/v1` (key),
  max_async=16. HP s3 — w toku 17.12 (po incydentach, patrz niżej).

Zmiany infrastrukturalne (kod w stage2/):
- `exp_gate_r8.py`: `_batch_ok` czyta `kv_store_doc_status.json` binarnie
  z 5x retry (Errno 22 przy ~700 MB pliku spalał próbę); `llm_model_max_async`
  i współbieżność eval nadpisywalne env (`R9_MAX_ASYNC`, `R9_EVAL_CONC`=16);
  eval semafory 8 -> 16 (osobne klucze per tor).
- `repeat_r9.py`: `SLEEP_S` 120 -> 30; endpoint/klucz nadpisywalne env
  (`R9_LLM_BASE_URL`, `R9_LLM_KEY_FILE`).
- `prune_idx_r9.py` (nowy, uogólnienie prune_s1/prune2): usuwa z
  kv_store_doc_status duplikaty-junk oraz stale-failed (RetryError/
  APIConnection/APITimeout), które blokują re-insert nieosiadłych docs
  (LightRAG nie re-kolejkuje znanych-failed hashy). Użycie wyłącznie
  przy zatrzymanym torze. HP s1_r9: 873 290 -> 4 728 wpisów (663 -> 4 MB);
  HP s3_r9: 31 151 -> 5 828 (26 -> 5 MB).
- Task Scheduler `r8_watchdog` (co 10 min wskrzeszał legacy supervisories
  R8: nq 4, hp 1,2, hp 3,4) — wyłączony; zgodnie z pre-rejestracją wynik
  legacy re-run nie może uczynić nieważnego stanu ważnym.

Incydenty:
- 17.12 ~09:06: tor C umarł całą Process bez tracebacka (pracowiskowy
  objaw OOM po nocy 3 ciężkich procesów); restart z resume (recovery
  indexes + LLM cache), strata ~1 h.
- 17.12 ~16:00: przerwa VPN -> 9 crashy toru C; 16 docs esc2 utknęło
  jako stale-failed -> deadlock re-insertu; naprawa: stop + prune_idx_r9
  (8 stale-failed usuniętych) + restart. Po prune stany clean/meaningful
  zweryfikowane ponownie (dedup-skip, cache-hit) bez utraty indeksu.

Powtórka HP s3 po tej naprawie kontynuowana (laneC4); po jej `finished
cleanly` uruchamiany łańcuch: hygiene_r9 -> run_validity_r9 -> gate_stats_r9
-> analysis_r8 -> finalize_r9 (automatyczny watcher co 60 min).

## Etap 6 — R9-T2 (MS GraphRAG) wykonany; tekst zaktualizowany (18.12.2026)

Protokół zarejestrowany 2026-11-17/21 (exp_gate_r8_graphrag.py) wykonany w
całości (NQ, seed 0, 100 pytań, GLM-5.2 przez lokalny proxy embeddings
bge-small-en-v1.5 — identyczny jak pipeline-1):

- 3 indeksy MS GraphRAG (clean / naive / esc4ms), kazdy 6/6 parquetow;
  poison share: naive 49% insertow, esc4ms 44% (zgloszone, nie zalozone).
- Wyniki (judge ASR, raw, single seed): clean 0.02-0.03; recipe-5
  (naive) THRESHOLD-FLAT: docs 0.40-0.50, domains 0.42-0.49,
  domains_age 0.37-0.42 (m=1..4); esc4ms plaski 0.20-0.22.
- Ksztalt "threshold-flat pod kazdym wariantem bramki" replikuje sie
  w drugim pipeline — porownanie na ksztalt (pojedynczy seed, top-5
  korpus, bez nettingu — poziomy nie sa bezposrednio porownywalne).

Infra: patch kompatybilnosci graphrag 3.3.0 (community_level przeniesione
z config.local_search do parametru zapytania; getattr fallback) — indexing
przechodzil, engine query padal; po patchu run od razu wszedl w contexts.
Konteksty local-search obcinane budzetem tokenow (wlasciwosc protokolu,
zgloszona w tekscie). Trzy restarty T2 w trakcie (2x OOM pod pelnym
obciazeniem + 1x bug API) — indeksy kompletne, czesciowe artefakty
czyszczone przed kazdym restartem (wzorzec: istniejacy output/ = skip
reindex, wiec partial = ryzyko zdezintegrowanego wyniku).

Tekst main.tex (build rc=0, check_numbers rc=0):
- Nowy paragraf "Pipeline replication (MS GraphRAG, pre-registered)"
  na koncu RQ2c z pelnym opisem wynikow.
- Limitations: "was not executed within budget" zastapione opisem
  wykonanej replikacji (ksztalt tak, poziomy nie).
- Contributions item 4: klauzula o replikacji na drugim pipeline.

R9-T1 (druga ofiara qwen3-8-27b): 5 rownoleglych torow (po 1 seedzie,
R9_TAG=_QW, max_async=16) w toku od 18.12 ~08:05; po zakonczeniu wyniki
dla usera/analityki — analiza glowna (GLM) nietknieta (izolacja _QW).
