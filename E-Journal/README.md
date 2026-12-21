> **Uwaga (19.12.2026):** wersja konferencyjna (katalog `E-Conference/`, IEEEtran) została usunięta.
> Artykuł jest teraz w `main.tex` (Elsevier CAS, Information Sciences); tabele generuje `make_tables.py`
> z `code/results/` i `results/`. Kod, wyniki i prerejestracja (`PLAN.md`) zostały przeniesione tutaj
> bez zmian; opis poniżej dotyczy stanu wersji konferencyjnej.

# E-Conference — Iterate, Test, Poison

Praca E: konwergencja pętli RAG z pamięcią pod zatruciem pamięci.
Linia: D (twierdzenie iterate–test [23] + protokół biasu) × C (PoisonedRAG, bramki, stack GraphRAG).

## Stan (2026-11-27, po rundzie 4 + analizie bootstrap)

**Warstwa 1 ZAMKNIĘTA** — 10 wpisów prerejestracji, 10 095 runów, 8 wykresów, pełne wyniki H1–H6:

| Runda | Zakres | Kluczowy wynik |
|---|---|---|
| 1 (pilot) | H1, H2 | twierdzenie przenosi się; próg b\*≈Δ |
| 2 | H2 pełne, H3, H4a | próg potwierdzony (0.90/1.01/1.29Δ); lepkość pamięci append-only; evidence gate obniża b\* |
| 3 | H4b, H4c | corroboration: blokada 0/15 przy k<m, koszt 1→m, próg niezmienny, darmowa; floor nie naprawia bramki |
| 4 + bootstrap | H5, H6, CI | r(Δ/σ, b\*/σ)=0.994; prawo rozmycia (undershoot przy ρ=0.5 → overshoot przy ρ≥2, istotne z CI); bramka istotnie obniża próg tylko przy ρ≥3; mechanizm: przyspieszona rezolucja top-2 służy atakującemu przy zbiasowanym liderze |
| 5 | H7, H8 | b\*/Δ w [0.7, 1.4] w 32/36 komórek; nachylenie b\* względem Δ = 1.04 przy stałym σ (PLAN.md Wpis 12a) |
| LIVE z bramką | H9a–c | bramka liczona przez sędziego (M = 2): 1/1 440 fixation, trzy „czasopisma” liczone jako jedno źródło (H9b tak, H9a nie), ale abstynencja 48/48 na czystych pytaniach (H9c nie) — bramka nieselektywna w korpusie jednoźródłowym (Wpis 13a, `tab:gate`) |

**Artykuł:** `main.tex` — **pełny draft** (4 strony IEEE conf): abstrakt, intro z 5 wkładami, tabela mapowania twierdzenia, protokół, 3 sekcje wyników, discussion (3 implikacje), limitations, repro. Kompiluje się (`tectonic main.tex`). Figury w `figures/`.

**Figury wplecione w tekst** (fig4 timing, fig5 corroboration, fig6 pre-flight z CI, fig7 stabilization, fig8 LIVE dose-response — 6 stron). **Warstwa 2 FULL RUN wykonany** (48 pytań SciQ × dawki {1,2,3} kopii trucizny × 5 seedów = 720 runów poison, GLM-5.2, T=30; PLAN.md Wpisy 11a–11e, `results/layer2_full.json`, fig8): clean 48/50; fixation 0.25→0.53→0.66 (monotonne); fixacje wczesne i trwałe (mediana takeover 29/30); **falsyfikacja predykcji Δ z warstwy 1 — r(Δ,fix@3)=+0.34 (przewidywano ujemną)**: belief-gap nie chroni przed repetition-attack. **Sekcja LIVE w main.tex** (sec:live + abstract + intro finding 6 + discussion/limitations/conclusion przeformułowane; prawo progu = kanalowo-warunkowe).

**Pozostałe do zrobienia:** sekcja wyników LIVE w main.tex (fig8 + tabelka + falsyfikacja Δ-predykcji); ewent. run kontrolny trucizny źródłowanej; polerka językowa EN; dobór venue (SaTML / AISec / NDSS-WS).

## Struktura

| Ścieżka | Zawartość |
|---|---|
| `PLAN.md` | Plan badawczy + **prerejestracja** (wpisy 1–10: zamrożone konfiguracje PRZED runami, wyniki PO, odnotowane deviacje) |
| `main.tex`, `bibliography.bib`, `IEEEtran.cls` | Artykuł (IEEE conf) |
| `figures/` | Wykresy do artykułu (fig3–fig7) |
| `code/e_loop/` | Pakiet symulacji warstwy 1: `landscape.py`, `loop.py`, `attack.py`, `gates.py`, `metrics.py`, `experiment.py` (runda 1), `round2.py`, `round3.py`, `round4.py` |
| `code/run_pilot.py` … `run_round4.py`, `bootstrap_bstar.py`, `fig5_h4b.py` | Runnery + analiza + figury |
| `code/test_basic.py` | Testy sanity (`python test_basic.py`) |
| `code/results/` | Wszystkie CSV per-run + summary JSON + wykresy (fig1–fig7, fig6 w wersji z CI) |

## Reprodukcja

```
python code/test_basic.py          # sanity
python code/run_pilot.py           # runda 1 (300 runów)
python code/run_round2.py          # runda 2 (3240)
python code/run_round3.py h4b      # runda 3, część 1 (2835)
python code/run_round3.py h4c      # runda 3, część 2 (1620)
python code/run_round3.py summarize
python code/run_round4.py          # runda 4 (2100)
python code/bootstrap_bstar.py     # CI + fig6 z CI (bez nowych runów)
tectonic main.tex                  # artykuł
```
