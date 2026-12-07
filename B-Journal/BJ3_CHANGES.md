# BJ3_CHANGES — runda BJ3 (praca B → Computers & Security)

Data: 2026-12-07. Stan wyjściowy: `03ecc22`; część pracy rundy wylądowała w commitach
przyrostowych `BJ2-*` (`de53f13`, `df61d0c`, `8c9581e`) wykonywanych równolegle w tym
samym drzewie; reszta — w commitach `BJ3-*` na nich. Wszystkie liczby z CSV w
`code/results/`; reguła CI: różnica jest twierdzeniem tylko wtedy, gdy 95% CI
sparowanego bootstrapu po seedach (10 000 losowań) nie obejmuje 0; w przeciwnym razie
"no detectable difference".

## 1. M1 — bezpiecznik rytmu i leave-one-out

**Błąd:** `exp_layer_selection.py` w wariantach leave-one-out bez warstwy
niezależnej od czasu wołał `_eval(...)` bez `rhythms=`, a `exp_extended._eval` przy
`rhythm=None` po cichu brał prawdziwy rytm z generatora (`is_consistent`) — warianty
"bez warstwy" liczyły się z rytmem-wyrocznią, stąd ujemne dropy do −0.07 w tekście.

**Naprawa:**
1. `rhythms=` przekazywane we wszystkich wariantach LOO (`exp_layer_selection.py`).
2. Bezpiecznik `oracle: bool = False` + `ValueError` przy `use_temporal=True,
   rhythm=None, oracle=False` w: `exp_extended._eval`, `exp_tc_split.run_config`,
   `exp_layer_by_threat._auc` (jedynaLegalna droga do `is_consistent` to jawne
   `oracle=True`). Test w `scripts/verify.sh` (krok "BJ3/M1 oracle guard").
3. Przeliczenie: 20 seedów (było 5), per-seed + sparowany bootstrap CI 10 000 losowań.

**Wynik (było → jest → źródło):**

| Wielkość | Było (5 seedów, LOO z wyrocznią) | Jest (20 seedów, rytm estymowany) | Źródło |
|---|---|---|---|
| Pełny model (13 warstw) | 0.7951 | 0.7911 | `exp_layer_selection.csv` |
| LOO drop cechy $tc$ | 0.1434 (punkt) | **+0.141 [+0.136, +0.147]** (CI bez 0 — twierdzenie) | `exp_layer_selection_loo_ci.csv` |
| LOO drop OSINT: skills | −0.043 | **+0.031 [+0.028, +0.035]** (CI bez 0) | j.w. |
| LOO: contacts / certificates / routine / platforms / events | −0.06 / −0.060 / −0.060 / −0.057 / −0.065 | +0.009 [+0.007, +0.011] / +0.007 [+0.004, +0.010] / +0.009 [+0.007, +0.011] / +0.013 [+0.010, +0.016] / +0.003 [+0.001, +0.004] (wszystkie CI bez 0) | j.w. |
| LOO: conferences / pretexts / interests / hierarchy / domain / co-activity | −0.068 / −0.066 / −0.068 / −0.068 / −0.068 / −0.066 | −0.002 / +0.002 / −0.000 / −0.000 / −0.000 / −0.002 (wszystkie CI przez 0 — "no detectable difference") | j.w. |

Tekst (Sec. 5.2.3): usunięte "removing any single non-temporal layer never costs AUC"
i "down to −0.07"; przepisane wg powyższych liczb (żadna warstwa nie poprawia modelu;
negatywne dropy 5-seedowe były szumem; pełna tabela LOO z CI w suplemencie S2).

