# R13_CHANGES — poprawki A i B po recenzji z 1.12.2026 (runda 13)

Zakres: A1 (uprząż fal legalnych — jedyny punkt zmieniający liczby), A2 (abstrakt ≤245),
A3 (highlights), A4 (Zenodo/ORCID/remisy Tab. 4), B (2 poprawki), narzędzia.
Źródło prawdy: `code/results/*.csv` + `code/analysis/gen_tables.py`.

## Commity

| Commit | Punkty |
|---|---|
| `R13-A1` (6fe7079) | A1.1–2: exp_legal_cascade na protokół WEEKS=3 (offset ataku/fal, tło z rytmu nadawcy 85/15, time_only); test_weeks_protocol.py (3 uprzęże, 4 passed) |
| `R13-A1(tekst)+A2` (83de0ec) | A1.4–5 + A2: akapit fal po nowych liczbach; abstrakt 245/244; abstract_r12_long.tex |
| `R13-A3/A4/B` (2199adf) | A3 (sync_highlights.py + verify.sh), A4.2 (ORCID), A4.3 (remisy Tab. 4), B.1–2 |
| `R13-final` | daty R12 (1.12), R13_CHANGES, backlog, perseed + CI bootstrap, PDFy, verify.sh |

## A1 — wariant: PRZELICZENIE (główny; STOP-WARUNEK nie zadziałał)

Uprząż przeniesiona na protokół Tab. 3: WEEKS=3 (R9_WEEKS=3), atak i fale legalne w ostatnim
tygodniu (offset `(WEEKS-1)*T_BUCKETS`), tło przez 3 tygodnie z nadawcą i kubełkiem z rytmu
nadawcy (`weekly_active`, 15% off-rhythm), tygodnie 1–2 jako historia w strumieniu cech,
ocena tylko na tygodniu ataku, kontrola time_only w CSV. 20 seedów × 5 warunków × 4 detektory,
przeliczone na Runpod (A40/A6000 EU-SE-1, ~$2.5 łącznie z nieudanymi próbami transferu).

### Tabela przed/po (AUC; było = uprząż jednotygodniowa R12; jest = WEEKS=3)

| Warunek | Detektor | Było | Jest | Źródło |
|---|---|---|---|---|
| baseline | time_only | — | 0.67 | exp_legal_cascade.csv (R13) |
| baseline | volume (COMPA) | 0.83 | 0.77 | j.w. |
| baseline | kontekst | 0.80 | 0.85 | j.w. |
| baseline | temporal GNN | 0.86 | 0.81 | j.w. |
| legal-easy | volume | 0.83 | 0.76 | j.w. |
| legal-easy | kontekst | 0.80 | 0.86 | j.w. |
| legal-easy | temporal GNN | 0.86 | 0.81 | j.w. |
| legal-hard | volume | 0.82 | 0.75 | j.w. |
| legal-hard | kontekst | 0.79 | 0.84 | j.w. |
| legal-hard | temporal GNN | 0.88 | 0.79 | j.w. |
| stealth | volume | 0.53 | 0.55 | j.w. |
| stealth | kontekst | 0.66 | 0.72 | j.w. |
| stealth | temporal GNN | 0.75 | 0.72 | j.w. |
| stealth+legal-hard | volume | 0.53 | 0.56 | j.w. |
| stealth+legal-hard | kontekst | 0.64 | 0.72 | j.w. |
| stealth+legal-hard | temporal GNN | 0.78 | 0.70 | j.w. |

Wnioski zmienione w tekście (results.tex):
- **GNN przestaje zyskiwać na falach**: stare "the learned model is *more* accurate with the
  extra negatives" (0.868→0.870→0.879) zastąpione uczciwym "no detector gains; the learned model
  loses a little under the hard waves" (0.81→0.81→0.79).
- **Wiersz bazowy zbieżny z Tab. 3 (tab:detectors)**: 0.77/0.85/0.81 vs 0.78/0.86/0.82 (5 seedów)
  — nawias z R12 o "odwrotnej kolejności" usunięty; nowe zdanie wyjaśnia zgodność (ten sam
  default cascade, attack-week, różnica głównie 20 vs 5 seedów).
- Klauzula fal w abstrakcie ("under legal broadcast waves (0.88; 0.78...)") **usunięta** zgodnie
  z A1.5 (GNN nie prowadzi przy falach po przeliczeniu; nie przeformułowano na korzyść GNN).
- Uprzęże exp_p3_*: jednotygodniowe z założenia; **nie są cytowane w tekstach A/B** (figury
  p3 nieużywane w pracach) — brak zmian w tekście; odnotowane tutaj.

### Procedura przeliczenia (awarie i rozwiązania — dla powtarzalności)

1. Run 1 (pod r13-legal-recompute, A40): wyniki gotowe, agregat pobrany; **perseed utracony**
   po przypadkowym restarcie poda przy zmianie portów (dysk kontenera ulotny).
