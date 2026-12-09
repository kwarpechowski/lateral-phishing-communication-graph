# R14_PREREG — eksperymenty usprawniające (gałąź r14-improvements)

Prerejestracja PRZED pierwszym uruchomieniem (zasada B.1). Każde odstępstwo od tego
pliku będzie dopisane w sekcji „Odstępstwa" z datą.

## Hipotezy

- **H1 (hybryda GNN + cechy odbiorcze)**: TemporalGNN z cechami kontekstu odbiorczego
  (burst, sender_recency, prop — te same co detektor ręczny, liczone zdarzeniowo-przyczynowo
  tylko z przeszłości) dołączonymi do cech krawędzi osiąga AUC ≥ max(kontekst ręczny, GNN)
  w: (i) kaskadzie domyślnej (Tab. 3), (ii) sweep K=1,2,3,5,blast (Tab. 4),
  (iii) uprzęży fal legalnych (5 warunków).
- **H2 (fuzja/stacking)**: regresja logistyczna na trzech wynikach (wolumen, kontekst, GNN),
  uczona na treningowej części tygodnia ataku (podział po ofiarach jak split_events),
  jest najlepsza w danym reżimie ALBO w 95% CI najlepszego detektora, w każdym reżimie:
  syntetycznym (obecnie prowadzi kontekst) i na realnych grafach (Enron full-density,
  CollegeMsg, email-Eu-core; obecnie prowadzi wolumen). Raportujemy też czułość@FPR 1%.

## Metryki

- AUC + czułość przy FPR 1% (standard repo: roc_auc_score, _recall_at_fpr).
- Metryki incydentowe (B3, z zapisu zdarzeniowego B0):
  - odsetek wykrytych kaskad przy budżecie alarmów 1, 5, 10 na 1000 legalnych wiadomości
    tygodnia ataku (próg liczony na legalnym ruchu tygodnia ataku, zdarzeniowo-przyczynowo);
  - czas do pierwszego alarmu w kubełkach od początku kaskady (t0 nadawcy);
  - przeliczenie bazowe: oczekiwana liczba fałszywych alarmów na incydent przy prevalence
    z sekcji base-rate.
- Porównania: bootstrap 95% CI po seedach (5000 resampli, seed 0 — jak boot_ci.py);
  „lepszy" = przewaga z CI nieprzecinającym 0.

## Warianty i siatki

- **Hybryda (H1)**: ef = concat(X1hop, Xctx) w TemporalGNN (DIM/epoki jak w danym
  eksperymencie bazowym; bez dodatkowego strojenia poza B4).
- **Fuzja (H2)**: LogisticRegression(C=1.0, solver lbfgs) na [score_compa, score_ctx,
  score_gnn]; fit wyłącznie na tr & attack-week; ewaluacja na te & attack-week.
  Uwaga znana z literatury: wyniki bazowych detektorów na części treningowej są in-sample
  (ryzyko optymistycznego biasu meta-modelu) — przyjmujemy świadomie, bo specyfikacja
  R14-B2 tego wymaga; odnotowane tutaj jako ograniczenie.
- **Strojenie (B4)**, ten sam budżet dla wszystkich detektorów:
  - GNN: DIM {24, 48, 64} × lr {0.01, 0.003} × epoki {100, 200} (12 konfiguracji;
    domyślne z kodu: DIM=24, lr=0.01, EPOCHS=200 w exp_cascade / 100 w exp_legal);
  - LightGBM (kontekst i wolumen): num_leaves {31, 63} × n_estimators {100, 200}
    (4 konfiguracje; domyślne: num_leaves=31, n_estimators=200).
- **B5**: exp_cascade (Tab. 3) przeliczone na seedach 0–19, bez strojenia.

## Seedy

- **Testowe (nietykalne przy strojeniu): 0–19.**
- **Walidacyjne (strojenie/wybór wariantu): 100–104**, ten sam protokół (tydzień ataku,
  WEEKS=3, R9_WEEKS=3, split po ofiarach).
