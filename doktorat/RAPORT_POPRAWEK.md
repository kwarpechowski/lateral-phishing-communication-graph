# RAPORT POPRAWEK (gałąź rozprawa-poprawki, 18.12.2026)

Naprawa wg listy recenzji z 18.12.2026 (commit adee8fb). Kompilacja: `tectonic main.tex` rc=0,
100 stron, 0 niezdefiniowanych odwołań/cytowań. Czerwone elementy nietknięte (zweryfikowane
treściowo; numery linii przesunięte przez edycje).

## Etap 0 — Inwentaryzacja ✅
- Znaki sterujące: tabulator w `\texttt{GroupKFold}` (rozdz. 4:739) i CR w `sek.~\ref{sec:k-fuzja}`
  (rozdz. 4:853) naprawione; `grep -nP '[\t\r]'` = 0.
- `_czerwone_przed.txt` zapisany.

## Etap 1 — Jedno źródło liczb ✅ (częściowo)
- `tools/make_numbers.py` → `liczby.tex` (70 makr z CSV: rozdz. 4 kaskada, rozdz. 5 CI,
  rozdz. 6 net ASR + detekcja); `\input{liczby}` w preambule.
- `tools/check_numbers.py`: lista ręcznych ułamków w streszczeniu/1/7/8 — streszczenie
  przepisane (PONIŻEJ), pozostałe rozdz. 1/7/8 w toku (do pełnej makroizacji — patrz
  „Pozostało").
- Rys. 4.2 przegenerowany: `tools/plot_fig_stealth_pl.py` (polskie etykiety, tytuł bez
  twierdzeń, wariant emp = tab. 4.2); podpis ujednolicony z danymi (0,49→0,59 COMPA).

## Etap 2 — Rozdział 4 ✅
- Tab. 4.2: dodana kolumna kontekstu ręcznego (z CSV emp); podpis zgodny (wyrocznia
  0,77–0,79, K=2 prowadzi kontekst ręczny).
- Akapit „Panel baseline'ów" ujednolicony z `cb_hopper_stealth.csv` (K=1: hopper/ręczny
  0,66; hopper degraduje w środkowym zakresie 0,66→0,58, wraca przy blast 0,82; temporalny
  0,63–0,85, prowadzi od K=2); podpis bez „R11/A5".
- Fuzja: „kontekst osiąga 0,99" → COMPA (detektor wolumetryczny); definicje H3–H5 z
  prerejestracji (`R15_PREREG.md`); odesłanie „tab. S9" → paczka reprodukcyjna
  (`r15_summary_auc.csv` etc.).
- „Operacyjna definicja skuteczności": tasowanie nie porusza modelu (0,81→0,81), komponent
  porządku wydziela permutacja (CollegeMsg blast 0,90→0,66).
- Podsumowanie RQ1: przewaga warunkowana gęstością tła (wyjątek blast CollegeMsg);
  rhythm-only estymowany na poziomie losowym przy K=1; szum etykiet 0,70→0,58 (z
  `cb_labelnoise.csv`).
- „trafionych" → „otrzymujących pocztę" (5 wystąpień); akapit o obserwowalności cech fali
  (bez etykiet, `_features`).
- Budżet strojenia: zerowy (stałe w `exp_cascade.py`: DIM=24, EPOCHS=200).

## Etap 3 — Rozdział 5 ✅
- RQ3: „mieszanka domyślna — fuzja warstw bez rytmu" (tab. m-inv1) — nazwanie wprost.
- Akapit „co wynika z konstrukcji generatora": FP 1,00→0,00 z definicji; Enron bez OSINT
  nie testuje T1(b); wartość = filtr fałszywych alarmów (zimne BEC 0,06@1%, Susc=1,00).
- 5.9: rozdzielenie look-ahead (profil widzi okres testowy — potwierdzone w
  `exp_enron_temporal_split.py`, wariant leaky) od cechy definiującej etykietę; 0,03 = 3×FPR
  jako artefakt konwencji budżetu, AUC 0,75 = ranking nietknięty; osadzenie w temporal
  snooping (Arp i in.).
