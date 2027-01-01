# E-Journal — Validating a knowledge store that writes to itself

Praca E: zbieżność pętli RAG z pamięcią pod zatruciem pamięci.
Linia: D (twierdzenie iterate–test + protokół biasu) × C (PoisonedRAG, bramki, stack GraphRAG).
Cel: **Knowledge-Based Systems** (od 22.12.2026; szablon Elsevier CAS). Wcześniej: Information Sciences.
Wersja konferencyjna (`E-Conference/`, IEEEtran) usunięta 19.12.2026.

## Stan (01.01.2027)

Artykuł: `main.tex`, 13 stron (21 z podwójną interlinią, razem ze stroną highlights) plus suplement (`supplement.tex`, 13 stron), kompiluje się (`tectonic main.tex`). Wszystkie liczby w tekście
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
| `supplement.tex` | suplement: algorytm S1, tabele S1–S24, rysunki S1–S5 (numery S są wpisane w `main.tex` jako tekst) |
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
python make_tables.py              # tabele i makra
tectonic main.tex                  # artykuł
tectonic supplement.tex            # suplement
```

Warstwa LIVE wymaga dostępu do API (instrukcje: `INSTRUKCJA_RUN_BRAMKA.md`, `INSTRUKCJA_RUN_BRAMKA2.md`, `INSTRUKCJA_RUN_LIVE3.md`).