**Eksperymenty B przeliczone pod bezpiecznikiem** (rytm estymowany): żaden nie
"wywrócił się" po naprawie jedynej błędnej ścieżki (LOO layer-selection); wywołanie
`_eval(use_temporal=True, rhythm=None)` bez `oracle=True` rzuca wyjątek (test w
verify.sh). CSV zmienione w rundzie (poza layer-selection): `exp_ablation.csv`
(SEEDS 5→20; patrz M3), `exp_layer_by_threat.csv` (SEEDS 5→20), `exp_content_fusion.csv`
+ `_perseed.csv` (fix `week_axis.sender_idx`; patrz M6), `exp_sensitivity_{offhours,
mimic,N}.csv` + nowy `exp_sensitivity_perseed.csv` (M8), `exp_sweep_pcross.csv`,
`exp_sweep_fab.csv` (SEEDS 5→20), `exp_susceptibility_cf_agg.csv` (+ pary Holma per
grupa, M4), nowy `exp_topology_perseed.csv`, nowe `exp_layer_selection_perseed.csv` /
`exp_layer_selection_loo_ci.csv`, nowy `exp_rhythm_drift{,_agg}.csv` (M7), nowe
`exp_oracle_by_threat.csv` / `exp_oracle_selection.csv` (suplement S1), nowy
`exp_fusion_diag{,_perseed}.csv` (M6), nowy `code/results/ci/bj3_contrasts.csv` (M5/M6).

## 2. M2 — czułość i CI w wynikach głównych

- Tab. 2 (`tab_inv1`): dodane sens.@FPR 1% **wprost** — contacts 0.00 / multiplex
  (bez rytmu) 0.00 / + rytm estymowany 0.01 / wyrocznia 0.04 (było: same AUC+FP bez
  CI) — `exp_multiplex.csv` + `exp_multiplex_perseed.csv` → `ci/exp_multiplex_ci.csv`.
- Tab. 4 (`tab_fabrication`), Tab. 5 (`tab_topo`), Tab. 8 (`tab_content`): AUC z 95% CI
  (per-seed bootstrap). źródło: `exp_multiplex_perseed.csv`, `exp_topology_perseed.csv`,
  `exp_content_fusion_perseed.csv`.
