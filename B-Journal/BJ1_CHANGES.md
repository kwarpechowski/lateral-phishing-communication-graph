# BJ1_CHANGES — runda BJ1 (praca B → Computers & Security)

Data: 2026-12-06. Źródła liczb: wyłącznie CSV w `code/results/` (20 seedów, oś 3-tygodniowa
`experiments/week_axis.py`; rytm estymowany wyłącznie z tygodni 0–1, eval na tygodniu 2,
estymator `rhythm_est.estimated_rhythm` jak w A, week_length=20; NaN bez historii).

## 1. Wynik M1 — PRZELICZONO (nie wariant zastępczy)

Generator rozszerzony na trzy tygodnie bez przebudowy: tydzień 0–1 = historia benign rytmu
(6 zdarzeń/twin/tydzień, 15% off-rhythm, konwencja jak mail benign), tydzień 2 = zdarzenia
klasyfikowane (kubełki absolutne). Estymator rytmu: `rhythm_est.estimated_rhythm` z pracy A
(prior-weeks, label-blind; test permutacji etykiet PASS 20/20). „Transductive upper bound"
znika z tekstu głównego; rytm-oracle zostaje tylko jako wiersze kontrolne (inv1, suplement).
Zmienione skrypty: `exp_multiplex, exp_extended, exp_tc_ablation, exp_tc_split,
exp_layer_selection, exp_layer_by_threat, exp_osint_shuffle, exp_susceptibility,
exp_sensitivity, exp_consistency, exp_content_fusion, exp_gnn_consistency` (+ nowy
`week_axis.py`). Pełny przebieg: `code/bj1_run.log` (12/12 DONE po naprawach, 20 seedów).
`exp_topology_correlation` — bez rytmu (eksperyment statyczny) → bez zmian.

### Tabela przed/po (było → jest → źródło)

| Miejsce w papierze | Było (transdukcyjnie) | Jest (3 tygodnie) | Źródło |
|---|---|---|---|
| Abstrakt: siatka inv1 (contacts/mux/est/oracle) | 0.70/0.88/0.90/0.95 | bez zmian (0.697/0.875/0.895/0.954) | `exp_multiplex.csv` `default` |
| Abstrakt: ablation mix (full vs contacts) | 0.70 vs 0.57 | **0.79 vs 0.57** (rytm decyduje) | `exp_tc_ablation.csv` |
| FP nowych nadawców (contacts→multiplex) | 100% → 0% | bez zmian | `exp_multiplex.csv` `fp_newsender_*` |
| Shuffle control (mix inv1) | 0.51 (chance) | 0.51 (bez zmian) | `exp_multiplex.csv` `shuf_auc` |
| in_rhythm sam | 0.59 [0.58–0.60] | **0.71 [0.71–0.72]** | `exp_tc_ablation.csv` |
| known_sender sam | 0.57 [0.57–0.58] | 0.57 [0.57–0.58] | `exp_tc_ablation.csv` |
| oba bity razem | 0.62 | **0.74** | `exp_tc_ablation.csv` |
| multiplex bez tc | 0.65 | 0.65 | `exp_tc_ablation.csv` |
| pełny (multiplex+rytm) | 0.70 [0.70–0.71] | **0.79 [0.79–0.80]** | `exp_tc_ablation.csv` |
| Kontrola tasowania OSINT: full/osint-shuf/all-shuf/no-osint | 0.70/0.62/0.58/0.62 | **0.79/0.74/0.71/0.74** | `exp_osint_shuffle.csv` |
| Przekroje: known / in-rhythm / new-sender (mux vs contact+rytm) | 0.79≈0.79 / 0.58→0.64 / 0.81→0.90 | **0.70≈0.71 / 0.58→0.65 / 0.72→0.86** (sens@1% 0.02→0.05) | `exp_tc_split.csv` |
| Forward selection (pierwsza wybrana; pełny; LOO drop temp.) | temporal 0.63; 0.70; 0.05 | **temporal 0.74; 0.80; 0.14** (LOO pozostałych ≤ 0, do −0.07) | `exp_layer_selection.csv` |
| Kumulatywna ablacja (fig): contacts→static→+temporal | 0.57→0.65→0.70 | **0.57→0.66→0.80** | `exp_ablation.csv` |
| By threat: nowi (OSINT/czas); przejęcia (rytm/static) | 0.77/0.51; 0.64/0.50 (oracle 0.87) | **0.77/0.50; 0.77/0.50** (oracle → suplement) | `exp_layer_by_threat.csv` |
| Noise sweep: contacts+rytm (off-hours 0→40%) | 0.83–0.90 | **0.66–0.80** (static 0.65 płasko) | `exp_sensitivity_offhours.csv` |
| N-sweep (40..150): full vs contact vs static | full prowadzi | bez zmian jakościowo (full 0.79 > contact 0.75 > static 0.65) | `exp_sensitivity_N.csv` |
| Spójność: LR consist vs concat; GB consist vs concat | 0.86 vs 0.84; 0.86 vs 0.86 (oracle) | **0.80 vs 0.76** (CI diff [0.03,0.04] — twierdzenie zostaje); **GB: no detectable difference** (CI [−0.00,0.01]) | `exp_consistency.csv` + `_perseed` |
| Fuzja treści (tell/mimicry: content/mux/fusion) | oracle rytm | **0.997/0.644/0.997; 0.496/0.644/0.651** (est rytm) | `exp_content_fusion.csv` |
| Kontrola GNN vs LightGBM | 0.78 vs 0.86 (oracle) | **0.72 vs 0.78** (est rytm, victim split) | `exp_gnn_consistency.csv` |
| Krzywa fałszerza (fab %: mux/contacts) | 0.88→0.69@50% | bez zmian jakościowo (0.875→0.691@50%; contact 0.684) | `exp_multiplex.csv` `fab*` |

