# BJ2_CHANGES — runda BJ2 (praca B → Computers & Security, po BJ1)

Data: 2026-12-06/07. Źródła liczb: wyłącznie CSV w `code/results/` (20 seedów, oś
3-tygodniowa; reguła CI: twierdzenie tylko gdy 95% CI sparowanego bootstrapu po seedach
nie obejmuje 0). Commit BJ1 wypchnięty na origin/main przed startem rundy (Krok 0 ✓).

## 1. M0 — wyjaśnienie skoków BJ1

Dopisane do `BJ1_CHANGES.md` (sekcja 6, bez przepisywania historii):
- **in_rhythm 0.59→0.71, full 0.70→0.79**: stary estymator liczył „historię" z ocenianego
  korpusu w porządku slotów (bit=1 tylko 46%, NaN 4.2%, systematyczne fałszywe zera dla
  zdarzeń wczesnych w porządku slotów); nowy daje każdemu nadawcy 12 zdarzeń historii
  (2 tyg. × 6), pokrywających średnio 6.8 unikalnego slotu (oracle: 6) — bit ostry.
- **Fuzja 0.859→0.644 — BUG, nie własność estymatora**: `week_rhythm` czytał nadawcę z
  pozycji [0], a wiersze fuzji mają tam tekst → rytm liczony per-text (śmieci).
  Fix: parametr `sender_idx` (default 0); fuzja woła z `sender_idx=2`.

## 2. M1 — podatność z cross-fittingiem (najważniejsze)

Nowy skrypt `experiments/exp_susceptibility_cf.py` + agregacja `analysis/susc_cf_agg.py`:
w każdym seedzie GroupKFold(3) po ofiarach (każda ofiara raz w teście), progi na wynikach
out-of-fold, remisy w wartości oczekiwanej (`calibrate` jak `analysis/a_incident.py`;
budżet FP = 0.01×N benign, ułamkowo na zbiór remisujący) — **oczekiwany FPR = 1.000%
dokładnie, globalnie i w każdej grupie**. Per-seed CSV: `exp_susceptibility_cf.csv`
(grupa, kanał, n_benign, n_attacks, fpr, recall). Reguła <100 benign: nie zastosowała
się ani raz (min. 213 benign/grupę/seed — zapisane w CSV).

| Grupa (lateral) | Było (BJ1, split 2/1, kwantyl) | Jest (cross-fit, FPR oczek.) | Źródło |
|---|---|---|---|
| Cold BEC (kanał) | 0.000 | 0.000 [0.000, 0.000] → Susc 1.00 | `exp_susceptibility_cf_agg.csv` |
| Lateral ogółem | 0.08 | **0.061 [0.053, 0.070]** → 0.94 | j.w. |
| Executive (próg globalny) | 0.03 | **0.026 [0.019, 0.033]**; zrealizowany FPR w grupie **0.0047** | j.w. |
| Senior/mid/junior (próg globalny) | 0.04–0.05 | 0.056/0.067/0.068 | j.w. |
| Executive (próg per-grupa) | **0.21** (artefakt) | **0.066 [0.050, 0.082]**; FPR=0.0100 | j.w. |
| Pozostałe per-grupa | 0.04–0.11 | 0.060–0.075 | j.w. |

- **Holm na 6 parach** (lateral, próg globalny, sparowany bootstrap): executive vs
  senior/mid/junior — wszystkie trzy przeżywają (p_Holm ≤ 0.002); pozostałe pary — no
  detectable difference. Zdanie o dyrektorach zostaje z CI.
- **Próg per-grupa zamyka lukę**: 0.026→0.066; różnice seniority znikają (żadna para nie
  przeżywa Holma). „Threshold-starved, not detector-blind" — potwierdzone; stare 0.21
  było artefaktem kwantyla 99% z ~230 zdarzeń (zapisane wprost w Sec. 5.4).
- Tab. 7: 3 bloki (kanały / próg globalny wg seniority z kolumną realized FPR /
  próg per-grupa wg seniority), format `wartość [lo, hi]`, czcionka jak inne tabele;
  wiersz „both channels" niepotrzebny (tekst odnosi się do lateral).

## 3. M2 — CI dla wyników

- Tab. 2 (inv1): kolumny AUC [CI] + sens.@1% + FP (per-seed bootstrap; np. mux_est
  0.895 [0.890–0.900], sens 0.01; oracle 0.954 [0.950–0.957], sens 0.04).
- Tab. 4 (fałszerstwo): mux z CI (np. fab50 0.691 [0.683, 0.698]); Tab. 5 (topo):
  indep. contrib. i contact AUC z CI (per-seed dump dodany do exp_topology, 20 seedów);
  Tab. 8 (fuzja): patrz M6.
