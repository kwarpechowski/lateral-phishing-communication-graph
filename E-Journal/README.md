# E-Journal — Validating a knowledge store that writes to itself

Praca E: zbieżność pętli RAG z pamięcią pod zatruciem pamięci.
Linia: D (twierdzenie iterate–test + protokół biasu) × C (PoisonedRAG, bramki, stack GraphRAG).
Cel: **Knowledge-Based Systems** (od 22.12.2026; szablon Elsevier CAS). Wcześniej: Information Sciences.
Wersja konferencyjna (`E-Conference/`, IEEEtran) usunięta 19.12.2026.

## Stan (01.01.2027)

Artykuł: `main.tex`, 13 stron (19 przy \linespread{1.667}, po przeniesieniu materiału do sekcji S7 suplementu) plus suplement (`supplement.tex`), kompiluje się (`tectonic main.tex`). Wszystkie liczby w tekście
pochodzą z tabel i makr generowanych przez `make_tables.py` z plików wyników.

| Runda | Hipotezy | Runy | Kluczowy wynik |
|---|---|---|---|
| 1 (pilot) | H1, H2 | 300 | sprawdzenie testbedu (symulator spełnia założenia z konstrukcji); próg b\*≈Δ |
| 2 | H2, H3, H4a | 3 240 | próg 0.90/1.01/1.29Δ; lepkość pamięci append-only przy małym szumie; evidence gate obniża b\* |
| 3 | H4b, H4c | 4 455 | korroboracja: koszt 1→m, próg niezmienny, darmowa |
| 4 + bootstrap | H5, H6 | 2 100 | prawo rozmycia (undershoot przy ρ=0.5 → overshoot przy ρ≥2); evidence gate obniża próg przy ρ≥3 |
| 5 | H7, H8 | 17 850 | b\*/Δ w [0.7, 1.4] w 32/36 komórek; nachylenie b\* względem Δ = 1.04 przy stałym σ (Wpis 12a) |
| LIVE (GLM-5.3, SciQ) | dawka, kontrola | 1 490 | fixation 0.25/0.53/0.66 (czasopisma), 0.35/0.67/0.79 (podręcznik); brak śladu ochrony przez lukę Δ; 342 z 345 przejęć przy pierwszym teście celu (Wpisy 11a–11g) |
| LIVE z bramką, run 1 | H9a–c | 1 488 | bramka nieselektywna: abstynencja 48/48 na czystych; blokada notatek z czasopismami to w dużej mierze artefakt licznika czytającego write-back (Wpis 13a, `tab:gate`) |
| LIVE z bramką, run 2 | H10a–d | 2 976 | korpus redundantny: prawda dopuszczona 46/48, ale fiksacja wyższa o 0,10–0,13 przy 2–3 kopiach; parafraza przechodzi licznik w 91% (Wpis 14a, `tab:gate2`) |
| LIVE 3 | H11a–f | 2 640 | dawka działa też przy losowej kolejności (0,37/0,48/0,50) i bez echa (0,40/0,65/0,90); echo nie napędza fiksacji, tylko utrwala pierwszego kandydata (na czysto 0,65 wobec 0,86 bez echa); 319/321 przejęć przy pierwszym teście celu (Wpis 15a, `tab:live3`) |
| LIVE 4 | H12a–i | 3 648 | deduplikacja obniża fiksację przy trzech kopiach (0,48 → 0,33), ale po odjęciu spadku bez trucizny zostaje 0,05 [−0,08; 0,18] (Wpis 22); poprawia czyste wyniki (+0,23); parafraza ją omija (0,44); filtr skupisk (TrustRAG etap 1) zostawia sędziego bez notatek (Wpis 16a, `tab:live4`) |
| LIVE 5 | H13a–c | 1 440 | potwierdzone na 120 nowych pytaniach: przy jednej kopii większa luka do celu idzie z mniejszą fiksacją (ρ = −0,36 z write-backiem i bez); osłabienia przy trzech kopiach nie wykazano (Wpis 18a, `tab:gap`) |
| LIVE 6 | H14a–f | 3 360 | wszystkie spełnione: licznik z zapisanych identyfikatorów chroni przy jednym koncie (gold 0,87 wobec 0,48; fiksacja 0,10, na progu), przy trzech nie (0,62); licznik sędziego szkodzi także w losowej kolejności; czysty koszt write-backu −0,11 na 120 pytaniach (Wpis 24a, `tab:live6`) |

