# R17_CHANGES — fuzja w pracy A (3.12.2026, stan 472e105)

Decyzja autora (3.12.2026): fuzja out-of-fold z R15 wchodzi do A mimo niepotwierdzonej
hipotezy H3 w ścisłym brzmieniu. Świadome odstępstwo od reguły 3.3 z prerejestracji;
prawa pracy mówi to wprost (results.tex, sec:r-fusion + conclusion).

## F0 — pochodzenie wyników

Wariant 1 (pliki były w git, na gałęzi): wszystkie pliki R15 (prerejestracja, skrypty,
per-seed CSV, werdykty, dumpy oof) scalone z gałęzi `r15-fusion` do main merinem
`--no-ff` (71f60e1) z ORYGINALNYMI commitami, bez przepisywania historii.
**Prerejestracja ma znacznik czasu sprzed uruchomień:**
`b11e7bf` (2026-12-01 21:09:13 +0100) < pierwszy kod eksperymentu `f8931c7`
(2026-12-01 21:16:26) < pierwsze wyniki `97a65a7` (2026-12-02 20:15:57).
W A opis fuzji jako „pre-registered" jest zatem uprawniony (Methods, sec:m-fusion).

Dodane skrypty (z gałęzi): `code/experiments/exp_r15.py` (fuzja OOF: GroupKFold-5
po ofiarach, LR C=1.0 class_weight=balanced na rangach percentylowych; fuzja rangowa),
`code/experiments/exp_r15_real.py`, `code/analysis/r15_analysis.py` (werdykty H3-H5),
`code/analysis/r15_analysis_real.py`, dumpy per-zdarzenie `code/results/scores/*_oof_*.parquet`
(nazwa wariantu `oof`; od R17 także `score_fusion_week`/`score_rank_fusion_week` na
całym tygodniu ataku pod metryki incydentowe).

## Odtwarzalność (STOP-WARUNEK F0)

Ponowne przeliczenie syntetyczne (11 reżimów × 20 seedów, pod A40, 3.12 ~07:00 UTC):
- kaskada domyślna + 6 reżimów legal: **bit-identyczne** z zacommitowanymi R15 (max |Δ|=0.0),
  w tym GNN — pełna deterministyczność procedury,
- stealth K≥2: różnice (do 0.127 na seedzie) wywołane zmianą pliku par sieci
  (twin_self → twin_network, patch feba1ad); K=1 identyczny. Świeże CSV
  (zgodne z aktualnym stanem repo) zastąpiły stare w `code/results/`;
  werdykty przeliczone: H3 10/11 (bez zmian), H4 8/11 (stealth/2 przesuniąty na fail;
  było 9/11), H5 10/11 (bez zmian).

## F1 — Enron

Zakończony w R15-final (3.12, 04:36 UTC): **40/40** (5 reżimów × 8 seedów).
Nowe werdykty H3/H4/H5 obejmują Enron (r15_real_verdicts.csv).

## F2 — kontrola zgodności z tabelami A

Skrypt `code/analysis/r17_f2_check.py` → `code/results/r17_f2_check.csv`.
171 porównań, tolerancja ±0.01:
- Tab. 3 (kaskada domyślna): OK (compa/ctx dokładnie; GNN d=0.0099, w tolerancji),
- fale legalne: OK (wszystkie dokładnie),
- Tab. 4 (stealth): 14/15 OK; FAIL K=2 ctx (tabela 0.7126, R15 0.7004, d=0.0122),
- Tab. 6 (real graphs): 108/153 poza ±0.01 (reimplementacja preparacji danych
  w exp_r15_real + różnice ataku między harnessami).

**Konsekwencja (zgodnie z regułą F2):** wiersz fuzji NIE został dopisany do Tab. 4
i Tab. 6. Fuzja w A: wiersz w Tab. 3 i tab:incident (reżimy zgodne), liczby w
akapicie fal, oraz PEŁNA własna tabela w suplemencie (S9, 26 reżimów, własne wiersze
bazowe — tab_fusion.tex z r15_verdicts + r15_real_verdicts).

