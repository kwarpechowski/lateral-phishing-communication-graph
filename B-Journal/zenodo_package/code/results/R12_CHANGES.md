# R12_CHANGES — poprawki A i B po recenzji z 1.12.2026

Zakres: rundy tekstowo-spójnościowe; **żaden eksperyment nie był uruchamiany ponownie**.
Źródło prawdy: `code/results/*.csv` + `code/analysis/gen_tables.py`.

## Commity

| Commit | Punkty recenzji |
|---|---|
| `R12-P0` | P0.1–3 (naprawa oindent/extbf A+B, skan .tex, przyczyna: heredoc bez raw-string z R11; trwały skrypt z regułą raw-string nie istniał w repo — dokumentacja poniżej) |
| `R12-A-P1` | A-P1.1–4 (legal waves, adaptive realgraphs, kubełek, TGN), A-P1.5–6 (abstrakt ≤250, highlights) |
| `R12-A-P2` | A-P2.7–12 (format tab_stealth_rhythm, bold Tab.4, Zenodo, make_submission.sh, rozprawa/README) |
| `R12-B` | B-P1.1–2 (inv1 + 2 miejsca), B-P2.3 (myślniki), (B-P2.4 submission — commit poniżej) |
| `R12-fix` ×2 | odkommitowanie r8_watchdog.py (plik sesji równoległej — przypadkowo wciągnięty przez `git add -A`; przywrócony do stanu niezacommitowanej modyfikacji) |
| `R12-final` | naprawa `_` w stopkach tab_realgraphs (\texttt{adaptive\_unbounded}), submission/ A+B, R12_CHANGES, backlog |

## Tabela zmienionych liczb (było → jest → źródło)

| Było | Jest | Źródło (plik CSV / wiersz) | Plik .tex |
|---|---|---|---|
| **A — fale legalne** | | | |
| hand-crafted 0.805→0.801→0.792 | 0.804→0.801→0.790 | exp_legal_cascade.csv (baseline/legal-easy/legal-hard, reczny-kontekst) | results.tex |
| temporal 0.868→0.870→0.879 | 0.860→0.864→0.879 | exp_legal_cascade.csv (…, temporalny-GNN) | results.tex |
| „0.75 vs volume 0.53 and hand-crafted 0.65" (stealth, bez fal) | bez fal 0.75/0.53/0.66 **oraz** z falami 0.78/0.53/0.64 | exp_legal_cascade.csv (stealth; stealth+legal-hard) | results.tex |
| brak wyjaśnienia różnicy od Tab. 3 | zdanie: uprząż = default naive cascade (Tab. 1) + bit rytmu est; Tab. 3 = matched stealth | exp_legal_cascade.py (protokół framework-1, ocena attack-week, 20 seedów) | results.tex |
| **A — adaptive real-graphs** | | | |
| Enron sens 0.81→0.20 | 0.81→0.22 | exp_cascade_realtime_enron_full.csv (adaptive_unbounded, compa: sens 0.2163) | results.tex, conclusion, intro, caption |
| ctx 0.73±0.03 | 0.75±0.04 | j.w. (tab_ctx 0.7455) | results.tex |
| GNN 0.75±0.08 | 0.71±0.08 | j.w. (gnn_temporal 0.7062) | results.tex |
| CollegeMsg unbounded 0.82±0.05 | 0.82±0.03 | exp_cascade_realgraphs_temporal.csv + ci | results.tex |
| Eu-core unbounded 0.87±0.03 | 0.87±0.02 | j.w. | results.tex |
| bounded 0.78±0.06 / 0.75±0.08 | 0.78±0.03 / 0.75±0.05 | j.w. (adaptive_bounded) | results.tex |
| probe „0.73–0.86" | 0.73–0.77 (bounded) / 0.79–0.86 (unbounded) | tab_realgraphs (stopki time probe) | results.tex |
| Tab. 6 bez wierszy adaptive Enron | blok adaptive_unbounded (6 seedów) + note w caption | gen_tables realgraphs() | tab_realgraphs.tex |
| „four-fold" (abstrakt/intro/concl) | „nearly four-fold" (0.81/0.22=3.7×) | j.w. | main, intro, conclusion |
| **A — kontrola kubełka** | | | |
| „bucket-number-only control reaches 0.66" (poza kontekstem) | 0.89–0.90 all-weeks (modele) vs 0.66 attack-week (kontrola) | R11_CHANGES.md l.85 + R11_gate.csv (time_only 0.663) | results.tex |
| „confirming that the paradigm … carries the signal" | usunięte; zostaje TGN 0.83 ≈ własny GNN 0.82 | exp_cascade_weeks3.csv / tab_detectors | results.tex |
| **A — abstrakt (≤250 słów; długi → abstract_long_r11.txt)** | | | |
| 561 słów; „adds nothing over it" (GNN) | GNN prowadzi od K=5 (0.77 vs 0.73) i w falach legalnych (0.88; 0.78 skryty) | tab_stealth.tex; exp_legal_cascade.csv | main.tex |
| zakres ctx „0.61–0.82" | „0.61–0.79" (Tab. 4, K-sweep) | tab_stealth.tex | main.tex |
| „the the static GCN" | usunięte (przepisane) | — | main.tex |
| „honest audit/limit/estimator" | attack-week-only / label-blind / strict | recenzja | main, results, conclusion |
| **A — tabele (generator)** | | | |
| tab_stealth_rhythm: 0.5283/0.7917, „0.0" | 0.53/0.79, 0.00/0.07 (format _fmt) | gen_tables stealth() | tab_stealth_rhythm.tex |
| Tab. 4: bold tylko czułość | bold najlepszego AUC per wiersz; remis K=3 0.71/0.71 w obu | gen_tables (fix: max po WARTOŚCIACH dict, nie kluczach; remis po 2dp) | tab_stealth.tex |
| **B — inv1** | | | |
| „lifts AUC from 0.70 to 0.88 under that true-rhythm oracle" | 0.70→0.88 (mux), 0.90 (rytm est), 0.95 (oracle), mix default z exp_multiplex.csv | exp_multiplex.csv (default) | main.tex l.~394 |
| „full model of the same event mix reaches 0.70 [0.697–0.707]" | 0.70 [0.70–0.71], nazwany audit-mix (exp_osint_shuffle.csv) | exp_osint_shuffle.csv (full 0.702) | main.tex |
| **B — 2 miejsca po przecinku** | | | |
| 0.875 / 0.895 / 0.954 | 0.88 / 0.90 / 0.95 | exp_multiplex.csv (0.875/0.895/0.954, zaokr. z surowych) | abstrakt, intro, caption |
| 0.702/0.616/0.622, 0.574/0.587/0.650 | 0.70/0.62/0.62, 0.57/0.59/0.65 (+CI 2dp) | exp_osint_shuffle.csv, exp_tc_ablation.csv | main.tex |
| 0.860/0.840/0.858, 0.048, 1.000/0.956/0.985 | 0.86/0.84/0.86, 0.05, 1.00/0.96/0.99 | exp_layer_selection.csv itd. | main.tex |
| **Rozprawa/README (task 12)** | | | |
| rozdz. 4: czterokrotnie (0,81→0,20); tab (d) 0,68/0,73/0,86-0,20/0,75, „8 ziaren" | prawie czterokrotnie (0,81→0,22); 0,62/0,75/0,86-0,22/0,71, „6 ziaren" | exp_cascade_realtime_enron_full.csv | rozdzial_4_kaskada.tex |
| rozdz. 8 + README „czterokrotnie", 0.81→0.20 | „prawie czterokrotnie", 0.81→0.22 | j.w. | rozdzial_8, README.md |
| (rozprawa nie powtarza liczb fal legalnych 0.868/0.805 — grep pusty) | — | — | — |