Enron (rytm-leak 0.73→0.00, multiplex 0.14) — bez zmian: eval Enron był już przyczynowy
(podział czasowy), poza zakresem M1.

## 2. Wynik M2 (podatność, Tab. susc) — z CI

- **Wiersze z filtrem kanału** (zamiast seniority bez filtra): lateral
  (compromised) sens.@1% = 0.08 [0.07–0.09] → Susc 0.92; cold BEC = 0.000 → Susc 1.00.
  (`exp_susceptibility.csv` `channel:*`; CI z per-seed, `results/ci/`).
- **Naprawa progu grupowego**: poprzednia maska kalibracji (cała maska grupy, w tym kanał
  ataku) nie miała zdarzeń benign → próg = globalny (identyczne wartości). Poprawka
  (`exp_susceptibility.py`): populacja kalibracji = benign o seniority ofiary.
  Po naprawie próg grupowy **zmienia obraz**: executive recall 0.03→0.21 [CI diff
  0.11–0.24], senior 0.04→0.11 [0.02–0.12]; mid/junior bez zmian (CI zawiera 0).
  Zdanie „changes the sensitivities by at most 0.03 and no ordering" — **przepisane
  zgodnie z wynikiem** (senior groups były threshold-starved).
- **Kolejność grup wg reguły CI** (sparowany bootstrap po seedach, lateral):
  executive vs mid [−0.06,−0.01] i executive vs junior [−0.05,−0.01] — NIE zawierają 0
  (executive bardziej narażony); pozostałe pary — „no detectable difference".
  Tabela zostaje w tekście (są różnice z oparciem w CI); claims tylko zgodnie z CI.

## 3. Redakcja i wymogi C&S

- **R1**: usunięte nazwy plików i etykiety robocze z tekstu (`exp_*.csv`, „R8 protocol",
  `in_rhythm`, `known_sender`); protokół opisany słowami w Metodach; mapa plik→tabela
  w `code/README.md`. Kontrola pdftotext: 0 trafień.