## F3 — fuzja w tekście (przed/po)

- Methods: nowy paragraf „Fusion of the three detectors" (sec:m-fusion) — procedura
  + zdanie o prerejestracji. Było: brak → jest: opis wg F3.1.
- Tab. 3: nowy wiersz „Fusion (out-of-fold)": **0.89±0.01, czułość 0.32** (bold;
  było: najlepszy kontekst ręczny 0.85, wyrocznia 0.89). Źródło: r15_cascade_default_0-19_perseed.csv.
- tab:incident: 2 nowe wiersze (Fusion OOF: 0.77/0.95/0.97 @1/5/10; Rank fusion:
  **0.94**/0.98/0.99 — najsilniejszy punkt pracy panelu @1; było: COMPA 0.87).
  Źródło: a_incident.py na dumpach oof (fusion_week), te same reguły progu
  (per-seed ≥1000 legalnych, inaczej pula; budżet ułamkowy w wartości oczekiwanej).
- Akapit fal: nowe zdanie — fuzja 0.89 (easy) / 0.87 (hard) vs 0.89 base.
- Results: nowa podsekcja 5.9 „Combining the receiver-side signal with propagation
  volume" (sec:r-fusion): werdykt H3 w ścisłym brzmieniu → 23/26 → H4 15/26, H5 10/11 →
  adnotacja o decyzji autorskiej post-hoc.
- Suplement: sekcja S9 + tab_fusion (26 reżimów × [najlepszy pojedynczy z AUC,
  fuzja OOF, fuzja rangowa, Δ z 95% CI, werdykt H3/H4]).
- Abstrakt: 250→248 słów (source/tex) po dodaniu zdania o fuzji i skróceniu
  pozostałych (pdf/pypdf: 244); abstract_plain.txt zaktualizowany (identyczny tekst).
- Highlights: wymieniono punkt 3 (true-rhythm oracle) na „A pre-registered detector
  fusion is best in 23 of 26 regimes, failing at K=1." (77 znaków; punkt o rytmie
  pozostał w abstrakcie i tekście). sync_highlights: OK.
- Introduction: 5. wkład (fuzja, 23/26, werdykty prerejestracji).
- Discussion (practical implications + limitations): fuzja jako praktyczny środek
  (94% @1/1000 rank fusion) + piąte ograniczenie (etykiety, koszt GNN, K=1/Enron).
- Conclusion: akapit o fuzji + ograniczenie. Werdykty T1 i wnioski o gęstych danych
  BEZ zmian (wyniki fuzji ich nie odwracają — fuzja potwierdza hierarchię, nie zmienia).
- Layout: Tab. 6 (real graphs) — resizebox + pos=p + skrócony caption (duplikat
  analizy w body); kontrola PyMuPDF: 0 nakładań na 28 stronach. Było: tabela
  wjeżdżała na stopkę (str. 18-19). Suplement: 4 szerokie tabele w resizebox.

## F4 — spójność

- Rozprawa: nowa sekcja „Fuzja detektorów" (rozdz. 4, sec:k-fuzja) + akapit
  „Fuzja (dopełnienie RQ1)" w podsumowaniu rozdziału; rebuild OK (92 strony).
- README: nowy punkt „Fuzja detektorów (R15/R17...)" w odkryciach artykułu A.
- Data availability: dopisek, które wyniki są w Zenodo v1, a które (fuzja)
  trafią do następnej wersji rekordu. **TODO-AUTOR: nowa wersja rekordu Zenodo
  (ten sam concept DOI) po akceptacji rewizji.**
- make_submission.sh: paczka A-Journal przebudowana (main + supplementary,
  tekst submission == oryginał: OK).

## Kontrole końcowe

- verify.sh: build-e OK (A main+supp, B, C, rozprawa), testy anty-wyciek OK,
  duplines OK, highlights OK; pattern-scan pominięty z założenia (plik wzorców
  trzymany poza repo — jak w R12-R16).