- Sec. 4: dodana reguła CI jednym zdaniem („Difference rule").
- Czułość@1% metryką główną obok AUC — w abstrakcie („stays at the 0.01 level").
- Abstrakt: 239 słów (limit 250) ✓, `abstract_plain.txt` zsynchronizowany.

## 4. M3 — jedna liczba na konfigurację

**Przyczyna**: `exp_extended.SEEDS = range(5)` (i `exp_layer_by_threat` też 5) — Rys. 2,
selekcja i by-threat liczyły się na 5 seedach, reszta na 20. **Fix**: SEEDS=20 w obu;
przeliczone (batch `bj2_batch.log`). Po 20 seedach wartości Tab. 3 (tc_ablation) i
Rys. 2 (exp_ablation) **zgadzają się co do liczby**: contacts 0.5736, static 0.6495,
full 0.7936 (zweryfikowane: `_score` i `_eval` dają identyczne wyniki na tych samych
wejściach). Podpis Rys. 2 mówi to wprost. Selekcja: TEMPORAL pierwszy 0.743, full 0.791.
By-threat (20s): nowi — OSINT 0.767, czas 0.500; przejęcia — rytm est 0.778, static 0.511.

## 5. M4 — leave-one-out

Na 20 seedach **żadna warstwa nie szkodzi** — negatywne spadki (do −0.07) z 5-seedowego
przebiegu były szumem; zapisane wprost w Sec. 5.2.3. TEMPORAL: drop 0.1415 [0.136, 0.147];
najsilniejsza nie-temporalna: osint_skill 0.031 [0.028, 0.035]; hierarchia/domena/
współaktywność/interests/konferencje redundantne (≤0.002, CI przez 0). Pełna tabela LOO
z CI: suplement S2 (`tables/supp_loo.tex`, źródło `exp_layer_selection_loo_ci.csv`).

## 6. M5 — ile dodaje OSINT

Kontrola OSINT-shuffle (permutacja przynależności per warstwa OSINT; kontakty+rytm
nietknięte) w mieszance ablacji, 20 seedów, sparowany bootstrap:
**full − no_osint = 0.051 [0.046, 0.055] — CI bez zera** (full 0.794, kontakt+rytm 0.743).
Atrybucja czysta: no_osint = kontakty+rytm (bez strukturalnych — nie ma ich w tym modelu).
Dyskusja: „the OSINT layers add $0.05$ AUC [95% CI $0.05$–$0.06$] beyond contacts+rhythm";
wynik wpisany też do Sec. 5.2.2 (obok przekrojów, w zdaniu o OSINT shuffle).

## 7. M6 — fuzja z treścią

Przeliczona na warstwach Tab. 1 (realne pola blizniaka c3–c8; wcześniej parametryczna
nakładka `build_overlay` z 3 warstwami), z **naprawionym** estymatorem (`sender_idx=2`),
20 seedów, mieszanka: 16 zdarzeń/ofiarę, benign 40/30/30 (known/new-OSINT/cold),
atak 50/50 (bec_off/compromised), 15% off-hours benign, 25% mimicry. Korpusy pokrywają
150/150 person (STOP-warunek nie zadziałał). Per-seed: `exp_content_fusion_perseed.csv`.

| Reżim | content | multiplex | fusion | fusion − mux (CI) |
|---|---|---|---|---|
| Tell-tale | 0.997 [0.996, 0.998] | 0.792 | 0.997 | **+0.205 [0.198, 0.211]** — CI bez 0 |
| Mimicry | 0.496 [0.488, 0.504] | 0.792 [0.785, 0.798] | 0.765 | **−0.028 [−0.034, −0.021]** — CI bez 0 (fuzja istotnie PONIŻEJ multipleksu) |

Sec. 5.5 przepisane wg tych liczb (mux w mimicry = 0.79 — zgodne z ablacją 0.794).
GNN (0.72) vs LightGBM (0.78): podana mieszanka (24 zdarzenia/ofiarę, 40/30/30 benign,
oba kanały — jak ablation); bez ponownego uruchamiania GNN.

## 8. M7 — dryf rytmu

`experiments/exp_rhythm_drift.py`: w tygodniu eval nadawca w.p. p przesuwa aktywne
kubełki o d; estymator zna tylko tygodnie 0–1. 20 seedów, CI — suplement S3
(`tables/supp_drift.tex`): in_rhythm 0.713→0.654 (p=.25,d=1) →0.597 (p=.5,d=1);
full 0.794→0.748→0.708. Jeden akapit w Ograniczeniach (graceful degradation;
Enron = realny odpowiednik).

## 9. M8 — szum i N

Per-seed dump dodany do `exp_sensitivity.py`, przeliczone (20 seedów). Tabele z CI w
suplemencie S4 (`supp_noise.tex`, `supp_n.tex`): full 0.831→0.718 poza rytem 0→40%,
N=40–150: full 0.79 > contact+rhythm ~0.75 > static 0.65 (każdy punkt z CI).
W tekście odwołanie do suplementu.

## 10. Część R

- **R1 (ujawnienie LLM)**: akapit „LLM disclosure" w Sec. 5.1 (co generował model:
  persony wg schematu C1–C8 i oba korpusy; czego nie: graf/organigram deterministyczne;
  weryfikacja: spot-check autora, oznaczenie synthetic) + zdanie w deklaracji AI.
  **TODO-AUTOR: potwierdzenie modelu i wersji** (w repo tylko default „gemma-4-31b"
  w docstringu `data/twin_generator.py`; moduł config poza repo). Znacznik widoczny w PDF.
- **R2 (abstrakt)**: mieszanki rozdzielone (shuffle 0.51 + 100%→0% do mixu domyślnego;
  0.57 vs 0.79 do mixu ablacji), sens.@1% dodane („0.01 level"). 239/250 słów.
- **R3 (highlights)**: H4 = „Full-history rhythm inflates Enron sensitivity to 0.73; a
  temporal split gives 0.00." (84 zn.); pozostałe sprawdzone zgodne z liczbami.
- **R4**: porównanie AUC zamiast „of the full model's"; odsyłacz targeted controls →
  5.2.2 (`sec:slices`); „fusion detector" → „multiplex$+$rhythm detector" (Sec. 4 i 5.4);
  zdanie o zimnym BEC (czułość 0.00 z konstrukcji wektora cech) — w Sec. 5.4;
  nagłówek Tab. 4: „multiplex (no rhythm)".
- **R5**: Rys. 2/4 bez tez w tytułach figury (kandydaci w `plot_figures.py` po jednym
  tytule bez tezy; wnioski w podpisach); Rys. 3 oś „AUC (leave-one-out by threat)";
  Tab. 1: notka o 20 krawędziach domeny — pozostaje w stopce tabeli (multicolumn);
  wektorowe PDF w paczce jako Figure_1–4.pdf. Rys. 1 (kolizje etykiet firm) —
  **przeniesione do TODO-AUTOR** (rysunek zaczepiony o ręczne przesunięcia; skrypt
  `analysis/plot_org_case.py` w repo, etykiety na promieniu 1.13 — kolizje możliwe
  przy gęstym pierścieniu; wymaga decyzji autora co do układu).
- **R6 (bibliografia)**: tytuł pracy A zaktualizowany (Organizational Communication
  Graph…, under review); Zenodo B — `@dataset` z **TODO-AUTOR: DOI** (verify.sh raportuje
  znacznik); Enron — autor „Cohen, William W." bez dopisku; Halevi — usunięty „SSRN
  2544742" z note (DOI zostaje); FBI urldate (BJ1); Cidon 2019 i Ho 2017 — URL USENIX.
  **Weryfikacja Crossref/arXiv: sieć zablokowana z tego środowiska — TODO-AUTOR**
  (raport jak `A-Journal/verify_bib_report.md`).
- **R7 (biogramy)**: pobranie guide C&S ponownie nieudane (Elsevier blokuje);
  blok „Vitae" z dwoma szkicami (~100 słów) pozostaje jako komentarz w main.tex.
  **TODO-AUTOR: sprawdzić przewodnik + zdjęcia.**
- **R8 (list przewodni)**: `B-Journal/cover_letter.md` — ujawnienie A (under review),
  wspólne elementy (Enron, estymator rytmu), różnica zagrożeń, zdanie o personach z
  LLM; **TODO-AUTOR: formalności + zgłoszenie równoległe (R12 z BJ1)**.

## 11. Kontrole końcowe

- Build: main.pdf + supplementary.pdf czyste (tectonic; po naprawie CRLF i pojedynczych
  backslashów w generowanych fragmentach tabel — `gen_tables.py` używa teraz `chr(92)*2`).
- pdftotext (main): 0× (oindent|extbf|extit|ewline), 0× „??", 0× (exp_*|R8);
  1× „TODO-AUTOR" (celowo — potwierdzenie modelu LLM, bloker zgłoszenia).
  pdftotext (supp): 0×.
- verify.sh: buildy A/B-Journal(main+supp)/B-Conference/C/doktorat OK; highlights sync
  (A i B) OK; duplikaty linii OK; abstrakt B 239≤250 OK; znaczniki TODO w .bib raportowane.
- Paczka `B-Journal/submission/`: main.tex (bez komentarzy roboczych), main.bbl,
  klasa CAS, Figure_1–4.pdf, highlights.txt, abstract_plain.txt, cover_letter.md,
  supplementary.pdf + supplementary.tex; tekst submission-PDF identyczny z oryginałem.
- Słowa: tekst ~6623 (limit 5000–10000 ✓), abstrakt 239/250 ✓, highlights 5×(73–84)/85 ✓.

## 12. TODO-AUTOR (blokery przed zgłoszeniem)

1. Potwierdzenie modelu i wersji LLM dla person/korpusów (R1) — znacznik w Sec. 5.1.
2. Zenodo B: wgranie paczki, DOI w `warpechowski2026zenodoB` (R6/R8 z BJ1).
3. Weryfikacja bibliografii przez Crossref/arXiv (sieć) — raport jak w A (R6).
4. Guide C&S: biogramy/Vitae — szkice w komentarzu main.tex; zdjęcia (R7).
5. Zgłoszenie równoległe warsztat IEEE (R12/BJ1, R8) — kolejność i ujawnienie.
6. Rys. 1: układ etykiet firm (kolizje Lex Harbor/Ironclad/Zephyr/Arcadia) — decyzja
   autorstwa (R5).