## Decyzje dla autora

1. ~~**Grant TODO**~~ — ZAMKNIĘTE (1.12.2026): autor potwierdził, że praca nie miała finansowania; zdanie Funding pozostaje, TODO usunięte. **Depozyt Zenodo** — ZAMKNIĘTE (1.12.2026): DOI 10.5281/zenodo.24708875 wstawione do Data availability (present tense), TODO usunięte, main.pdf przebudowany.
2. **Limit stron eCrime 2027**: CFP eCrime 2027 **nie jest jeszcze opublikowany** (sprawdzone 1.12.2026: brak strony ecrime 2027; ACM DL ma tylko archiwalne proceedings). **Pytanie otwarte**: B ma obecnie 10 stron; docelowo sprawdzić limit po publikacji CFP. Tekst nie skracany w tej rundzie (zgodnie z instrukcją).
3. ~~**Zaokrąglenia a przyrosty (B)**~~ — ZAMKNIĘTE (1.12.2026): autor zaakceptował przyrosty z surowych („+0.08" liczone z 0.954−0.875=0.079 mimo display 0.95−0.88=0.07); tekst bez zmian. Wyjątki 3-miejscowe zostają: „leave-one-out ≤ 0.002" i „0.006 at 20%" (2dp dałoby 0.00 i niszczy sens).
4. ~~**Deklaracja AI**~~ — ZAMKNIĘTE (1.12.2026): autor zaakceptował rozszerzenie pkt (i) do „drafted, translated, and revised the prose (including whole sections of the results and discussion)” w A i B + akapit „Role of the AI agent” w Methods A zsynchronizowany. Funding zamknięte (brak finansowania); tytuły nietkane.
5. ~~**Abstrakt A**~~ — ZAMKNIĘTE (1.12.2026): finalna wersja autorska 194 słowa (≤250), build czysty; zawiera ~98% filtrow, GNN jak w tabelach, statyczny GCN (0.79 vs 0.66), zakres ctx 0.61–0.79 (Tab. 4), adaptacyjnego insidera i klamrę metodologiczną. Poprzedni szkic i pełny abstrakt R11: `A-Journal/abstract_long_r11.txt`.
6. **Backlog** „sam zdecyduj" — patrz `docs/recenzje_ABC_rozprawa_backlog.md` sekcja Runda 12.

## Weryfikacja końcowa

- `pdftotext`-ekwiwalent (pypdf): **0** trafień `oindent|extbf|extit|ewline` w A main, A supplementary, B ✓
- Abstrakt A: **187 słów** (limit 250) ✓; highlights: **5 linii, 73–82 znaków** (limit 85) ✓
- `scripts/make_submission.sh`: A i B → `submission/` bez komentarzy, **tekst PDF identyczny z oryginałem** (pypdf) ✓
- `scripts/verify.sh`: buildy A main / A supp / B / C / doktorat **OK**; testy anty-wyciek **PASS**; pattern-scan **nie uruchomiony** — wymaga `SCAN_PATTERNS_FILE` (plik wzorców trzymany celowo poza repo; do dogrania przez autora).
- Strony: A main **25**, supplementary **10**, B **10**.
- Uwaga infra: Docker Desktop na hoście przestał wstawać po restarcie WSL; wszystko zbudowane lokalną binarką `_tools/tectonic.exe` 0.15 (poza repo, w .gitignore).