- wc_abstract: 248 (tex) / 244 (pypdf), abstract_plain.txt zsynchronizowany.
- pdftotext: 0 trafień „oindent|extbf|extit|ewline", 0 „??", 0 potrójnych
  myślników (main, supplementary, rozprawa).

## Werdykty H3-H5 (finalne, syntetyczne + real)

- H3 (fuzja OOF najlepsza/w CI najlepszego w każdym reżimie): **NIEPOTWIERDZONA —
  23/26** (10/11 syntetyczne, 10/10 SNAP, 3/5 Enron). Kontrprzykłady: K=1
  (Δ=+0.061, CI [+0.010,+0.118] — kontekst dominuje), Enron stealthy det
  (Δ=+0.010) i emp (Δ=+0.012) — compa 0.99 dominuje.
- H4 (fuzja rangowa wystarcza): **NIEPOTWIERDZONA — 15/26** (8/11 + 7/15).
- H5 (incydentowa, te-zdarzenia wg odst. 2/3 prereg): **NIEPOTWIERDZONA — 10/11**
  (fail: legal stealth).

## Koszt Runpod (runda R17 + domknięcie R15)

- Pod r17-fusion (A40, EU-SE-1, $0.59/h): ponowne przeliczenie syntetyczne ~1h
  + ~1.8h bezczynności ≈ **$1.7**. Zakończony po pobraniu wyników.
- Łącznie runda fuzji (R15 od 1.12 + R17): ~35h A40 + powtórki po OOM ≈ **$21**
  (budżet F1: do $10 ponad wydane — wykorzystane ~$1.7, w ramach).

## TODO-AUTOR

1. **Zenodo**: nowa wersja rekordu (ten sam concept DOI) — dodać: r15_*.csv,
   r15_real_*.csv, werdykty, dumpy oof, skrypty fuzji, R15_PREREG.md/R15_RESULTS.md,
   R17_CHANGES.md. Do tego czasu tekst wskazuje, co jest w v1 (data availability).
2. **Tytuł/podtytuł** — czy obejmują fuzję? Propozycje (NIE zmienione samodzielnie):
   a) „Lateral Phishing as a Violation of the Communication Graph: Cascade
      Dynamics, Detector Fusion, and Leak-Aware Evaluation"
   b) zostawić bez zmian (fuzja jako wynik sekcyjny, nie teza).
3. ~~Highlight wymieniony~~ ROZSTRZYGNIĘTE (3.12, decyzja autora): przywrócony punkt
   o rytmie-wyroczni; fuzja NIE w highlights (wynik sekcyjny, H3 niepotwierdzona).

## Korekta 19.12.2026: H5 = 9/11 (nie 10/11)

Przy sprawdzaniu powtarzalności archiwum Zenodo v2 `r15_analysis.py` uruchomiony na
dumpach `scores/stealth_oof_*` z tego repozytorium dał inne wartości H5 w czterech
wierszach `stealth` (K=2, 3, 5, 999) niż zapisany wcześniej `r15_verdicts.csv`.
Kolumny H3 i H4 są identyczne, `tab_fusion`/`tab_incident` i `a_incident.csv` też.
Prawdopodobna przyczyna: dumpy stealth zostały wygenerowane ponownie w R17 (mają kolumny
`score_fusion_week`), a werdyktów H5 nie przeliczono. `r15_verdicts.csv` przeliczony;
H5 **NIEPOTWIERDZONA — 9/11**: fail w legal stealth (d=+0.049, CI [+0.022,+0.078])
i stealth K=5 (d=+0.063, CI [+0.008,+0.117]; kontekst 21.5% vs fuzja 15.1% kampanii
przy budżecie 1/1000). Tekst A (sec:r-fusion) poprawiony. Wcześniejsze wpisy „H5 10/11”
w tym pliku i w R15_RESULTS.md pozostawione jako zapis historyczny.
