# BJ4_CHANGES — poprawki końcowe (A) i rozbudowa do limitu C&S (B)

Data: 2026-12-07. Stan wyjściowy: `e58337f`. Commity: `BJ4-A` (część A), `BJ4-B1`
(prereg), `BJ4-B` (rozbudowa). Licznik: `scripts/wc_cose.py` (pdftotext; sufit 11 500).

## Część A — poprawki po przeglądzie e58337f

- **A1 (Rys. 1):** etykiety firm przeniesione z promieni na **kolumny boczne z liniami
  wiodącymi** (deterministycznie bez kolizji — obrócone promieniowe bbox-y długich nazw
  na sąsiadach 19° nachodziły na siebie niezależnie od promienia); **legenda pod
  rysunkiem** (poza pierścieniem, nic nie zasłania); etykiety obu wyróżnionych krawędzi
  rozsunięte (frac 0.22/0.72, dy ±0.14, mocniejsze tło). Kontrola geometryczna bbox
  (renderer): **kolizje: brak**; weryfikacja wizualna modelem Gemma (lokalny MCP
  gemma-vision): 1) BRAK nakładających się tekstów, 2) etykiety strzałek rozsunięte
  TAK, 3) linie wiodące jednoznaczne TAK, 4) legenda kompletna i niczego nie zasłania
  TAK. PNG kontrolny: `paper/figures/fig_org_case_study_inv1.png` (nie w commicie).
- **A2 (Sec. 5.2.3):** usunięte zdanie „an earlier five-seed run … were noise”;
  warstwy redundantne rozszerzone o preteksty: conferences/pretexts/pretexts CI
  przez zero, wprost: pretexts $0.002$ [$-0.000$, $0.004$]
  (`exp_layer_selection_loo_ci.csv`).
- **A3 (Sec. 5.1):** „a gemini-class model” → **gemma-4-31b** (default generatora,
  `code/data/twin_generator.py`); usunięte „by the first author” z PDF;
  TODO-AUTOR w komentarzu źródła: (1) potwierdzenie modelu z konfiguracji czasu
  generowania (config uruchomieniowy poza repo), (2) potwierdzenie zakresu
  ręcznego spot-checku person/tekstów.
- **A4 (Vitae):** w PDF wyłącznie imię, nazwisko, afiliacja; treść biogramów
  (propozycje 50–100 słów) jako TODO-AUTOR w komentarzu.
- **A5:** verify.sh: nowy krok „B-Journal no-TODO in PDF” — pdftotext main+supp,
  wymagane 0 trafień „TODO” (przed: 2 w PDF).
- **A6:** deklaracja AI odsyła do Sec.~5.1 (było: sec:mechanism); abstrakt i wkład 2:
  fałszerz opisany jak Tab. 4 („when half of the attacking senders forge the complete
  stolen identity…”, było „corrupting half of the OSINT edges”); drugie „Finally” →
  „Fourth”; supplementary.tex: usunięte `\bibliographystyle`/`\bibliography` (suplement
  nic nie cytuje); stopka „Page X of 16/18” z klasy CAS (`\lastpage` przez aux) —
  zweryfikowana pdftotextem („of 18”).

## Część B — rozbudowa do limitu (11 000–11 500)

Prereg: `B-Journal/BJ4_PREREG.md` (zacommitowany PRZED uruchomieniem B2–B5; hipotezy
H2.1–H2.3, H3.1–H3.3, H4.1; metryki pierwszorzędne AUC + sens@FPR 1%; sparowany
bootstrap 10 000; zakaz strojenia; imputacja NaN stałą 0.5 dla LR — dopisana do preregu
PRZED pierwszym wynikiem LR). Wyniki raportowane zgodnie z kierunkiem, w tym odrzucone
hipotezy.

### B0 — licznik słów (`scripts/wc_cose.py`)

| Składnik | Przed (po BJ4-A) | Po (BJ4-B) |
|---|---|---|
| abstrakt | 250 | 250 |
| tekst główny (nagłówki, podpisy, tabele) | 8 163 | 9 402 |
| bibliografia (.bbl) | 995 | 1 057 |
| suplement | 779 | 779 |
| **RAZEM (liczone przez C&S)** | **10 187** | **11 101** (build pdflatex; tectonic: 11 488 — oba w zakresie 11 000–11 500 ✓) |
| [nie liczone] deklaracje / Vitae / highlights | 413 / 20 / 55 | 413 / 20 / 55 |

### B2 — metody bazowe bez uczenia (priorytet 1; ~300 słów + Tab. `tab:baselines`)

