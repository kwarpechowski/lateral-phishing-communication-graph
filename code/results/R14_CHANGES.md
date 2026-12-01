# R14_CHANGES — część A (poprawki main) + część B (gałąź r14-improvements)

Część A: stan `8f9daa8` → gotowość do wysyłki. Część B: gałąź `r14-improvements`,
wyniki w `code/results/R14_RESULTS.md`, propozycje w `code/results/R14_PROPOSAL.md`.

## Część A — zmiany (main)

| Punkt | Zmiana | Commit |
|---|---|---|
| A1 | usunięta zdublowana linia „legal waves are sender-initiated…" (results.tex l. 328–329; zapętlenie zdania w PDF) | R14-A |
| A2 | `scripts/check_tex_duplines.py` + krok w verify.sh (identyczne niepuste niekomentowane linie z rzędu w .tex A/B/C/E/doktorat) | R14-A |
| A3 | akapit fal: dodany punkt pracy — czułość@FPR 1% baseline→legal-hard: GNN 0.11→0.03, kontekst 0.12→0.08, wolumen 0.24→0.19 (exp_legal_cascade.csv, kolumna recall_fpr1); konkluzja: ranking się nie rusza, ale GNN traci większość użytecznych alarmów | R14-A |
| A4 | zdanie easy-vs-hard przepisane: łatwe = in-rhythm, wyglądają jak tło (kontrast ze skrytym atakiem: czas, nie topologia); trudne = off-rhythm + multi-hop, ale różnią się od ataku pochodzeniem i tempem (slocie off-rhythm nadawcy + fan-out 6, atak: consecutive buckets + pełna lista kontaktów — zweryfikowane w exp_legal_cascade.py); kontekst reaguje ledwie (0.85→0.84) | R14-A |
| A5 | README: „negywy" → „negatywy" | R14-A |
| A6 | gist R13 potwierdzony usunięty (gh api gists/cbda0ef5… → 404; nieobecny na liście); skan wzorców **nie uruchomiony — wymaga SCAN_PATTERNS_FILE od autora** (jak w R12/R13) | R14-A |

### Kontrole po części A

- verify.sh: buildy A main / A supp / B / C / doktorat OK; testy OK; **tex duplines OK**; highlights-sync OK; pattern-scan → autor (SCAN_PATTERNS_FILE).
- pypdf: 0 trafień `oindent|extbf|extit|ewline` w A main / A supp / B.
- Abstrakt A: **245 słów (source) / 242 (PDF)**; strony: A main **25**, supplementary **10**, B **10**.
- Liczby części A: A3/A4 wyłącznie z `exp_legal_cascade.csv` (bez nowych eksperymentów).

## Część B — patrz R14_RESULTS.md / R14_PROPOSAL.md (gałąź r14-improvements)

Zrealizowane (1.12.2026; data poprawiona 1.12.2026; wcześniej błędnie 28.12.2026), selekcja konfiguracji wg teorii pracy D (LCB + evidence
gate + re-test finalistów na 105–109; odstępstwa 4–7 w R14_PREREG.md):

| Bx | Zrobione | Wynik |
|---|---|---|
| B0 | exp_r14.py (runner core_eval; uprzęże syntetyczne nietknięte) | ✓ |
| B1/B2 | 5 detektorów × 3 tygodnie × reżimy cascade/stealth/legal, seedy 0–19, AUC+sens@1% per-seed | ✓ (r14_*_perseed.csv) |
| B3 | r14_incident.py — detected_frac / czas-do-alarmu / FP-per-detected z parquet scores (220 plików) | ✓ (r14_incident.csv, 3300 wierszy) |
| B4 | tune per-seed → LCB-selekcja → cascade_tuned + cascade_shipped (eksplor.) | ✓ — LGBM: +0.007–0.010 istotne; GNN tuned: −0.009 (regresja testowa); shipped stack AUC 0.893 |
| H1 | hybryda ≥ max(ctx,gnn) | NIEPOTWIERDZONA (tylko reżimy legal; stealth kontrprzykłady) |
| H2 | fuzja najlepsza/w CI najlepszego | NIEPOTWIERDZONA (dominuje w nominalnych, przegrywa w stealth) |

Infra: RunPod A40, 2 workery CPU (CUDA wolniejsze — odrzucone); budżet mieścił się w limicie.
Uwaga: dumpy cascade_tuned nadpisały scores/cascade_default_seed*.parquet NA PODZIE
(nazwa dumpu nie rozróżnia wariantu) — lokalne kopie (default) pobrane PRZED nadpisaniem,
metryki B3 liczone z nich; tuned nie ma metryk incydentowych (oznaczone w R14_RESULTS.md).