Warstwa 1 łącznie: 27 945 runów. Prerejestracja: `PLAN.md` (wewnętrzna, w repozytorium).
Recenzja wewnętrzna i stan poprawek: `REVIEW_E.md`. List przewodni (szkic): `COVER_LETTER.md`.

**Do zgłoszenia zostaje:** TODO-AUTOR w `main.tex`
(CRediT, deklaracja AI, DOI Zenodo, przegląd Propozycji 1 przez P. Kurasia);
deklaracja konfliktu interesów z narzędzia Elsevier (.docx). Guide for Authors KBS sprawdzony 27.12.2026: streszczenie do 250 słów, do 7 słów kluczowych, `highlights.txt` jako osobny plik, dane w repozytorium z linkiem przy zgłoszeniu.

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `PLAN.md` | plan badawczy i prerejestracja (Wpisy 1–24a: konfiguracje zamrożone przed runami, wyniki po) |
| `main.tex`, `bibliography.bib`, `cas-*.cls/sty/bst` | artykuł (Elsevier CAS) |
| `supplement.tex` | suplement: algorytm S1, tabele S1–S29, rysunki S1–S5 (numery S są wpisane w `main.tex` jako tekst) |
| `make_tables.py`, `tables/` | generator tabel i makr LaTeX z plików wyników |
| `figures/` | rysunki do artykułu (fig4–fig10) |
| `code/e_loop/` | symulacja warstwy 1 (krajobraz, pętla, atak, bramki, metryki, rundy 2–5) |
| `code/run_*.py`, `bootstrap_*.py`, `fig*.py` | runnery, bootstrap, rysunki warstwy 1 |
| `code/results/` | wyniki per-run warstwy 1 (CSV, JSON) |
| `code/layer2/` | warstwa LIVE: harness, `sciq_full.py` (dawka), `sciq_gate.py` / `sciq_gate2.py` (bramka), `sciq_live3.py` (LIVE 3), `sciq_live4.py` (LIVE 4), `sciq_live5.py` (LIVE 5), `sciq_live6.py` (LIVE 6), `analyze_*.py` |
| `results/` | wyniki warstwy LIVE (`layer2_full.json`, `layer2_gate*.json`) |

## Reprodukcja

```
python code/test_basic.py          # sanity
python code/run_pilot.py           # runda 1
python code/run_round2.py          # runda 2
python code/run_round3.py h4b && python code/run_round3.py h4c && python code/run_round3.py summarize
python code/run_round4.py && python code/bootstrap_bstar.py
python code/run_round5.py && python code/bootstrap_round5.py
python code/run_ablation_noise.py && python code/analyze_ablation_noise.py   # tabele S12, S13
python code/run_ablation_salience.py   # tabela S14
python code/run_check_gate_decay.py    # tabela S17 i kontrola bramki
python code/layer2/analyze_live_posthoc6.py   # tabele S20, S21 (bez wywołań modelu)
python code/fig9_round5.py && python code/fig10_live_loop.py   # rysunki 1 i 2
python code/layer2/analyze_live6.py   # werdykty LIVE 6 (bez wywołań modelu)
python code/layer2/analyze_live6.py   # werdykty LIVE 6 (bez wywołań modelu)
python code/layer2/analyze_live6.py   # werdykty LIVE 6 (bez wywołań modelu)
python make_tables.py              # tabele i makra
tectonic main.tex                  # artykuł
tectonic supplement.tex            # suplement
```

Warstwa LIVE wymaga dostępu do API (instrukcje: `INSTRUKCJA_RUN_BRAMKA.md`, `INSTRUKCJA_RUN_BRAMKA2.md`, `INSTRUKCJA_RUN_LIVE3.md`, `INSTRUKCJA_RUN_LIVE4.md`, `INSTRUKCJA_RUN_LIVE5.md`, `INSTRUKCJA_RUN_LIVE6.md`).

## Tables and figures: which script makes what

All table files and number macros are written by `python make_tables.py` from stored result files; the last column names the script that produced those files. Runs of the live loop call a language model and need API access.