**Pytanie recenzenta:** czy przewaga multipleksu+zależna od klasyfikatora i jak wypada
wobec klasycznych miar „nieprawdopodobieństwa krawędzi”?
**Eksperyment:** `code/experiments/exp_baselines.py` — te same zdarzenia, seedy (20) i
splity po ofiarach co Tab. 2/Tab. 3; CN/Jaccard/Adamic–Adar (jako score anomalii =
negatywna miara prawdopodobieństwa krawędzi, zgodnie z preregiem) na kontaktach i na
unii warstw; regresja logistyczna na tych samych cechach co LightGBM.
**Źródła:** `exp_baselines.csv` + `_perseed.csv`; tabela `gen_tables/tab_baselines.tex`.

| Hipoteza | Wynik |
|---|---|
| H2.1 (heurystyki słabsze w obu mieszankach) | **Potwierdzona.** default: kontakty 0.682–0.683, unia 0.781–0.819 (deficyt vs multipleks 0.076–0.213, wszystkie CI bez 0); ablation: 0.428–0.571 (chance lub poniżej); sens@1% = 0 wszędzie |
| H2.2 (unia zbliża się do multipleksu, bez kanału rytmu) | **Potwierdzona częściowo.** unia 0.78–0.82 w default — poniżej statycznego multipleksu 0.875 |
| H2.3 (LR ≈ LightGBM — sygnał w cechach, nie klasyfikatorze) | **Odrzucona w ablation, potwierdzona w default.** ablation: LightGBM lepszy (+0.031 [+0.026, +0.036] — interakcja warstwa×rytm niesie kanał przejęć); default: no detectable difference (+0.001 [−0.000, +0.003]) |

Nowe cytowania (Crossref-verified, patrz `verify_bib_report.md`): Liben-Nowell &
Kleinberg 2007, Adamic & Adar 2003, Lü & Zhou 2011.

### B3 — analiza błędów (priorytet 2; ~230 słów + Tab. `tab:errors`)

**Pytanie recenzenta:** których ataków/fałszywych alarmów nie łapiemy i czy to
struktura, czy próg?
**Eksperyment:** progi expected-budget top-k (dokładnie ceil(1%·benign), remisy po
randze — konwencja pracy) per seed; rozkład FN wg kanału i zgodności z rytmem, FP wg
typu nadawcy. Źródło: `exp_errors.csv`; tabela `gen_tables/tab_errors.tex`.

| Hipoteza | Wynik |
|---|---|
| H3.1 (chybione ataki koncentrują się w zimnym BEC) | **Potwierdzona.** miss rate zimny BEC 0.99–1.00 w obu mieszankach |
| H3.2 (FP to głównie zimni legalni) | **Potwierdzona w default** (FP: zimni 0.01, OSINT 0.00, znani 0.00); **odrzucona w ablation** — tam budżet FP spada na znane kontakty off-rhythm (0.01 [0.00, 0.01]) |
| H3.3 (w przejęciach chybione głównie mimikra rytmu) | **Odrzucona.** on-rhythm wśród chybionych: 0.31 [0.30, 0.32] (ablation) i 0.26 [0.25, 0.27] (default) ≈ bazowy udział mimikry 25% — straty proporcjonalne, bierze je próg, nie ślepota na mimikrę |

### B4 — fuzja późna (priorytet 3; ~160 słów + wiersz w Tab. 8)

**Pytanie recenzenta:** czy stacking naprawia deficyt wczesnej fuzji w mimikry?
**Eksperyment:** `exp_late_fusion.py` — zadeklarowany wariant: LR(C=1.0, balanced) na
rangach percentylowych OOF (GroupKFold(5) po ofiarach) treści i multipleksu, jak w A
(R15). Źródło: `exp_late_fusion.csv` + `_perseed.csv`; kolumna „Late fusion” w
`gen_tables/tab_content.tex`.

| Hipoteza | Wynik |
|---|---|
| H4.1 (late nie gorszy od multipleksu w mimikry) | **Potwierdzona.** mimicry: late 0.792 = mux 0.792 (diff +0.000 [−0.001, +0.001]); **late > early** (+0.028 [+0.021, +0.034], CI bez 0 — wprost w tekście: late fusion wygrywa, deficyt wczesnej fuzji znika). tell: late 0.997 = treść (vs mux +0.204) |

### B5 — dodatkowe punkty pracy (priorytet 4; ~140 słów + kolumny Tab. 2/3)

