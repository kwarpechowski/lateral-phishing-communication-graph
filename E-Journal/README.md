# E-Journal — Iterate, Test, Poison

Praca E: zbieżność pętli RAG z pamięcią pod zatruciem pamięci.
Linia: D (twierdzenie iterate–test + protokół biasu) × C (PoisonedRAG, bramki, stack GraphRAG).
Cel: **Information Sciences** (szablon Elsevier CAS), zapas: Knowledge-Based Systems.
Wersja konferencyjna (`E-Conference/`, IEEEtran) usunięta 19.12.2026.

## Stan (21.12.2026)

Artykuł: `main.tex`, ok. 19 stron, kompiluje się (`tectonic main.tex`). Wszystkie liczby w tekście
pochodzą z tabel i makr generowanych przez `make_tables.py` z plików wyników.

| Runda | Hipotezy | Runy | Kluczowy wynik |
|---|---|---|---|
| 1 (pilot) | H1, H2 | 300 | twierdzenie przenosi się; próg b\*≈Δ |
| 2 | H2, H3, H4a | 3 240 | próg 0.90/1.01/1.29Δ; lepkość pamięci append-only; evidence gate obniża b\* |
| 3 | H4b, H4c | 4 455 | korroboracja: koszt 1→m, próg niezmienny, darmowa |
| 4 + bootstrap | H5, H6 | 2 100 | prawo rozmycia (undershoot przy ρ=0.5 → overshoot przy ρ≥2); evidence gate obniża próg przy ρ≥3 |
| 5 | H7, H8 | 17 850 | b\*/Δ w [0.7, 1.4] w 32/36 komórek; nachylenie b\* względem Δ = 1.04 przy stałym σ (Wpis 12a) |
| LIVE (GLM-5.2, SciQ) | dawka, kontrola | 1 490 | fixation 0.25/0.53/0.66 (czasopisma), 0.35/0.67/0.79 (podręcznik); luka Δ nie chroni (Wpisy 11a–11f) |
| LIVE z bramką, run 1 | H9a–c | 1 488 | licznik nie dał się oszukać nazwami czasopism, ale bramka nieselektywna: abstynencja 48/48 na czystych (Wpis 13a, `tab:gate`) |
| LIVE z bramką, run 2 | H10a–d | 2 976 | **w toku** — korpus redundantny R + parafrazowana trucizna T3 (Wpis 14, `INSTRUKCJA_RUN_BRAMKA2.md`) |

Warstwa 1 łącznie: 27 945 runów. Prerejestracja: `PLAN.md` (wewnętrzna, w repozytorium).
Recenzja wewnętrzna i stan poprawek: `REVIEW_E.md`. List przewodni (szkic): `COVER_LETTER.md`.

**Do zgłoszenia zostaje:** wyniki runu 2 w tekście (Wpis 14a); TODO-AUTOR w `main.tex` (e-mail/ORCID
D. Kleczyńskiego, CRediT, deklaracja AI, DOI Zenodo, przegląd Propozycji 1 przez P. Kurasia);
rysunki fig4/6/7/8 w rozdzielczości ≥ 300 dpi lub wektorowo (`REVIEW_E.md`, sekcja z 21.12).

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `PLAN.md` | plan badawczy i prerejestracja (Wpisy 1–14: konfiguracje zamrożone przed runami, wyniki po) |
| `main.tex`, `bibliography.bib`, `cas-*.cls/sty/bst` | artykuł (Elsevier CAS) |
| `make_tables.py`, `tables/` | generator tabel i makr LaTeX z plików wyników |
| `figures/` | rysunki do artykułu (fig4–fig9) |
| `code/e_loop/` | symulacja warstwy 1 (krajobraz, pętla, atak, bramki, metryki, rundy 2–5) |
| `code/run_*.py`, `bootstrap_*.py`, `fig*.py` | runnery, bootstrap, rysunki warstwy 1 |
| `code/results/` | wyniki per-run warstwy 1 (CSV, JSON) |
| `code/layer2/` | warstwa LIVE: harness, `sciq_full.py` (dawka), `sciq_gate.py` / `sciq_gate2.py` (bramka), `analyze_gate*.py` |
| `results/` | wyniki warstwy LIVE (`layer2_full.json`, `layer2_gate*.json`) |

## Reprodukcja

```
python code/test_basic.py          # sanity
python code/run_pilot.py           # runda 1
python code/run_round2.py          # runda 2
python code/run_round3.py h4b && python code/run_round3.py h4c && python code/run_round3.py summarize
python code/run_round4.py && python code/bootstrap_bstar.py
python code/run_round5.py && python code/bootstrap_round5.py
python make_tables.py              # tabele i makra
tectonic main.tex                  # artykuł
```

Warstwa LIVE wymaga dostępu do API (instrukcje: `INSTRUKCJA_RUN_BRAMKA.md`, `INSTRUKCJA_RUN_BRAMKA2.md`).