- 8.1: „najważniejsze odkrycie" → pomiar rozmiaru zawyżenia.
- Zügner → zhang2019poisoning/you2023mass (trucie korpusu i osadzeń).

## Etap 4 — Rozdział 6 ✅
- Tytuły bez metafor („wyprowadza fakturę", „faktura za zero", „drukuje" — usunięte).
- Nowa tab. `kg-asr`: net ASR (sędzia, 5 ziaren, CI) m=1..4, oba korpusy + baseline
  czysty + górna granica text-match z f100.
- Kappa Cohena sędziego: NQ κ=1,00, HP κ=0,68 (`tools/judge_kappa.py`); zastrzeżenie
  potrójnej roli GLM.
- 6.4 jako kontrola zgodna ze stw. prop:fab(i).
- 6.8: r=0,994 z ostrzeżeniem o pozornej korelacji ilorazów (wspólny mianownik σ);
  akapit „Wkład autora" z markerem **magenta** (potwierdzenie zakresu).
- landskap → krajobraz.

## Etap 5 — Rozdział 3 (matematyka) ✅
- Tw. look-ahead: czysto egzystencjalne; konstrukcja z A_s(b) niezależnym od historii
  (przeszłość nic nie mówi o bieżącym okresie — D przyczynowy), φ liczy strumień okresu
  bieżącego; dowód (a)/(b)/(c) brak nietrywialnego ograniczenia; uwaga o dwóch mechanizmach.
- Lemat KS (był fałszywy): przepisany — detektory monotoniczne w odstępie,
  |AUC−½| ≤ D_KS (tożsamość Mann–Whitneya), AUC_opt ≥ ½+TV/2 ≥ ½+D_KS/2; Θ(D_KS)
  nie zachodzi; „dwuprobowy test KS" → „odległość Kołmogorowa–Smirnowa".
- Tw. iniekcji osłabione: tylko składowa odstępów, detektory monotoniczne, inne brzegi
  (pora dnia, burst, stopnie) niedopasowane.
- Nowa definicja „cechy definiującej etykietę" + stwierdzenie z dowodem (3.2); literówka
  „definujące" naprawiona.
- prop:shuffle → obserwacja (D∘σ → opis słowny; ograniczenie z góry wrażliwości
  porządkowej).
- Środowisko `observation` dodane do preambuły.

## Etap 6 — Rama ✅ (streszczenie + częściowo ramowe)
- Streszczenie PL/EN: usunięte „temporal GNN, AUC 0,87"; T1(a) warunkowane gęstością tła;
  multiplex = filtr fałszywych alarmów; trzy mechanizmy wycieku + jedno źródło zaniżenia;
  T3: net ASR pod sędzią + „≥90%" tylko jako górna granica text-match; klaster rozdziela
  się w rankingu, nie w punkcie 1% FPR; replikacja drugim pipeline.
- „Cztery mechanizmy wycieku" → „trzy + źródło zaniżenia" (1.5, 1.7).

## Etap 7 — Literatura ⚠️ (częściowo)
- Dodane wpisy bib: kaufman2012leakage, kapoor2023leakage, poursafaei2022towards,
  huang2023tgb, ho2017detecting, xiang2024robustrag, gu2024lightrag (metadane do
  weryfikacji autora — patrz niżej).
- **Pozostało**: rozmieszczenie dyskusji w 2.2/2.4/2.5/2.6/3 (akapity o metodzie przeglądu,
  temporal snooping w 2.6 — zaczątkiem jest cyl w 5.9), tabela „mechanizm → literatura →
  wkład" w rozdz. 3, „Tematyczne sieci grafowe" → „Grafowe sieci neuronowe" (s. 23).

## Etap 8 — Bibliografia ⚠️ (znane błędy naprawione)
- toutanova2015fb15k: dwójka autorów (wymyśleni współautorzy usunięci), CVSC 2015,
  s. 57–66, DOI.
- zou2024poisonedrag → USENIX Security 2025.
- gusarov2025veritycypher: tytuł v1 (Multi-Agent GraphRAG...), nota o wersji.
- gu2024lightrag: LightRAG cytowany poprawnie w rozdz. 6 (był han2025graphrag = przegląd).
- **Pozostało**: pełna weryfikacja ~88 kluczy w sieci + `verify_bib_report.md` (dziś
  nieaktualny); nowe wpisy z etapu 7 wymagają potwierdzenia metadanych.

## Etap 9 — Język ✅
- 25 literówek z listy naprawionych skryptowo (ryżorem, domykają, indukcyjny, ręczny,
  prawdopodobieństwo, pomiarem, „co znacza" → „co oznacza", „pustka każde okno" →
  „opróżnia każde okno" itd.); „zawieszenia" → „zawyżenia" w 7.1; tw./wtw. → stw. przy
  stwierdzeniach; „trafionych" → „otrzymujących pocztę"; landskap → krajobraz;
  „sygnał mieszka" → język opisowy (4 wystąpienia).
- **Pozostało**: pełny „Słowniczek terminów" po liście skrótów (harness→środowisko
  zastosowane punktowo; pełna konsekwencja anglicyzmów w rozdz. 3–6 do przejrzenia),
  „korroboracja/koroboracja" — ujednolicenie po decyzji słownikowej, raport_jezykowy_pllum.md
  do pełnego przeglądu.

## Etap 10 — DECYZJE.md ✅
Zapisane 7 decyzji (tytuł/zakres — rekomendacja B; tytuł rozdz. 5; forma ustawowa;
załączniki manuskryptów; oświadczenia; data; wkład w 6.8).

## Etap 11 — Weryfikacja ✅
- Build rc=0, 100 stron, 0× `??`, 0 znaków sterujących.
- Czerwone elementy: treść identyczna z `_czerwone_przed.txt` (numery linii przesunięte).
- Oznaczenia wewnętrzne: R8/R9/R11/TDSC/harness/uprząż/S9 usunięte z tekstu (zostaje 1
  wystąpienie w komentarzu %% — dozwolone).

## Markery magenta (2)
1. Rozdz. 6.8, „Wkład autora w tej sekcji" — potwierdzenie zakresu wkładu własnego vs
   współautorzy (kuras2026seed/convergence).
2. (wskazany w DECYZJE.md, do wstawienia po decyzji autora) — formalne oświadczenia ALK.

## Czego NIE udało się zrobić (do dokończenia)
1. Pełna makroizacja liczb w rozdz. 1/7/8 (make_numbers ma 70 makr; handlowe ułamki w 1/7/8
   wciąż ręczne — `tools/check_numbers.py` wypisuje je jako listę do przejrzenia; liczby
   w tabelach 4.1–4.7 i 5.2–5.6 zweryfikowane z CSV tylko w punktach flagowanych recenzją).
2. Etap 7: rozmieszczenie nowej literatury w rozdz. 2/3 + tabela mechanizm→literatura→wkład.
3. Etap 8: weryfikacja wszystkich ~88 kluczy w sieci; raport verify_bib_report.md do
   regeneracji; nowe wpisy bib z etapu 7 z metadanymi „do potwierdzenia".
4. Etap 6 reszta: 1.4 (RQ jako przewidywania), 1.7 (TL;DR), 2.7 (czwarta luka + „0,73→0,00"),
   7.1/7.3/7.4/7.5.1 (zasada kanału zapisu jako heurystyka; kontrprzykłady; „pomiar po
   selekcji"), 8.2 wkład (iv) bez „≥90%", 8.3 ziarna, korekta Holma dla kontrastów K.
5. Render PNG stron z rysunkami do kontroli wizualnej (rysunek 4.2 przegenerowany, ale
   kontrola wzrokowa tabel/rysunków po stronie autora).