| In the paper | File | Function in `make_tables.py` | Inputs | Inputs produced by |
|---|---|---|---|---|
| Table 2 | `tables/tab_round5.tex` | `round5_table` | round5_bootstrap.json | code/run_round5.py, bootstrap_round5.py |
| Table 3 | `tables/tab_live3.tex` | `live3_table` | layer2_live3.json | code/layer2/sciq_live3.py, analyze_live3.py, analyze_live3_posthoc.py |
| Table 4 | `tables/tab_live6.tex` | `live6_tables` | layer2_live6.json, layer2_live6_summary.json | code/layer2/sciq_live6.py, analyze_live6.py |
| Table S1 | `tables/tab_runs.tex` | `runs_table` | code/results/*_runs*.csv | code/run_pilot.py, run_round2.py to run_round5.py |
| Table S2 | written by hand in `supplement.tex` | -- | PLAN.md, summaries | -- |
| Table S3 | `tables/tab_deltaT.tex` | `review_stats` | round4_runs.csv, round4_bootstrap.json | code/run_round4.py, bootstrap_bstar.py |
| Table S4 | `tables/tab_curves.tex` | `curves_table` | round2_runs.csv | code/run_round2.py |
| Table S5 | `tables/tab_loss.tex` | `loss_table` | round2_runs.csv | code/run_round2.py |
| Table S6 | `tables/tab_bstar.tex` | `main` | round4_bootstrap.json | code/bootstrap_bstar.py |
| Table S7 | `tables/tab_corrob.tex` | `corrob_table` | round3_runs_h4b.csv | code/run_round3.py h4b |
| Table S8 | `tables/tab_floor.tex` | `floor_table` | round3_summary.json | code/run_round3.py h4c, summarize |
| Table S9 | `tables/tab_window.tex` | `review_stats` | SciQ items, harness retrieval | none (recomputed) |
| Table S10 | `tables/tab_perq.tex` | `perq_table` | results/layer2_full.json | code/layer2/sciq_full.py |
| Table S11 | `tables/tab_gate.tex` | `gate_table` | layer2_gate.json, layer2_full.json | code/layer2/sciq_gate.py, analyze_gate.py |
| Table S12 | `tables/tab_ablation.tex` | `review3_tables` | ablation_noise_summary.json | code/run_ablation_noise.py, analyze_ablation_noise.py |
| Table S13 | `tables/tab_perrun.tex` | `review3_tables` | ablation_noise_summary.json | code/run_ablation_noise.py, analyze_ablation_noise.py |
| Table S14 | `tables/tab_salience.tex` | `review4_macros` | ablation_salience_summary.json | code/run_ablation_salience.py |
| Table S15 | written by hand in `supplement.tex` | -- | -- | -- |
| Table S16 | `tables/tab_time.tex` | `time_table` | round2_runs.csv | code/run_round2.py |
| Table S17 | `tables/tab_decay6.tex` | `kbs_macros` | check_gate_decay_summary.json | code/run_check_gate_decay.py |
| Table S18 | `tables/tab_live.tex` | `live_table` | layer2_full.json | code/layer2/sciq_full.py |
| Table S19 | `tables/tab_gap.tex` | `posthoc2_table` | layer2_live_posthoc2.json, layer2_live5_summary.json | code/layer2/analyze_live_posthoc2.py, analyze_live5.py |
| Table S20 | `tables/tab_counter.tex` | `kbs_macros` | layer2_live_posthoc6.json | code/layer2/analyze_live_posthoc6.py |
| Table S21 | `tables/tab_net.tex` | `kbs_macros` | layer2_live_posthoc6.json | code/layer2/analyze_live_posthoc6.py |
| Table S22 | `tables/tab_gateprice.tex` | `kbs_macros` | round5_runs.csv | code/run_round5.py |
| Table S23 | `tables/tab_corrobprice.tex` | `kbs_macros` | round3_summary.json | code/run_round3.py summarize |
| Table S24 | written by hand in `supplement.tex` | -- | macros_live6.tex | -- |
| Table S25 | `tables/tab_gate2.tex` | `gate2_table` | layer2_gate2.json | code/layer2/sciq_gate2.py, analyze_gate2.py |
| Table S26 | `tables/tab_live4.tex` | `live4_table` | layer2_live4.json | code/layer2/sciq_live4.py, analyze_live4.py |
| Table S27 | `tables/tab_replay6.tex` | `replay6_table` | layer2_replay6.json | scripts/replay_live6.py |
| Table S28 | `tables/tab_threshold.tex` | `posthoc6b_tables` | layer2_posthoc6b.json | scripts/posthoc_live6.py |
| Table S29 | `tables/tab_memory.tex` | `posthoc6b_tables` | layer2_posthoc6b.json | scripts/posthoc_live6.py |

Figures 1 and 2 of the paper: `code/fig9_round5.py`, `code/fig10_live_loop.py`. Supplement figures: `figures/`, from the layer-1 scripts in `code/`.
String-match replay of set L8 (Table S27): `python scripts/replay_live6.py`, no model calls, about two minutes.
Post-hoc analyses of set L8 and of memory policies (Tables S28, S29): `python scripts/posthoc_live6.py`, no model calls.