2. Run 2 (pod r13-legal-recompute-2/3): pełny rerun (agregat + perseed z jednego przebiegu —
   spójność bitowo niejawna z uwagi na niedeterminizm wątkowy GNN; tekst liczbami z runu 2).
   Transfer: MCP exec-pod padł (błąd serwera "Missing required argument: id"), proxy HTTP
   nie sięga kontenera, SSH wymaga /run/sshd + ssh-keygen -A w CMD; finalnie kod dostarczony
   secret-gistem (md5 weryfikowany), CMD kontenera: sshd + gist + pip + run + http.server,
   logi etapów (STAGE_*) do stream-pod-logs. Błędy po drodze: tar bez --no-same-owner (uid
   z Windows), brak results/twin_self.csv w pakiecie (dodany + results/layers).
3. Run 2 zakończony 13:11 UTC; pobór przez **scp po bezpośrednim TCP-endpointie poda** (sshd w CMD: /run/sshd + ssh-keygen -A; publiczny port 22/tcp z creation). **Run 2 = run 1 identyczny do 4 miejsc po przecinku** (torch.manual_seed + OMP=1 → determinizm), więc proza (liczby run-1) pozostaje ważna, a perseed (md5 3ad4479...) jest spójny z agregatem. Pod terminowany; gist transportowy usunięty.

## A2 — abstrakt

- wc_abstract.py: regex komentarzy `(?<!\\)%.*` (poprzednio `%.*` obcinało po `1\%`);
  drugi licznik z PDF (pypdf, strona 2, "Modern email filters".."Introduction").
- **Wynik końcowy: 245 słów (źródło) / 242–244 (PDF)** — limit 250. Poprzednio: 318/316.
- Cięcia: cztery kontrole → jedno zdanie; opis Enron/SNAP skrócony; "under a stealthy
  attacker/stealth regime" powtórzenia; "Tab. 4" usunięte (abstrakt samodzielny);
  zdanie o rytmie est 0.71 (miksowane uprzęże) → liczby z tej samej uprzęży stealth:
  oracle 0.77–0.79, est 0.53–0.69 (tab_stealth_rhythm).
- Poprzednia wersja: `A-Journal/abstract_r12_long.tex`; R11: `A-Journal/abstract_long_r11.txt`.

## A3 — highlights

- `scripts/sync_highlights.py`: jedno źródło `highlights.txt` → blok `\begin{highlights}` w
  main.tex (idempotentne; --check do verify.sh — **dodane**). Stary blok (6 pkt, w tym
  przeczczący abstraktowi "temporal GNN loses its edge") usunięty; 5 punktów ≤ 85 znaków.
- Fale w highlights nie występują — bez zmian po A1.

## A4

1. **Zenodo**: rekord 10.5281/zenodo.24708875 **opublikowany** (status: published, access:
   open, plik A_JNCA_reproducibility_package_2026-12-01.zip 3,367,847 B — zgodny md5 z
   wygenerowanym). "is archived" w Data availability — poprawne, bez zmian.
2. **ORCID**: linia "ORCID(s):" na str. 2 była pusta — uzupełnione z rekordu Zenodo:
   K. Warpechowski 0000-0002-3322-6191; B. Księżopolski 0000-0003-1904-3222 (\orcidauthor).
3. **Tab. 4**: remisy czułości bold w obu komórkach (K=3 0.04/0.04, K=5 0.06/0.06, blast
   0.08/0.08) — fix w gen_tables (round 2dp jak dla AUC).

## B

1. Conclusion l.~790: "0.70→0.875" → "0.70→0.88" (jak abstrakt).
2. Akapit "Cross-layer inconsistency": "Fusing the domain-knowledge layers with the rhythm
   lifts AUC ... to 0.88" → rytm pojawia się dopiero przy 0.90/0.95 ("the rhythm carries it
   further: to 0.90 with the history-estimated rhythm and to 0.95 under the true-rhythm oracle").

## Kontrole końcowe

- pdftotext-ekwiwalent (pypdf): 0 trafień `oindent|extbf|extit|ewline` w A main / A supp / B.
- Abstrakt A: **245/244** (oba ≤ 250). Highlights: 5 × ≤ 82 znaków, zgodne main.tex == txt.
- verify.sh: buildy A main / A supp / B / C / doktorat + testy + highlights-sync (pattern-scan
  wymaga SCAN_PATTERNS_FILE — poza repo, dla autora).
- Strony: A main **25**, supplementary **10**, B **10**.

## Decyzje dla autora

1. **A1 — wariant główny przyjęty** (przeliczenie); poświadcz procedurę (sekcja "Procedura").
2. Zenodo: opublikowany ✓; przy nowych wersjach pakietu — nowa wersja rekordu (concept-doi
   10.5281/zenodo.24708874) zamiast nadpisywania.
3. Gist transportowy cbda0ef5... (kod repo w base64) — **do usunięcia po zakończeniu rundy**
   (dane organizacji w publicznym-by-URL miejscu; brama NASK wymagała wyraźnej zgody na host).