**Pytanie recenzenta:** zachowanie na innych punktach pracy i liczba alarmów.
Sekcja `sec:triage` + kolumny w Tab. 2 (`tab_inv1`) i Tab. 3 (`tab_ablation`):
sens@0.5%/@1%/@5%, pAUC@≤5%, alarmy/1000 legalnych (progi expected-budget; remisy
w pełni liczone — czcionka dyskretna wiąże wyniki). Traktowane jako opis triage, nie
nowe twierdzenie. Czułość rośnie z budżetem (full: 0.022/0.036/0.103; oracle:
0.040/0.040/0.680); detektor jednobitowy nie da się operować przy 1% (398 alarmów/1000
z remisów), pełny multipleks 11–12/1000.

### B6–B10 — POMINIĘTE (limit słów)

Kolejność priorytetów + twardy sufit 11 500: po wliczeniu B2–B5 licznik przekraczał
sufit, więc punkty z końca listy pominięto (B6: model zagrożeń + MITRE — techniki
zweryfikowane na attack.mitre.org (T1566, T1534, T1078, T1589, T1593, T1136,
T1583.001), tekst i tabela napisane, cofnięte; B7: wdrożenie — koszt obliczeniowy
zmierzony w `code/results/exp_compute_cost.txt` (~0.5 ms/zdarzenie z treningiem,
1 rdzeń laptopa); B8: RODO/etyka — pozycja `gdpr2016` w bib (EUR-Lex CELEX);
B9: pokrewne prace — rozszerzenie cofnięte, pozostają 3 zweryfikowane pozycje
link-prediction używane przez B2; B10: ramka algorytmu — cofnięta). Materiał tych
punktów zachowany w historii roboczej i może wrócić w rewizji po recenzentach
(zapas ~500 słów zostaje na odpowiedź).

### B11 — synchronizacja

- Abstrakt: bez zmian (B2/B4 nie dają zdania nagłówkowego; limit 250 utrzymany).
- Highlights: bez zmian (żaden punkt nie zmienia sensu — B2 potwierdza przewagę
  multipleksu, nie zmienia highlightów).
- Wkłady we Wstępie: dopisany B2 (baseline comparison) i B3 (error analysis);
  B6 nie wszedł (patrz wyżej).
- List przewodni: dopisane zdanie o nowych elementach (baselines, error analysis,
  late fusion, triage metrics).

## Build, kontrole, paczka

- Build: tectonic 0 błędów ORAZ **pdflatex+bibtex (ścieżka Elseviera)**: bibtex
  0 błędów (20 ostrzeżeń), 0 niezdefiniowanych odwołań/cytowań w main i
  suplemencie (suplement bez bibliografii — bez przebiegu bibtex);
  pdftotext main+supp: **0** trafień „TODO”, „??”, makr, „exp_”, „R8”, „sSRN”;
  stopka „Page X of 18” poprawna (klasa CAS, \lastpage przez aux); odsyłacze
  Sec. dopasowane (5.2.5 baselines, 5.2.6 errors, 5.2.7 triage).
- verify.sh (finalny przebieg **rc=0**): buildy tectonic ×7, pdflatex+bibtex B,
  test bezpiecznika M1 (guard OK), testy anty-wyciek (7/7 OK), highlights ≤ 85,
  abstrakt ≤ 250 (248), duplikaty linii, **wc_cose ≤ 11 500** (11 101 pdflatex /
  11 488 tectonic), no-TODO in PDF, sync highlights A/B; pattern scan SKIP
  (SCAN_PATTERNS_FILE poza repo — R8-S3; krok twardy, gdy zmienna ustawiona).
- Licznik jest zależny od silnika (łamanie stron zmienia przypisanie bloków
  deklaracji/tekstu w pdftotext) — oba buildy mieszczą się w limicie.
- Paczka `B-Journal/submission/` przebudowana (Figure_1–4.pdf, suplement, list
  z dopiskiem o nowych elementach).

## TODO-AUTOR (wyłącznie w komentarzach źródła)

1. Sec. 5.1: potwierdzenie modelu LLM z konfiguracji czasu generowania (kod default:
   gemma-4-31b) oraz zakresu ręcznego sprawdzenia person/tekstów.
2. Vitae: biogramy 50–100 słów + zdjęcia + potwierdzenie wymogu w aktualnym
   przewodniku C&S.
3. Zenodo DOI paczki B (`warpechowski2026zenodoB`, note = DOI to be assigned).
4. Decyzja o wersji warsztatowej w liście przewodnim (dual submission).
5. (Rezerwacja na przyszłą rewizję) MITRE ATT&CK / RODO / wdrożeniowe fragmenty B6–B8
   — gotowe treści w historii roboczej tej rundy, do przywrócenia gdy limit słów
   na to pozwoli.