- Sec. 4 ("Events and splits"): dodana reguła CI ("Difference rule: ... only when the
  95% CI of the paired bootstrap difference over seeds excludes zero; otherwise we
  write 'no detectable difference'") — naprawia wiszące odwołanie Sec. 5.4 → "CI rule
  of Sec. 4".

## 3. M3 — jedna liczba na konfigurację

Przyczyna rozjazdu: różna liczba seedów (tc_ablation 20 vs exp_ablation/layer_selection
5) oraz inny zestaw warstw (layer_selection: 13 warstw z hierarchią/domeną/
współaktywnością). Naprawa: `SEEDS = range(20)` w `exp_extended` (ablacja Fig. 2 ==
Tab. 3 co do liczby); liczby z jednego źródła:

| Konfiguracja | Było (tc_abl / ablation / layer_sel) | Jest (jedno źródło) | Źródło |
|---|---|---|---|
| Multipleks bez rytmu | 0.6495 / 0.6565 / — | **0.6495** (Tab. 3 = Fig. 2) | `exp_tc_ablation.csv`, `exp_ablation.csv` |
| Pełny model (9 warstw) | 0.7936 / 0.7986 / — | **0.7936** | j.w. |
| Pełny model (13 warstw, selekcja) | — / — / 0.7951 | **0.7911** — podpis/tekst mówią, że to rozszerzony zestaw (hierarchia+domena+współaktywność) | `exp_layer_selection.csv` |

## 4. M4 — podatność (Tab. 7, Sec. 5.4)

- `susc_cf_agg.py`: dodane porównania par przy progu per-grupa z korektą Holma
  (6 par, sparowany bootstrap). Wynik CSV: **żadna para nie przeżywa** (najniższe
  p_Holm = 1.0) → zdanie "no pair survives the same Holm procedure" zostaje, teraz
  potwierdzone CSV (`exp_susceptibility_cf_agg.csv`, wiersze `HOLM:*|lateral_per_group`).
- Usunięte zdanie o "earlier single-split version ... 0.21 ... honest reading"
  (recenzent tamtej wersji nie zna) → zastąpione zdaniem metodyczznym: kwantyl na
  małej próbie benign jest niestabilny, dlatego cross-fitting + budżet w wartości
  oczekiwanej.
- Tab. 7: `\scriptsize` → `\footnotesize` (jak pozostałe tabele; też
  `tab:enronsplit`).

## 5. M5 — ile dodaje OSINT (Sec. 5.2.2 + Dyskusja)

Z `exp_osint_shuffle.csv` (+ `_perseed.csv`) i `ci/bj3_contrasts.csv`:

| Kontrast (sparowany bootstrap CI) | Wartość | Źródło |
|---|---|---|
| pełny 0.794 [0.789, 0.798] vs OSINT-shuffle 0.739 [0.733, 0.745] | **różnica +0.054 [+0.050, +0.059]** (CI bez 0 — twierdzenie) | `ci/bj3_contrasts.csv` |
| pełny vs bez OSINT (0.743 [0.738, 0.748]) | **+0.051 [+0.047, +0.055]** (CI bez 0) | j.w. |
| OSINT-shuffle vs bez OSINT | **−0.004 [−0.006, −0.002]** (CI bez 0: permutowane krawędzie dodają trochę więcej szumu niż ich brak) | j.w. |

Sec. 5.2.2 dopisane powyższe liczby; Dyskusja ("about 0.05") odsyła do Sec. 5.2.2 z tą
samą liczbą + CI.

## 6. M6 — fuzja z treścią (Sec. 5.5, Tab. 8)

- **Przyczyna niskiego multipleksu w fuzji (0.645 < 0.74) była BŁĘDEM, nie własnością
  danych:** `week_axis.week_rhythm` ignorował `sender_idx` i liczył rytm po polu
  [0] wiersza fuzji — czyli po TEKŚCIE (nadawca jest na [2]) → cecha rytmu w fuzji
  była w 100% NaN. Fix (`sender_idx`) + przeliczenie.
- Tab. 8 (było → jest, `exp_content_fusion.csv`):
  - tell-tale: 0.997 / 0.644 / 0.997 → **0.997 [0.996, 0.998] / 0.792 [0.786, 0.799] / 0.997 [0.996, 0.998]**;
  - mimikra: 0.496 / 0.644 / 0.651 → **0.496 [0.488, 0.504] / 0.792 [0.786, 0.799] / 0.765 [0.757, 0.773]**.
- Różnica fuzja − multipleks (mimikra): **−0.028 [−0.033, −0.022]** (CI bez 0 — fuzja
  jest PONIŻEJ multipleksu; "slightly above" usunięte). Fuzja vs treć (tell):
  +0.001 [+0.000, +0.001] — praktycznie równo. Źródło: `ci/bj3_contrasts.csv`.
- Diagnoza (`exp_fusion_diag.csv`, 20 seedów): na zdarzeniach fuzji konfiguracje
  ablacyjne czytają jak w Tab. 3 — contacts+rytm **0.745 [0.738, 0.752]**, pełny
  multipleks+rytm **0.792 [0.786, 0.799]** → cała wcześniejsza różnica to bug
  estymatora; różnice projektu (16 vs 24 zdarzeń/ofiarę, brak hierarchii/domeny/
  współaktywności, brak cechy pokrycia) nie dają wykrywalnej różnicy.
- Mieszanki zdarzeń podane wprost w Sec. 5.5: fuzja = mix ablacji (40/30/30, oba
  kanały ataku) na 150 ofiarach z tekstami benign, 16 zdarzeń/ofiarę (2400 zdarzeń);
  porównanie GNN vs LightGBM (0.72 vs 0.78) = ten sam mix na 24 zdarzeniach/ofiarę,
  5 seedów, split po ofiarach (`exp_gnn_consistency.csv`).

## 7. M7 — dryf rytmu (ograniczenie stacjonarności)

Pokrętło bez przebudowy generatora (`exp_rhythm_drift.py`): w tygodniu eval każdy
nadawca z p ∈ {0, 0.25, 0.5} przesuwa aktywne kubełki o d ∈ {1, 2}; rytm estymowany
tylko z 2 tygodni historii (pre-drift). 20 seedów, CI:

| p | d | sam rytm | pełny model | Źródło |
|---|---|---|---|---|
| 0 | — | 0.713 [0.708, 0.718] | 0.794 [0.789, 0.798] | `exp_rhythm_drift_agg.csv` |
| 0.25 | 1 / 2 | 0.654 / 0.658 | 0.748 / 0.751 | j.w. |
| 0.50 | 1 / 2 | 0.597 / 0.603 | 0.708 / 0.710 | j.w. |

Suplement S3 + jedno zdanie w Ograniczeniach (degradacja łagodna; rzeczywisty
odpowiednik = podział czasowy Enron).

## 8. M8 — szum i N (suplement)

Per-seed dump (`exp_sensitivity_perseed.csv`) + tabele w suplemencie S4 (AUC i
czułość z 95% CI, off-hours 0–0.40 oraz N ∈ {40, 80, 120, 150}); odwołanie w tekście
(Sec. 5.2.4 → "supplement, Sec. S4"). Naprawiony błąd kluczowania w
`gen_supp_tables.py` (wiersze `nan` w supp_noise/supp_n — wiersze bazowe i N=150
wpadały do jednego worka).

## 9. M9 — wyjaśnienie skoków BJ1 (0.59 → 0.71, 0.70 → 0.79)

Stary estymator liczył "historię" nadawcy ze strumienia OCENIWANEGO korpusu w
porządku slotów (zdarzenia wcześniejsze w porządku slotów, w tym ataki); dla
wczesnych slotów bit dostawał systematyczne fałszywe zera, ~4% NaN. Nowy (oś
3-tygodniowa) daje KAŻDEMU nadawcy dedykowaną historię benign: **12 zdarzeń**
(2 tygodnie × 6, deterministycznie; średnio 6.8 różnych slotu tygodnia przy 6
aktywnych oracle), bit ostry, 0% NaN — stąd in_rhythm 0.59 → 0.71 i pełny model
0.70 → 0.79 (`exp_tc_ablation.csv`: 0.7132 [0.7079, 0.7181] / 0.7936 [0.7893,
0.7979]). Szczegóły w BJ1_CHANGES.md §6.

## 10. Część R (redakcja C&S)

- **R1**: akapit "LLM disclosure" w Sec. 5.1 (co generował model: persony wg
  schematu C1–C8 i oba korpusy, temperature-0; co deterministyczne: graf/organigram,
  event streams, progi) + zdanie w deklaracji AI + zdanie w liście przewodnim.
  TODO-AUTOR: potwierdzenie dokładnego modelu i wersji.
- **R2**: abstrakt — mieszanki rozdzielone (0.51 shuffle, 100%→0%, sens 0.01 = mix
  domyślny Tab. 2; 0.57 vs 0.79 = mix ablacji), czułość@FPR 1% dodana; **244 słowa**
  (limit 250 ✓); `abstract_plain.txt` zsynchronizowany (czysty plain-text).
- **R3**: highlight 4 zastąpiony: "Full-history rhythm inflates Enron sensitivity to
  0.73; a temporal split gives 0.00." (84 znaki); pozostałe sprawdzone pod kątem
  liczb po M1–M6; 5 punktów, 73–84 znaków ✓.
- **R4**: l. 791 → porównanie AUC ("the rhythm bit alone reaches AUC 0.71 vs 0.79 for
  the full model"); l. 408 → odwołanie do Sec. 5.2.2 (OSINT-shuffle); l. 328 →
  "multiplex$+$rhythm detector" w estymatorze podatności; nagłówek Tab. 4 →
  "multiplex (no rhythm)".
- **R5**: Fig. 1 — etykiety firm promieniście na zewnątrz pierścienia (koniec
  kolizji Lex Harbor/Ironclad/Zephyr/Arcadia), pełna legenda (też strzałki
  przypadków), etykieta przy czerwonej krawędzi, czcionki ≥7 pt w szerokości łamu
  (figsize 7.0×6.3 → skala 0.92); Fig. 2 i Fig. 4 tytuły bez tez ("Layer ablation
  (real OSINT categories)", "AUC" / "Sensitivity@FPR=1%"); Fig. 3 oś "AUC" (nie
  "leave-one-out"); notka o 20 krawędziach domeny przeniesiona do przypisu tabeli
  Tab. 1; `\scriptsize` → `\footnotesize` (Tab. enronsplit, Tab. 7); wektorowe
  `Figure_1..4.pdf` w paczce zgłoszeniowej.
- **R6**: companion A — tytuł "Lateral Phishing as a Violation of the Organizational
  Communication Graph: Cascade Dynamics and Leak-Aware Evaluation", note "Manuscript
  under review"; Halevi — note usunięty (jest DOI; koniec "sSRN"); FBI — note
  "Accessed 6 December 2026"; Cidon 2019 i Ho 2017 — URL USENIX; Enron — autor
  "Cohen, W.W."; `warpechowski2026zenodoB` — bez komentarzy % wewnątrz wpisu,
  `note = {DOI to be assigned}` (TODO-AUTOR: rezerwacja DOI); `@dataset` → `@misc`
  z "[dataset]" w tytule (styl CAS nie zna @dataset). Weryfikacja: 114 sprawdzeń OK
  przez Crossref/arXiv (`B-Journal/verify_bib_report.md`); poprawione lata wydruku:
  wu2020who 2020→2022, liu2021anomaly 2021→2022, ma2021comprehensive 2021→2023,
  bountakas2022helphed 2022→2023, weng2024rtapt 2024→2025, dube2024building
  2024→2025; zhang2018link → eprint arXiv.
- **R7**: Vitae — przewodnik C&S (snapshot 2021-11, archive.org; bieżący przewodnik
  403 z tego środowiska) wymaga "Biographical Sketch for each author (50-100
  words)": sekcja Vitae dodana w main.tex. TODO-AUTOR: zdjęcia, potwierdzenie w
  AKTUALNYM przewodniku, akceptacja treści biogramów.
- **R8**: list przewodni `cover_letter.md` (zastąpił draft .txt): tytuł A, nazwiska
  plain-text, zdanie o personach z modelu językowego, ujawnienie companion
  manuscript, "not under consideration elsewhere" + TODO-AUTOR: decyzja o wersji
  warsztatowej.

## 11. Build, kontrole, paczka

- Build: `B-Journal/main.pdf` + `B-Journal/supplementary.pdf` przebudowane
  (tectonic; pełny pdflatex+bibtex po instalacji MiKTeX — patrz §12), pdftotext:
  **0** trafień "??", "oindent|extbf|extit|ewline", "exp_", "R8", "sSRN".
- Odsyłacze "Sec. X" sprawdzona po treści (5.2.2 = OSINT-shuffle/slices, S4 = szum/N).
- Paczka `B-Journal/submission/` przebudowana (make_submission.sh): źródła bez
  komentarzy, klasa CAS, `Figure_1..4.pdf`, highlights, abstract_plain, list
  przewodni, main.pdf, supplementary.pdf.
- `scripts/verify.sh`: dodane build B-Journal pdflatex+bibtex (main+supp; 0 błędów
  bibtex, 0 niezdefiniowanych odwołań/cytowań), test bezpiecznika M1, kontrola
  highlights ≤ 85 znaków.

## 12. Liczby i TODO-AUTOR

- Słowa tekstu głównego: ~6900 (`wc_body.py`); abstrakt: **244/250**; highlights:
  5 × 73–84/85 znaków.
- TODO-AUTOR (decyzje autora, niepodjęte w tej rundzie):
  1. Potwierdzenie modelu i wersji LLM person/korpusów (Sec. 5.1, list, deklaracja AI).
  2. Rezerwacja DOI Zenodo dla paczki B (`warpechowski2026zenodoB`, bib + Data availability).
  3. Vitae: zdjęcia autorów, potwierdzenie wymagania w aktualnym przewodniku C&S,
     akceptacja biogramów.
  4. Decyzja o synchronizacji lat wydruku w bibliografii A-Journal (wu2020who itd.
     — w A zostały lata online/early-access; patrz verify_bib_report.md).
  5. List przewodni: adresat/data; decyzja o wersji warsztatowej (dual submission).