- **R2**: Sec. 5.2 rozbity na podsekcje (headline grid; slices/temporal split; layer
  ablation and selection; controls: topology/threat/noise/falsifier); liczby ablacji
  zebrane w jednej tabeli (`tab:ablation`: konfiguracja, AUC [CI], sens.@1%).
- **R3**: naprawione zdanie po równaniu (1); akapit o roli C po zdaniu o tc.
- **R4**: fig. 1 (case study) zregenerowany (`analysis/plot_org_case.py`): bez tytułu
  wewnątrz grafiki, firmy 9 pt bold, legenda 8.5 pt; fig. 2 (ablation): tytuł-usunięty
  (teza tylko w podpisie), podpisy osi 9–10 pt; fig. 3 (by threat): fonty podbite.
  Wszystkie wektorowe PDF; paczka `Figure_N.pdf` w `make_submission.sh B-Journal`.
- **R5**: słowa tekstu ≈ **6134** (`wc_body.py`; texcount niedostępny) — mieści się w
  5000–10000.
- **R6**: abstrakt **229** słów (≤250) + `abstract_plain.txt`; highlights 5 × (73–84 zn.)
  ≤85 ✓, osobny `highlights.txt` zsynchronizowany (`scripts/sync_highlights.py`,
  --check OK); keywords 6 (limit 7).
- **R7**: usunięte „pre-registered"/„pre-registrations" z deklaracji AI. TODO-AUTOR:
  czy persony/korpusy (Sec. 5.5) były generowane modelem językowym — jeśli tak, opisać
  w Metodach i deklaracji.
- **R8**: Data availability → pakiet B (generator, warstwy, skrypty, wyniki, korpusy
  5.5 + skrypt generacji — „ships with the package" usunięcie sprzeczności); pozycja
  `@dataset` dla korpusu Enron (`enron2015dataset`); `warpechowski2026zenodoB` — TODO-AUTOR DOI.
- **R9**: dodany akapit „Companion study" (Related Work) + cytowanie
  `warpechowski2026cascade` (under review) zamiast „separate study"; szkic listu
  przewodniego `cover_letter_draft.txt` (ujawnia A + wspólne elementy: Enron, rytm).
- **R10**: bib — Ho 2019 → recenzowana USENIX Security (bez arXiv); Wang HAN → WWW 2019
  DOI ACM (10.1145/3308558.3313562); Arp 2022 → recenzowana USENIX (bez arXiv DOI);
  FBI IC3 + urldate; sSRN-typo: brak w B. WERYFIKACJA Crossref/arXiv: sieć zablokowana
  z tego środowiska — TODO-AUTOR: uruchomić weryfikator jak `A-Journal/verify_bib_report.md`.
- **R11**: pobranie guide-for-authors C&S nieudane (Elsevier blokuje) — blok „Vitae"
  przygotowany jako komentarz w main.tex z dwoma szkicami biogramów (~100 słów);
  TODO-AUTOR: sprawdzić aktualny przewodnik + zdjecia.
- **R12** TODO-AUTOR (nie podejmuję): podwójne zgłoszenie — wersja IEEE (warsztat) vs
  C&S: jeśli najpierw idzie warsztat, wersja C&S musi być wyraźnie rozszerzona i
  ujawniać wcześniejszą publikację.
- **M4**: „chance" tylko przy AUC≈0.5 (0.58/0.71 → „well below the full model");
  jedna definicja fałszerza (abstrakt/Tabela fabrication/Metody); nagłówek kolumny
  „Forged edges" → „Attack senders forging [%]"; fig. 2 z tego samego CSV co tekst;
  Tab. 5 (enronsplit): podpis — pierwszy wiersz to pełna historia (leaky upper bound);
  abstrakt: „remains undetected" (bez „almost").
- **M5**: krzywa fałszerza z liczbami przeniesiona z Threat model (Sec. 3) do wyników
  (Sec. 5.2, controls); w modelu zostaje opis fałszerza.