- Ocena końcowa zawsze na 0–19. Seedy bazowe eksperymentów (exp_cascade_weeks3 itd.)
  pozostają nietknięte — nowe pliki wynikowe R14 mają własne nazwy (r14_*.csv/parquet).

## Zapis zdarzeniowy (B0)

- Opcjonalna flaga w exp_cascade, exp_cascade_stealth, exp_legal_cascade,
  exp_cascade_realgraphs_temporal (+ nowy runner exp_r14_scores.py): dump parquet
  code/results/scores/<harness>_seed<seed>.parquet z kolumnami:
  event_id, seed, cascade_id (attack; -1 dla benign), bucket, label,
  is_train (tr&attack-week), score_<detektor> (compa, ctx, gnn, [hybrid, stack]).
- Agregaty istniejących eksperymentów BEZ ZMIAN (pliki wynikowe istniejących
  eksperymentów nietknięte; dumpy to nowe pliki).

## Budżet i infrastruktura

- Runpod ≤ ~$10 (pods A40/A6000 EU-SE-1; transfer wyłącznie scp po SSH — port 22/tcp
  od utworzenia poda, sshd w CMD; żaden gist/host publiczny).
- STOP przy wyczerpaniu budżetu + raport z tego, co gotowe.

## Kryteria werdyktów

- **potwierdzona**: hipoteza spełniona we wszystkich wskazanych reżimach (dla H2:
  „najlepsza lub w CI najlepszego" w każdym reżimie);
- **niepotwierdzona**: kontrprzykład z CI nieprzecinającym 0;
- **niejednoznaczna**: pozostałe przypadki (np. remisy w CI).

## Odstępstwa

1. (1.12.2026) B0: zapis zdarzeniowy zrealizowany w exp_r14.py (runner) + `return_cids`
   w 3 uprzężach syntetycznych, a nie jako flaga w main() każdego eksperymentu —
   ta sama funkcjonalność, mniejsza inwazyjność; agregaty main nietknięte.
2. (1.12.2026) Epoki GNN w runach R14 per-uprząż zgodnie z bazowymi: cascade 200,
   stealth/legal 100 (EPOCHS z exp_cascade/exp_cascade_stealth/exp_legal_cascade).
3. (1.12.2026) Tune uruchamiany równolegle na podzie (podział seedów/konfiguracji na
   workerów, OMP=1, torch threads=1/worker); wybór nadal wyłącznie na 100–104.
4. (1.12.2026; data poprawiona 1.12.2026; wcześniej błędnie 28.12.2026) **Selekcja wg teorii pracy D (Kuraś et al.)**: wybór konfiguracji B4
   rozszerzony z argmax średniej (100–104) do LCB + evidence gate + re-test finalistów
   na DODATKOWYCH seedach walidacyjnych 105–109 (analog „re-training finalists" z D).
   Seedy 105–109 nigdy nie dotykają zbioru testowego 0–19; wybór nadal wyłącznie
   walidacyjny. Motywacja: winner's curse przy selekcji na średniej (praca D).
5. (1.12.2026; data poprawiona 1.12.2026; wcześniej błędnie 28.12.2026) **Wariant cascade_shipped** (eksploracyjny, po obejrzeniu wyników
   testowych B4): domyślny GNN + strojone LGBM. Decyzja „nie wysyłaj strojonego GNN"
   oparta na wynikach testowych → wariant oznaczony EKSPLORACYJNY w R14_RESULTS.md,
   nie wchodzi do analizy preregistrowanej (primary = tuned wg odstępstwa 4).
6. (1.12.2026; data poprawiona 1.12.2026; wcześniej błędnie 28.12.2026) CUDA testowane na A40 (R14_DEVICE=cuda): wolniejsze niż CPU
   (86 s vs 54 s/seed; tiny model + pętla po kubełkach) → obliczenia na CPU.
7. (1.12.2026; data poprawiona 1.12.2026; wcześniej błędnie 28.12.2026) Metryki incydentowe liczone lokalnie z parquet scores (r14_incident.py),
   nie na podzie; tune pisze per-seed AUC (r14_tune_perseed.csv) pod analizę LCB.
