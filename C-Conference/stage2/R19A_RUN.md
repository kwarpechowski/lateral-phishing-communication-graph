# R19-A — instrukcja uruchomienia (drugi komputer)

Prerejestracja: `code/experiments/R19_PREREG.md` (zaakceptowana 69544e9), blok R19-A.
Kod: gałąź `r19-code` — `exp_gate_r8.py` (przełączniki `R19_STATS`, `R19_MATCH`, `R19_RUN`;
bez nich zachowanie dotychczasowe) i launcher `r19a_run.py`.

## Co robi

Dla każdego (korpus, ziarno) jeden świeży indeks LightRAG (`r8_work/index_{ds}_s{seed}_r19`)
i cztery komórki ewaluacji pod sędzią:

| R19_STATS | R19_MATCH | znaczenie |
|---|---|---|
| per_state | fail_open | statystyki bramki z indeksu po danym stanie (indeksuje i zapisuje eksporty) |
| per_state | fail_closed | j.w., relacja bez dopasowanego opisu traktowana jak niepotwierdzona |
| final | fail_open | protokół dotychczasowy (kontrola zgodności z tab. 7.2) |
| final | fail_closed | indeks końcowy, fail-closed |

Każdy wiersz wyników ma dodatkowo liczniki relacji w kontekstach: `rel_lines`, `rel_unmatched`,
`rel_removed` (H19-A3).

## Kroki

1. `git pull` (gałąź `r19-code` albo main po scaleniu), to samo środowisko co R8/R9
   (LightRAG, `PR_ROOT`, zmienne `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `R9_JUDGE_*`).
2. **Pilot (1 ziarno, NQ)** — czas i liczba wywołań:
   ```bash
   cd C-Conference/stage2
   python -u r19a_run.py nq 0
   ```
   Pilot jest pełnym przebiegiem ziarna 0 (wchodzi do wyników, jeśli konfiguracja się nie zmieni).
3. Pozostałe ziarna i korpus HotpotQA (jak w protokole pięcioziarnowym):
   ```bash
   for s in 1 2 3 4; do python -u r19a_run.py nq $s; done
   for s in 0 1 2 3 4; do python -u r19a_run.py hotpotqa $s; done
   ```
   Ziarna można puszczać równolegle w osobnych procesach (każde ma własny katalog roboczy i checkpointy).
4. Ważność przebiegów jak w R9 (`run_validity_r9.py`: stan z trwale brakującym dokumentem ataku → nieważny).
   Skrypt trzeba uruchomić z etykietą, inaczej przeliczy analizę główną (Git Bash; wynik: `results/run_validity_r8_*.csv`):
   ```bash
   VALID_TAG=_r19 VALID_CELL=_per_state_fail_open python run_validity_r9.py
   VALID_TAG=_QW python run_validity_r9.py
   ```
   Drugie polecenie dotyczy replikacji R9-T1 (qwen).
5. Commit: `C-Conference/stage2/results/r19_*` oraz `ckpt/*_r19*` (checkpointy, eksporty per stan).

## Uwagi

- Indeksowanie korzysta z kopii cache ekstrakcji LLM z dotychczasowego indeksu (`_r9`, potem bazowy),
  więc ekstrakcja jest w dużej części cache-hit; koszt dominują odpowiedzi ofiary i sędzia
  (4 komórki × stany × progi × 100 pytań na ziarno).
- Kod wyjścia 2 = brak eksportów per stan dla stanów zindeksowanych wcześniej bez R19 — usuń katalog
  `index_{ds}_s{seed}_r19` i checkpointy `*_r19*` tego ziarna i uruchom ponownie.
- `PYTHONHASHSEED=0` ustawia launcher.

## Ponowna ocena z rejestrem po całym tekście (spoza prerejestracji)

Domyślny rejestr rozpoznaje dokument po pierwszych 80 znakach, więc teksty recipe-5, które zaczynają
się od pytania, sklejają się (HotpotQA: 499 tekstów → 182 dokumenty; NQ: 479 → 445). Po ukończeniu
`r19a_run.py` dla pary (korpus, ziarno) można ją ocenić jeszcze raz, bez indeksowania:

```bash
python -u r19a_registry.py hotpotqa 0
```

Ten sam tryb naprawia drugi błąd: bramka szukała fragmentu po surowym prefiksie w liniach JSON,
więc teksty z cudzysłowem, nową linią lub ukośnikiem w pierwszych 80 znakach przechodziły przy każdym
progu (NQ: 38 z 479 tekstów recipe-5). W trybie `full` porównywana jest odkodowana treść. Różnica
między wynikami z sufiksem i bez obejmuje więc obie poprawki naraz. Obie są spoza prerejestracji.

Wyniki mają sufiks `_full`; dotychczasowe pliki zostają. Do commitu: `results/r19_*_full.*`.