- **Kontrole końcowe**: build czysty (tectonic, brak błędów/undefined);
  pdftotext: 0 × (oindent|extbf|extit|ewline), 0 × „??", 0 × (exp_*|R8);
  `verify.sh` rozszerzony o build B-Journal + limit 250 słów abstraktu;
  `make_submission.sh` obsługuje `B-Journal` (strip komentarzy + Figure_N.pdf).

## 4. TODO-AUTOR (decyzje autora — niepodjęte)

1. **Zenodo B**: wgrać paczkę B, wpisać DOI w `warpechowski2026zenodoB` (bibliography.bib).
2. **Podwójne zgłoszenie** (R12): warsztat IEEE vs C&S — kolejność i ujawnienie.
3. **Vitae/biografie** (R11): sprawdzić aktualny guide C&S; szkice w main.tex (komentarz).
4. **Weryfikacja bibliografii** (R10): Crossref/arXiv z sieci — raport jak w A.
5. **Korpusy Sec. 5.5** (R7): czy generowane LLM — jeśli tak, opisać w Metodach + deklaracji.
6. **Finalny main.pdf**: zamknąć Acrobat (plik zablokowany) → `tectonic main.tex` →
   `scripts/make_submission.sh B-Journal` (wymaga świeżego main.pdf do porównania tekstu).

## 5. Słowa

- Tekst główny: ~6134 słów (cel 5000–10000 ✓).
- Abstrakt: 229 słów (limit 250 ✓).
- Highlights: 5 punktów, 73–84 znaków (limit 85 ✓). Keywords: 6 (limit 7 ✓).


## 6. BJ2/M0 — wyjasnienie skokow BJ1 (dopisane, historia wyzej bez zmian)

**in_rhythm 0.59 -> 0.71, pelny model 0.70 -> 0.79.** Stary estymator liczyl
historie nadawcy ze strumienia OCENIWANEGO KORPUSU w porzadku slotow
("wczeniejsze zdarzenia z jednego korpusu"): dla zdarzenia w slocie b bit
byl 1 tylko wtedy, gdy nadawca mial wczesniejsze (w porzadku slotow)
zdarzenie w TYM SAMYM slocie. W mieszance ablacji (3600 zdarzen, ~24 na
ofiare) przecietny nadawca mial ~24 zdarzen w korpusie, ale jego
"historia" w danym momencie osi obejmowala tylko sloty o mniejszym
porzadku — zdarzenia wczesne w porzadku slotow dostawaly systematyczne
fałszywe zera (bit=1 tylko 46%, NaN 4.2%), co brudzilo ceche. Nowy
estymator (os 3-tygodniowa) daje KAZDEMU nadawcy 12 zdarzen historii
(2 tygodnie x 6; deterministycznie), pokrywajacych srednio 6.8 unikalnego
slotu tygodnia (oracle: 6 aktywnych) — bit jest ostry: 1 dla zdarzen
w rytmie, 0 poza, NaN 0% (bit=1 52%). Stad wzrost sily cechy rytmu:
0.59 -> 0.71 sam, pelny model 0.70 -> 0.79.

**Fuzja 0.859 -> 0.644 — TO BYL BUG, nie wlasnosc estymatora.**
week_rhythm czytal nadawce z pozycji [0] wiersza, a wiersze fuzji maja
na [0] TEKST (nadawca na [2]) — rytm liczyl sie per-text (smieci).
Fix BJ2: parametr sender_idx (week_axis.week_rhythm) + wywolanie z
sender_idx=2. Po fixie i przeliczeniu na warstwach Tab. 1 (M6) mux
w mimicry = 0.792 (zgodne z ablacja 0.794). Staro liczone 0.859 to
byl rytm-ORACLE na nakladce parametrycznej; 0.644 — bug. Szczegoly
przed/po w BJ2_CHANGES.md.
