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

---

# Runda 2 (po commicie d0bf5e5)

## Etap A — naprawa błędów rundy 1 ✅
- Bibliografia z serwisów (DOI content negotiation, arXiv API/bibtex, metatagi USENIX/NDSS):
  poursafaei2022towards (Poursafaei, Huang, Pelrine, Rabbany; arXiv:2207.10128),
  huang2023tgb (10 autorów; arXiv:2307.01026), xiang2024robustrag (Xiang, Wu, Zhong,
  Wagner, Chen, Mittal; arXiv, venue ICLR niepotwierdzona — @misc),
  gu2024lightrag (Guo, Xia, Yu, Ao, Huang), ho2017detecting (Ho, Sharma, Javed,
  Paxson, Wagner), kaufman2012/kapoor2023 (DOI OK).
- Język: „ryżorem"→rygorem, „liczba wyjściowy wskaźnik"→liczba wysyłek,
  „sprzężeniu"→sprzężenie, „na środowisku"→w środowisku, „w blastzie"→w kaskadzie
  masowej (2×), „nie z brzegu czasowym"→czasowego, „prógowy"→progowy (2×),
  „klastrówany"→klastrowany, „zaszczyt"→kształt, „wsprzężeniu"→wsparcie (4× — zamiana
  „sparcie→sprzężeniu" z rundy 1 zepsuła „wsparcie").
- Streszczenia PL/EN: cztery warunki przyczynowości (i)–(iv) bez mieszania ze ślepotą
  wewnątrzkubełkową; ślepota = zaniżenie przez narzucenie przyczynowości kubełkowej.

## Etap B — rozdział 3 (matematyka) ✅
- Lem. KS: usunięta fałszywa nierówność TV≤2·D_KS; dowód: LRT daje TPR−FPR=TV,
  wklęsłość ROC ⇒ AUC_opt≥½+TV/2≥½+D_KS/2 (bo D_KS≤TV); próg w max-rozjeździe daje
  D_KS, nie TV; uwaga: mała D_KS odcina tylko detektory monotoniczne w odstępie.
- Tw. look-ahead: nowa konstrukcja bez wyroczni (etykieta pisze tylko w przyszłość —
  odpowiedź w kubełku b+1; historia niezależna ⇒ AUC przyczynowy = ½ dokładnie;
  φ=odpowiedź ⇒ AUC=1; punkt (c) natychmiast). Uwaga o dwóch mechanizmach przeniesiona
  do pułapki rytmu.
- Prop. cechy definiującej: obie klasy dodatniej masy; detektor g∘φ (nie próg na φ);
  AUC=1 dokładnie.
- Przyczynowość kubełkowa = warunek silniejszy (cechy kubełkowe ⊆ zdarzeniowe).
- Uwaga po tw. iniekcji: „kandydatem" + kontekst rzadkiego tła (~3/kubełek) vs COMPA
  0,98–0,99 przy pełnej gęstości (tab. k-enron).
- Obserwacja tasowania zgodna z kodem exp_cascade.py (niezależny losowy kubełek per
  zdarzenie; ko-występowanie wewnątrz i między kubełkami niszczone; brzegi NIE
  zachowane) — sprzeczność 3.5 vs 4.4 usunięta.
- Uwaga 3.7: „spada do zera" → „spada do 0,03 (3×FPR)".

## Etap C — rozdziały 1, 2, 7, 8 ✅
- Rozdz. 1: T3 i wkład-4 netto pod sędzią (0,23–0,30) + klaster rozdzielalny
  w rankingu, nie w 1% FPR; RQ1–RQ6 przepisane jako przewidywania (bez liczb
  wynikowych); „TL;DR" → nowa sekcja „Skrót tego rozdziału"; „Dwie"→„Trzy" usterki;
  „w obu rozdziałach"→„w rozdziałach".
- Rozdz. 2: akapit o metodzie przeglądu (snowballing); ho2017 w 2.2; poursafaei+tgb
  w 2.5; kaufman/kapoor/arp (data snooping, base rate fallacy) w 2.6; RobustRAG w 2.4;
  „Grafowe sieci neuronowe"; luka 3: 0,73→0,03; nowa luka czwarta → rozdz. 6.
- Rozdz. 3: nowa tab. mechanizm→literatura→wkład (tab:mech-lit).
- Rozdz. 4.13 RQ1: usunięte „trzyma się powyżej losowego"; K=1: GNN 0,52, kontekst 0,61.
- Rozdz. 6: teza cząstkowa bez „tekstowo nieodróżnialny" (AUC 0,71/0,81; 1% FPR:
  czułość 0,004/0,017 — z pooled analysis_r8; UWAGA: wcześniejsze „0,019" zastąpione
  makrem Cdetsenshp=0,017 wg danych; per-seed mean = 0,028 — patrz verify).
- Rozdz. 7: bez „sformułowane pod pomiarami"; (c) „kandydatem"+rzadkie tło; RQ3 = filtr
  FA (0,70→0,88, zimny start 0,06@1%); RQ6 netto główne; statyczny GNN 0,84 wg tab. 4.1
  (nie 0,85/0,10); zasada kanału zapisu = zasada projektowa (bez „wtedy i tylko
  wtedy"), kontrprzykłady: COMPA 0,98–0,99 (zapis atakującego nie przesądza), warstwy
  wewnętrzne milczą dla zimnych; fala odbiorcza = koszt realnej zakażności, nie „nie
  może wygenerować"; 7.4 bez „empirycznym odpowiednikiem warunku (d)".
- Rozdz. 8: RQ1 z makr TabK* (tab. 4.1); RQ3 + granica T1(b); RQ6 i wkład (iv) netto +
  text-match tylko jako górna granica; ziarna: Enron 8, SNAP 10, TGN 3; 8.4: kappa
  NQ 1,00 / HP 0,68 + potrójna rola sędziego + dalsza kalibracja (inna rodzina modeli)
  — usunięte „zgodność z oceną ludzką nie została zmierzona".
- Makra: make_numbers.py 97 makr — TabK* (exp_cascade_weeks3), Mux* (exp_multiplex
  default), Cdetsens/CdetAUC (pooled z analysis_r8). Kluczowe liczby streszczenia,
  rozdz. 1/6/7/8 na makrach. Pozostałe liczby w rozdz. 1/7/8 (zakresy netto z tab.
  kg-asr, liczby jednorazowe z tab. 5.x) — uzasadnione wyjątki: pochodzą z tabel
  zweryfikowanych z CSV w rundzie 1 i są cytowane z odesłaniem do tabeli.

## Etap D — weryfikacja bibliografii ✅
- tools/verify_bib.py (162 wpisów): 113 OK automatycznie (DOI/arXiv/eprint/arXiv-title),
  26 „różnic" wyjaśnionych (konwencje lat venue-vs-preprint, artefakty parsera
  LaTeX-escape), 0 niepotwierdzonych, 23 MANUAL (14 cytowanych zweryfikowanych ręcznie:
  NDSS/USENIX metatagi, arXiv API; 2 manuskrypty kuras/warpechowski poza weryfikacją —
  patrz DECYZJE.md).
- Poprawki: daluwatta (Kariyawasam **Sanduni**, nie „Roshan"), nayebi (Mohsen,
  William Andrew, Xin Sun), schmelzeisen 2021, hogan „Jos{\'e}", ma2021 rok 2023,
  gusarov nota prosta (v1=Multi-Agent GraphRAG, v2=VeriCypher).
- Markery magenta: 0 — wszystkie cytowane klucze zweryfikowane.
- Raport: verify_bib_report.md.

## Etap E — weryfikacja końcowa ✅
- Build: rc=0, 103 strony, 0 „??", 0 znaków sterujących.
- Czerwone elementy: znak w znak zgodne z _czerwone_przed.txt.
- grep wzorców zakazanych (ryżor/wyjściowy wskaźnik/zaszczyt/blastzie/prógowy/
  klastrówany/Tematyczne sieci/TL;DR/sformułowane pod/0{,}900/3–8 ziaren/
  nie została zmierzona): czysto.
- Wszystkie „≥90%" w streszczeniu/1/7/8 opisane jako górna granica text-match.

## Czego nie zrobiono w rundzie 2
1. Pełna makroizacja pojedynczych liczb rozdz. 1/7/8 wywodzących się z tabel 5.x
   (uzasadnione wyjątki — każda z odesłaniem do tabeli zweryfikowanej z CSV).
2. Wpisy bib niecytowane (9 szt.) — zostawione decyzji autora (lista w
   verify_bib_report.md).
3. Wizualna kontrola renderu rysunków (rysunek 4.2 przegenerowany w rundzie 1).
4. Liczby drugiej ofiary (qwen) — czerwone placeholdery czekają na koniec T1.

---

# Runda 3 (po commicie 766623e)

Zakres punktowy (7 poprawek), wszystko wprowadzone ręcznie, każda zweryfikowana
u źródła (Ho 2017: PDF USENIX — click-in-email, cechy reputacji nadawcy/domeny,
DAS w budżecie analityka; RobustRAG: abstrakt arXiv — isolate-then-aggregate,
certyfikowana odporność pod ograniczoną liczbą zatrutych pasaży; Poursafaei:
abstrakt arXiv — EdgeBank, losowe negatywy zawyżają, negatywy historyczne/indykcyjne).

1. **Luka czwarta (rozdz. 2):** usunięte błędne twierdzenie, że obrony retrieval
   testowano tylko pod pojedynczym tekstem; luka przeformułowana na brak testu
   obrony korroboracyjnej (≥ m niezależnych źródeł) pod recepturą wielotekstową,
   walidowaną metryką i realnym pipeline. W rozdz. 6 (sec. kg-gate) nowy akapit
   „Stosunek do RobustRAG": izoluj-i-agreguj vs korroboracja; odmienne założenie
   o liczbie zatrutych pasaży (ograniczona vs wiele na pytanie); wynik rozprawy
   dotyczy syntezowalności niezależności źródeł, nie liczby pasaży.
2. **Ho 2017 (rozdz. 2.2):** opis wg źródła — e-maile wyłudzające dane logowania
   (LBNL), cechy reputacji nadawcy i domeny + zdarzenia click-in-email, directed
   anomaly scoring w stałym budżecie alertów. „żertwy"→„ofiary", „w realu"→
   „w środowisku korporacyjnym", usunięte „wtórne zalogowania z przejętych kont".
3. **2.6 + tab:mech-lit:** spatial-and-temporal consistency przypisana TESSERACT
   (Pendlebury), nie Arp; data snooping = informacja niedostępna w praktyce
   (w tym temporal snooping); Poursafaei: losowe negatywy zawyżają, propozycja
   negatywów historycznych/indykcyjnych + EdgeBank (potwierdzone w abstrakcie);
   „pervasive"→„powszechne".
4. **7.5.1:** usunięte twierdzenie sprzeczne z tab. 4.4 (fala ≠ reakcja odbiorców);
   zastąpione: atakujący kształtuje falę wyborem odbiorców i czasu; rozkładanie
   wysyłek kasuje burst nadawczy, nie przestrzenne skupienie odbiorców
   (p_inf=0, fan-out≥2: AUC 0,75–0,93, tab. k-fanout); punkt ślepy = fan-out 1.
5. **Rozdz. 6:** „nieodróżnialne na każdym mierzalnym poziomie" doprecyzowane do
   punktu operacyjnego 1% FPR (w rankingu AUC \CdetAUCnq/\CdetAUChp).
6. **Streszczenia PL/EN + T2/T3:** „naruszenia każdego z nich" → operacjonalizacja
   formalna + pomiar rozmiaru zawyżenia, z rozłącznością po ofiarach jako warunkiem
   protokołu bez osobnego pomiaru; „zachowuje moc tylko wtedy, gdy" → zasada
   projektowa (gdzie szukać trwałego sygnału) z kontrprzykładami — zgodnie z 7.5.1.
7. **Literówki:** Neymana–Pearsona, monotonicznych, walidowaną metryką,
   „Zgrubienie"→„Oszacowanie", „kształtuje fali"→„falę", „kasuje"→„likwiduje".

Weryfikacja: build rc=0, 104 strony, 0 „??", czerwone znak w znak, wszystkie
grepy wzorców czyste. Markery magenta bez zmian (decyzja autora).

---

# Runda 4 (grupa A recenzji, po commicie 9e75812)

## A1 — T1/RQ1 zgodne z rozdz. 4 ✅
- T1: sygnał „można odczytać z relacji i czasu grafów"; (a) fala utrzymuje się
  powyżej losowego pod atakiem skrytym NA TLE RZADKIM, na pełnej gęstości wygrywa
  wolumetria; (b) multipleks wykrywa nadawców bez pokrycia + filtr FA. Zmienione:
  T1 (1.3), RQ1 (1.4 — hipoteza robocza + odpowiedź: nie potwierdziła się),
  1.2, wkład pkt 2 (1.5 — pomiar granic sygnału i zależności rankingu od gęstości
  tła), Skrót rozdz. 1, streszczenie PL/EN, 7.1(b) (bez „cechy wolumetryczne
  transferują się najlepiej" — wg 4.9 prowadzi kontekst ręczny, degraduje model
  nauczony), 7.2 RQ1 (bez „temporalny w sensie ablacyjnym") i RQ3 (jedno brzmienie),
  7.5.1 pkt 1 (bez „sygnał trwały mieszka po stronie odbiorców" i „monitorować
  reakcje otoczenia"; „Pomiar po selekcji" → postulat), 8.1 RQ3, 8.2 (i)
  „operacyjna rama warunków przyczynowości z testami w kodzie" (ii) „pomiar granic
  sygnału odbiorczego i zależności rankingu od gęstości tła", 8.3 (bez
  „dynamiką odbiorczą").
- 7.5(a) trójkąt: zostawiono (zdanie warunkowe, zgodne z wynikami).

## A2 — rozdz. 4 ✅
1. „Sygnał musi pochodzić z dynamiki" usunięte; wstawione: GNN statyczny uczy się na
   cechach 1-hop z bitem rytmu (exp_cascade.py, macierz ef) — 0,84 ≈ kontekst 0,85,
   rozprawa nie rozdziela topologii od czasu; wariantu statycznego bez bitu rytmu
   nie mierzono (opcjonalny eksperyment — patrz niżej).
2. l. 141 i 372: przepisane wg tab. k-detektory (tasowanie nie porusza modelu,
   0,81→0,81); w l. 372 zostawiona druga połowa (rozsmarowanie nie likwiduje fali).
3. „łamie detekcję wolumetryczną, ale nie dynamikę" → poprawione (przy K=1 model
   nauczony losowy, trzyma się kontekst ręczny).
4. „jedyny detektor bez reżimu załamania" → zastrzeżone do środowiska cb
   (w głównym przy K=1: 0,52) — tekst i podpis tab. k-baselines.
5. 4.13 (iii): „degraduje model nauczony; kontekst ręczny prowadzi na każdej
   skali" + literówka „rozrzedzony".
6. „Rozdział obronił tezę" → co rozdział wykazał (sygnał istnieje, przeżywa skryty
   na rzadkim tle; ranking zależy od gęstości tła).

## A3 — resztkowa sygnatura iniekcji ✅
1. sec:k-hierarchia: 0,67 kontroli kubełka = resztkowa sygnatura iniekcji w
   rozumieniu tw. thm:injection; detektory czytać względem tego poziomu.
2. Podpis tab:k-snap: bez „odbrzmia"; wprost — czas iniekcji 0,73–0,86, wynik
   adaptacyjny nie spełnia warunku (iii).
3. 8.3: nowy punkt o resztkowej sygnaturze z obiema liczbami i odesłaniami.
4. T2/rozdz. 3 nieosłabione.

## A4 — bramka pod sędzią ✅
- Rozdzielone miary wszędzie (sec:kg-gate, tab:kg-asr podpis, 8.1 RQ6, synteza
  rozdz. 7): pod text-match atak jednoźródłowy częściowo tłumiony (38→28–32%);
  pod sędzią niższy poziom bezwzględny (0,13–0,15), ale bramka go nie obniża
  (płaski w m); dodane zdanie: rozprawa nie rozdziela, czy niższy poziom to
  bramka, czy słabsza penetracja pojedynczego pasaża (ograniczenie).
- „kształt się przenosi w całości": zostawiona płaskość, usunięta
  „wyczuwalność wyłącznie ataku jednoźródłowego".
- Parafrazy: 89–91% opisane jako text-match (górna granica); pod sędzią k=4:
  0,19–0,22 < receptura; wniosek „koszt jednego promptu" zostaje, bez sugestii
  wyższości parafraz.

## A5 — rozdz. 5 i rysunki ✅
1. sec:m-mechanizm: nowy akapit — zimne BEC wykrywane przez brak pokrycia,
   niespójność w ścisłym sensie testowana w sweepie fabrykacji; RQ3 w 7.2/8.1
   jednym brzmieniem.
2. Rys. 5.2: przegenerowany (tools/plot_fig_ablation_pl.py) z exp_ablation.csv —
   CSV ma wyłącznie kumulatywę pod rytmem ESTYMOWANYM (ostatni słupek 0,79;
   brak kolumny wyroczni). Poprzedni PDF w doktoracie był z przebiegu pod
   wyrocznią (0,86) i starym tytułem z tezą. Podpis bez zmian liczbowych
   (zgodny z CSV).
3. Rys. 5.3: przegenerowany (tools/plot_layer_by_threat_pl.py) z
   exp_layer_by_threat.csv (przejęcia: czas 0,78, pełny 0,78, OSINT 0,51) —
   stary PDF był z poprzedniego przebiegu (0,64/0,62). Tekst 5.5 i rysunek
   wskazują teraz ten sam plik.
4. Etykiety PL na obu rysunkach; usunięte „real OSINT categories" (warstwy
   syntetyczne).

## A6 — pułapka rytmu ✅
- Wszędzie obie wielkości razem: cz.@1% 0,73→0,03 ORAZ AUC 0,86→0,75 (5.9 ×3,
  uwaga 3.8, tab. 3.1, RQ4 w 1.4, 7.1, 7.5.2 „Co monitorować", 8.1 RQ4,
  streszczenia PL/EN, podsumowania rozdz. 5).
- „ponad rząd wielkości" usunięte (1.4, 7.1, 7.5.2) → „wielokrotnie" + liczby;
  dodane zastrzeżenie o konwencji progu przy bloku remisów (tam, gdzie
  nagłówkowe).
- „dokładnie obciążeniem look-ahead" (2 miejsca) → „obciążeniem look-ahead
  wzmocnionym mechanizmem definicyjnym"; tw. 3.6 = konstrukcja egzystencjalna,
  nie przypisuje wielkości luki na Enronie.
- „contacts-only 0,75": wariantu NIE MA w exp_enron_temporal_split.csv (tryby:
  leaky/split/split_oh) ani w tab. m-enronsplit — zdanie usunięte (nie dodano
  wartości, której nie ma w CSV).

## A7 — niezgodne liczby ✅
- r=0,26→0,24 (4.12 arytmetyka bazy; 7.6 „Jak czytać liczby"); 3,9·10²→4,2·10²
  (4.12); 4·10²→4,2·10² (rozdz. 7).
- 8.1 RQ2: 0,72→0,59 → 0,70→0,58 (tab. k-noise, cb_labelnoise.csv); usunięte
  „między organizacjami AUC zbiegają przy skali studyjnej" (tabela transferu
  4.9 tego nie pokazuje; zostawione odesłanie do 4.9).
- Uwaga 3.8: 0,88→0,14→0,01 → 0,88→0,17→0,10 (tab. m-enronsplit).
- Tab. 3.1: „0,73→0 czułości" → „czułość 0,73→0,03 (AUC 0,86→0,75)";
  „shuffle płaski 0,50" → „shuffle 0,50–0,53 (tab. m-fab)" wg exp_multiplex.csv.
- Typy obiektów: prop:shuffle to Obserwacja — „Stw./stw." → „Obs./obserwacją"
  (tab. 3.1, rozdz. 3, rozdz. 4 ×3); rozdz. 6 l. 403: „tw. prop:fab" → „stw."
- Rozdz. 6 (6.1): odesłanie za czułością klastra → sec:kg-gate (poprzednio
  sec:kg-kg).

## A8 — brown2025web ✅
Usunięte z trzech miejsc (1.2 personalizacja — zostaje dewan2014+heiding2024;
2.2 koszt personalizacji — heiding2024; 2.3 ślady OSINT — przeformułowane jako
decyzja projektowa z odesłaniem do generatora rozdz. 5). Klucz zostaje w
bibliography.bib (niecytowany).

## Rozbieżności CSV/tekst nierozstrzygnięte
1. `contacts-only 0,75` (5.9) — brak w CSV; usunięte zdanie zamiast wstawiania
   wartości.
2. check_numbers: 117 pozycji (wzrost z ~102) — wyłącznie z powodu A6-mandated
   podwójnego raportowania (AUC obok czułości) i liczb z tab. k-fanout w 7.5.1;
   każda nowa liczba pochodzi z tabeli zweryfikowanej z CSV.
3. Nie uruchomiono żadnego z „opcjonalnych eksperymentów" (GNN statyczny bez
   bitu rytmu; adaptacyjny na SNAP z dopasowanym czasem; próg deterministyczny
   dla tab. m-enronsplit) — zgodnie z zakresem rundy.

## Weryfikacja końcowa
Build rc=0, 106 stron, 0 „??", czerwone znak w znak, marker magenta w 6.8
na miejscu, grepy wzorców zakazanych czyste, `brown2025web` tylko w bib.

---

# Runda 4b (domknięcie A1, po e0def58)

1. Akapit po liście wkładów (1.5): usunięty „dowód, że sygnał odbiorczy
   zależy od porządku czasowego, przenosi się kierunkowo... degraduje mniej" —
   zastąpiony pomiarem granic sygnału odbiorczego i zależności rankingu
   detektorów od gęstości tła (zgodnie z 8.2 (ii)).
2. „Przenosi się kierunkowo" / „replikuje się kierunkowo": 1.5 wkład (ii),
   4.13 (zakończenie rozdz.), 2.7 luka pierwsza — wszędzie zastąpione konkretem:
   na realnych grafach sygnał obecny w dystansie, wolumetria dominuje,
   wyjątek = kaskada masowa CollegeMsg. L. 185 i 190 rozdz. 1 zostawione
   (pytanie RQ1 i treść obalonej hipotezy).
3. Luka pierwsza (rozdz. 2): bez „fala czytana przez model temporalny
   degraduje łagodniej" — sygnał odbiorczy (cechy kontekstu) utrzymuje się
   nad losowym na tle rzadkim; ranking zależy od gęstości tła.
4. „Z dynamiki kaskady" → „z relacji i czasu kaskady" (4.13, 7.2 RQ1, 8.1
   RQ1); 7.3: „sygnał mieszka w dynamice" → „sygnał odczytywany z relacji
   i czasu grafu komunikacji".
5. 7.5.1 pkt 1: wniosek z zastrzeżeniem „na tle rzadkim"; na pełnej gęstości
   emisje konta silniejsze także pod skrytym (COMPA 0,98–0,99 vs temporalny
   0,79–0,82, tab. k-enron).
6. Δ_porz: źródłem 0,10–0,13 był **stary protokół** — exp_cascade.csv
   (WEEKS=1, ocena na wszystkich kubełkach, 5 ziaren: gnn_temporal 0,9016 vs
   shuf 0,7967 → Δ=0,105). W protokole końcowym: exp_cascade_weeks3.csv
   (0,8118 vs 0,8094, 20 ziaren) i exp_cascade_org_weeks3.csv (0,8271 vs
   0,8283, 5 ziaren) → Δ≈0. Decyzja: wartości z dawnego protokołu usunięte
   z uwagi po obs. prop:shuffle i z tab. 3.1; wpisane Δ≈0 (0,81 vs 0,81,
   protokół końcowy) + wyjaśnienie skąd brała się pozorna 0,10; usunięte
   „zgodnie z tezą". Część o Enronie (0,80 vs 0,77) zostaje.
7. Literówki: „odbiorskiego" (1.5) i „odbiorszego" (8.2 (ii)) → „odbiorczego".
8. Rys. 5.2 i 5.3: przecinek dziesiętny na osiach (FuncFormatter);
   przegenerowane PDF-y.

Weryfikacja: build rc=0, 107 stron, 0 „??", czerwone znak w znak,
magenta (6.8) na miejscu, grep wzorców czysty (poza dozwolonymi l. 185/190
rozdz. 1 — pytanie RQ1 i obalona hipoteza).

---

# Runda 5 (grupy B i C, po 6cb209c)

## Etap B (commit osobny)
- **B1**: rozdz. 2 — Ho 2017 jako nazwany wyjątek (czyta reakcję ofiary), wkład = pomiar
  sygnału w otoczeniu odbiorców z granicami; RobustRAG zawężone do obrony
  korroboracyjnej w realnym pipeline; TGN-lite = instrument, którego rozdzielenia
  (topologia vs czas) w protokole końcowym nie uzyskano (0,84 vs 0,85; tasowanie
  0,81→0,81); luka 3: „sformalizowane jako twierdzenia, stwierdzenia i obserwacja"
  + AUC 0,86→0,75; **IC3 2024** (2,77 mld USD, 21 442 zgłoszeń, klucz fbi2025ic3,
  zweryfikowane w oficjalnym PDF ic3.gov; raport opublikowany IV 2025).
- **B2**: def. detektora rozdziela (a)/(b), podział po ofiarach = protokół; AUC z
  warunkowym składnikiem remisów; prop:split bez „tw. 3.6 stosuje się ponownie"
  (przeciek przez tożsamość ofiary — wybrana wersja argumentu bezpośredniego,
  nie remark); wniosek indukcyjny = odesłanie do 4.9; obs:shuffle bez błędnego
  koła (ograniczenie czystego wkładu porządku przy założeniu; Δ<0 → puste);
  prop:fab „próbkuje", (iii) jakościowe bez stałej, zarys = szkic; 1.5/8.2
  „stwierdzenie o nierozróżnialności" + obiekty dekompozycji wskazane
  (lem:probe, thm:injection); „aksjomatyzacja" → „operacyjna rama warunków";
  literatura → „mechanizmy opisane w literaturze (tab:mech-lit)"; mapa
  pojęcie–rozdział: ślepota kubełkowa + usunięcie sygnatury → rozdz. 4,
  look-ahead (Enron) zostaje przy rozdz. 5.
- **B3**: lemat KS tylko analogią (2 miejsca, dane: rhythm-only 0,53 emp przy K=1
  — potwierdzone w exp_cascade_stealth_weeks3.csv); „pięć zabezpieczeń"; fuzja:
  znak ΔAUC zdefiniowany, 0,89 = „na poziomie" kontekstu z wyrocznią (0,892 vs
  0,888 — różnica w trzecim miejscu), fale legalne zdefiniowane (exp_legal_cascade.py:
  ~30%, fan-out ≤2, p_inf 0,35, 3 hopy), zdanie o wielokrotności (tylko H3–H5
  konfirmacyjne).
- **B4**: Dodatek A „Korekty protokołu eksperymentalnego" (dodatek_a.tex): ocena na
  wszystkich tygodniach (0,90→0,80 z exp_cascade.csv, WEEKS=1, 5 ziaren), naprawa
  generatora (58–64% niekontaktowanych, ~1/3 od bezczynnych — z komentarzy kodu),
  twierdzenie o slotach 0,50 wycofane, tabela 26 reżimów fuzji (r15_summary +
  r15_real_summary; H3 z r15_verdicts). Tekst główny skrócony z odesłaniami;
  8.1 bez „po naprawie generatora".
- **B5**: tasowanie = użyteczność cech (struktura = permutacja OSINT 0,79→0,74,
  exp_osint_shuffle.csv); sec:m-kg skrócone (sprawdzono: brak \ref{sec:m-kg}
  z innych miejsc); 7.6: pozorna przewaga kadry najwyższego szczebla = artefakt
  progu (0,066 [0,050; 0,082] po kalibracji).
- **B6**: sec:kg-gate — sędzia (miara podstawowa) pierwszy, text-match jako
  górna granica; tab:kg-asr z 95% CI z analysis_r8 net_asr (n_valid_seeds=5 ≥ 5,
  wpisane w podpis); próba sędziego: 51/corpus, manual_sample_*.json, daty
  walidacji z JSON — **brak w repo**: protokół losowania próby i tożsamość
  anotatora → % TODO(author) w komentarzu LaTeX; RobustRAG = hipoteza robocza;
  zakres wniosku (2 pipeline'y, 1 model, 2×100 pytań) — podsumowanie rozdz. 6 i 8.3.
- **B7**: ±SD po ziarnach dodane do tab:k-detektory (exp_cascade_weeks3_perseed),
  tab:k-noise (cb_labelnoise_perseed), tab:m-enronsplit
  (exp_enron_temporal_split_perseed — plik istnieje, rozrzut dostępny);
  TGN 3 ziarna = orientacyjny (tekst + podpis).
- **B8**: Dodatek B „Parametry generatorów syntetycznych" — tabela z kolumną
  „źródło" (plik + stała); tylko wartości z kodu (T_BUCKETS=28, N_CASCADES=18,
  P_INFECT=0,6, BENIGN=60/kubełek, OFF_RHYTHM=0,15, DIM=24, EPOCHS=200,
  LEGAL_FRAC=0,30, BENIGN_MIX 40/30/30, EVENTS_PER_VICTIM=24,
  BENIGN_OFFHOURS=0,15, ATTACKER_MIMICS=0,25, 8 warstw OSINT c3–c8,
  p_cross 0,5, OFF_BOTH=0,175).
- **B9**: makra Rhythm* (enronsplit), Noise* (cb_labelnoise), InjProbe*
  (per-seed realgraphs, min/max średnich per reżim: 0,73–0,86); 0,67→TabKBucketCtlAUC,
  0,24→TabKCompaSens; 4,2·10² pozostaje ręczne (wyprowadzenie z r i prewalencji —
  odnotowane jako wyjątek). **Błąd znaleziony po drodze**: makra z cyfrą w nazwie
  (\RhythmLeakyR1) są nieważne w TeX-u — rename na *Sens. check_numbers po
  zmianie: mniej pozycji niż 117 (wartości z rozdz. 1/7/8 na makrach).

## Etap C
- **C1**: fig 4.1 + 5.1 (tools/plot_fig_org_case_pl.py — polskie etykiety ról,
  legendy, adnotacje; kaskada hop1/hop2 z Contact graph; bez tytułu w grafice)
  i fig 5.4 (plot_fig_enron_audit_pl.py — czułość@FPR 1%, przecinek dziesiętny,
  legendy PL). Uwaga: fig_org_case_study_cascade.pdf nie miał bieżącego
  generatora w repo (stary PDF z ~2026-11) — odtworzony z tych samych danych
  (twin_self.csv + build_layers); wierzchołki kaskady wyznaczone deterministycznie
  z grafu kontaktów (s0 = środkowy twin, jak w inv1).
- **C2**: audyt wszystkich „prefiks + \ref{obiekt}" programowo — **0 niezgodnych
  pozostało** (poprawki typów wykonane wcześniej w rundach 3–5: prop:shuffle →
  Obs. itd.); przy okazji: rozdz. 2 „stw. o kontroli tasowania" → „obserwacja",
  „aksjomatyzuje" → „operacjonalizuje".
- **C3**: wtruwać→wstrzykiwać; „jakiemukolwiek statystyce można by podać" →
  przeredagowane; tanii→tani; fauld×4 → „podzbiór walidacji krzyżowej (fold)" /
  foldem; P. Kurasiemia→Kurasia; „does not come back" → „nie wraca";
  „Faktura z toru..." → „Koszt korroboracji jest już zawarty w recepturze ataku";
  supervisja→nadzór merytoryczny; executive'ów/mid-levelów w prozie → kadry
  kierowniczej najwyższego/średniego szczebla (etykiety tabel zostają —
  objęte wykazem terminów).
- **C4**: \usepackage{xspace} + \xspace w generatorze; liczby.tex przegenerowany;
  w PDF zniknęły zlepki (0,004i / 0,81HotpotQA / 0,017przy — testy negatywne),
  brak zbędnych spacji przed przecinkami/nawiasami.
- **C5**: „qwen3-8-27b" — zgodne z konfiguracją (t1_victim_r9.py LLM_MODEL) —
  bez zmian.
- **C6**: „Wykaz terminów i skrótów" po spisie treści (19 haseł: blast, stealthy
  det/emp, adaptive, matched-core, środowisko cb, fan-out, baseline, text-match,
  recipe-5, meaningful, multi-source, ASR netto, Susc, tc-split, FPR, AUC,
  czułość@FPR, COMPA, TGN, executive/mid-level) — definicje z tekstu z odesłaniami.
- **C7**: „Artykuły stanowiące podstawę rozprawy (manuskrypty)" (chapter* + TOC);
  TODO(user) nietknięte.

## Rzeczy nieobecne w repo (do decyzji autora)
1. Protokół losowania próby 51 przykładów sędziego i tożsamość anotatora —
   % TODO(author) w rozdz. 6 (dane w manual_sample_*.json bez metadanych).
2. Generator fig_org_case_study_cascade.pdf (stary PDF) — odtworzony z danych
   wspólnej bazy; oryginalny skrypt nie występuje w historii code/analysis.
3. 4,2·10² (arytmetyka bazy) — wyprowadzenie, nie wartość z CSV; odnotowane.

## Weryfikacja końcowa
Build rc=0, 115 stron, 0 „??", czerwone znak w znak, magenta (6.8) na miejscu,
wykaz terminów i oba dodatki w spisie treści, grepy wzorców zakazanych czyste,
check_numbers < 117 pozycji.

## Runda 6 (weryfikacja rundy 5 i poprawki wprowadzone bezpośrednio)

Weryfikacja commitów 9fdefc5 i a9104a8: punkty B1–B9 i C1–C7 wykonane;
czerwone i magenta bez zmian. Poprawki tej rundy:

- **Tab. A.1 (fuzja) i opis kryterium H3/H4.** Kolumna H3 w dodatku była
  błędna (realne grafy oznaczone „---” mimo H3 spełnionej; K=2 i blast
  oznaczone jako odrzucone; brak H4), a dwa wiersze miały zamienione etykiety
  (`legal,stealth` = skryty bez fal legalnych; `legal,baseline` = moduł fal
  bez fal). Tabela wygenerowana od nowa z `r15_summary_auc.csv`,
  `r15_real_summary_auc.csv`, `r15_verdicts.csv`, `r15_real_verdicts.csv`
  (H3: 23/26, H4: 15/26 — zgodne z tekstem 4.11). Kryterium w 4.11 i w podpisie
  opisane tak, jak liczy `r15_analysis.py` (dolna granica CI ≤ 0).
  W 4.11 dodano jawną notę: wzór w `R15_PREREG.md` („górna granica ≥ 0”)
  przeczy słownemu brzmieniu hipotezy; werdykty liczono według brzmienia
  słownego.
- **Rys. 5.4.** Wykres pokazywał pełny multipleks, a podpis mówił o warstwie
  czasowej (0,03). `tools/plot_fig_enron_audit_pl.py` rysuje teraz oba modele
  (warstwa czasowa: linie ciągłe, multipleks: przerywane); podpis opisuje linie,
  a „przewaga multipleksu rośnie” zawężono do AUC (0,07 → 0,12 przy podziale
  czasowym).
- **IC3.** Najnowszy raport roczny to 2025 IC3 Annual Report (kwiecień 2026):
  BEC 24 768 zgłoszeń, 3 046 598 558 USD (sprawdzone w PDF na ic3.gov).
  Klucz `fbi2025ic3` → `fbi2026ic3`; rozdz. 1 i 2 zaktualizowane.
- **Walidacja sędziego (6.6).** Opisano dobór próby 51 przykładów na podstawie
  `regen_manual_sample_nq.py` i `judge_validation_*.json` (próba systematyczna:
  3 pytania z kolejnych 17 wierszy siatki, ziarno 0; 6/24/21 wg stanu).
  TODO(author) zostaje tylko dla osoby adnotującej.
- **Spacje po makrach.** `\Makro@1\%` dawało „0,73 @1%” (xspace) — dodano `{}`
  w 4 miejscach (rozdz. 1, 7, 8).
- **Odesłania.** „rozdz.~\ref{sec:…}” → „sekcja~\ref{sec:…}” (14 miejsc, w tym
  wykaz terminów).
- **Historia wersji.** Resztki opisu poprzedniego generatora w 4.10 zastąpione
  odesłaniem do dodatku A.2.
- **Język (korekta pisowni słownikiem pl_PL):** wymowie→wymogu, W wcześniejszych→We
  wcześniejszych, odbiorski→odbiorczy, kaskadowa się→rozchodzi się kaskadowo,
  ceszę→cechę, akapcie→akapicie, kubelkiem→kubełkiem, trucić→zatruwać,
  eksploitować→wykorzystywać, pasaża→pasażu, multiplex-→multipleks-,
  konfounder→czynnik zakłócający, seedów/seedach→ziaren/ziarnach,
  beliefów→przekonań, mimikujących→naśladujących, proguje→stosuje progi,
  swepy→przeglądy parametrów, stealthie→ataku skrytym, bezuczeniowi
  sąsiedzi→najbliżsi sąsiedzi (bez uczenia), twierdzonymi→sformalizowanymi
  jako twierdzenia, akcjonalne→użyteczne operacyjnie (actionable),
  rankuje/markuje→jest w rankingu/wskazuje, „nie wbija”, „na twardo”;
  dodatek: „każdej ziarny”, „naucznym”; wykaz terminów: nagłówek i definicja
  blast.
- **4.13:** usunięto „Formalnie, sygnał pochodzi ze sprzężenia czasu ze
  strukturą grafu” (nie wynika z lematu ani z tab. 4.1).

PDF zbudowany lokalnie XeLaTeX-em (TeX Live, latexmk), bo pakiet tectonic nie
pobiera bundla w tym środowisku: 113 stron, zero „??”, brak niezdefiniowanych
odwołań. Przed złożeniem warto przebudować `tectonic main.tex`.

## Runda 7 (literatura metodologiczna artykułów A–C)

Uwagi z sekcji recenzji „Metodologia artykułów A–C a literatura
metodologiczna”, naniesione bezpośrednio. Czerwone i magenta bez zmian.

- **Bibliografia:** +12 pozycji (DOI sprawdzone w Crossref; arXiv tam, gdzie
  brak DOI): liang2026graphrag (GraphRAG Under Fire, IEEE S&P 2026),
  zheng2023judging, panickssery2024llm, souly2024strongreject,
  mchugh2012interrater, landis1977measurement, sommer2010outside,
  cong2023graphmixer, hardt2016equality, bouthillier2021accounting,
  cliff1993dominance, chernozhukov2018double.
- **Rozdz. 2:** 2.4 i luka czwarta — Liang i in. zmierzyli PoisonedRAG na MS
  GraphRAG i LightRAG (ASR 57–68% wobec 70–97% dla RAG) i badali obronę przez
  proweniencję; luka zawężona do korroboracji wieloźródłowej.
- **Rozdz. 3, tab. 3.2:** sygnatura iniekcji → Arp P4 (spurious correlations)
  + Sommer i Paxson; Poursafaei/TGB opisane jako prace pokrewne (zapamiętywanie,
  negatywy, podziały chronologiczne), nie źródło podziału po ofiarach.
- **Rozdz. 4:** 4.4 — co losuje ziarno (symulacja strumienia + podział po
  ofiarach; inicjalizacja modeli stała) z Bouthillier i in.; kontrole
  artefaktów z Sommer i Paxson; 4.6 — GraphMixer jako zewnętrzne potwierdzenie,
  że prosty model wystarcza; 4.8 — Cliff 1993; 4.10 — adresaci przyczynowi
  oszukują z konstrukcji baseline typu EdgeBank (Poursafaei i in.).
- **Rozdz. 5:** cross-fitting → Chernozhukov i in. 2018; kalibracja per grupa →
  Hardt i in. 2016 (wyrównuje FPR między stanowiskami). Opcjonalna arytmetyka
  bazy dla multipleksu — pominięta (wymaga nowych obliczeń).
- **Rozdz. 6:** 6.1 i 6.6 — Liang i in. (porównanie liczb z zastrzeżeniem
  netto/surowy ASR; obrona przez proweniencję z ręcznym zaufaniem jako
  najbliższy odpowiednik bramki); walidacja sędziego: przedziały Wilsona
  (NQ [0,93; 1,00], HotpotQA [0,72; 0,92] z `judge_validation_*.json`),
  skala κ (Landis i Koch; McHugh: 0,68 = umiarkowana), brak zgodności
  człowiek–człowiek (Zheng i in.), self-preference (Panickssery i in.);
  text-match jako górna granica (StrongREJECT).
- **Rozdz. 8.3:** pułapki P1 i P9 (Arp i in.), grafy realne półsyntetyczne,
  Sommer i Paxson; sędzia z tej samej rodziny modeli (Panickssery i in.).

PDF zbudowany XeLaTeX-em: 115 stron, zero „??”, brak niezdefiniowanych
cytowań i odwołań.

## Runda 8 (poprawki przeniesione z recenzji artykułów B i C)

Czerwone i purpurowe elementy rozdz. 6 i 8 bez zmian (porównane skryptem).

- **Rozdz. 5, tab. 5.x (niespójność międzywarstwowa) i podsumowanie:** kolumna
  „FP na nowych nadawcach” 1,00/0,00 była liczona innym progiem niż reszta pracy
  (kwantyl 0,99 wszystkich wyników, remisy w całości), choć podpis mówi o progu
  oczekiwanego budżetu. Teraz: udział legalnych nowych nadawców w fałszywych
  alarmach przy FPR 1% w konwencji oczekiwanej — 0,59 dla kontaktów, 0,00 dla
  multipleksu (także z rytmem estymowanym i z wyroczni). Odczyt deterministyczny
  (każdy nowy nadawca) zostawiony w podpisie jako reguła „nieznany nadawca → alarm”.
  Źródło: `exp_multiplex.csv`, nowe kolumny `fpshare_*` (stare kolumny odtworzone
  co do bitu).
- **Rozdz. 5, fabrykacja:** „fałszywe alarmy wracają (0/2,5/2,0/1,4/1,5/1,4%)” →
  od 10% fabrykacji legalni nowi nadawcy to 60–77% alarmów multipleksu przy FPR 1%,
  tyle co u kontaktów (59%) lub więcej.
- **Rozdz. 5, narażenie:** zimna podszywka 0,06@1% / 0,26@5% pochodziła z mieszanki
  nowych nadawców, a narażenie mierzy się na mieszance ablacyjnej (tam 0,00 / 0,10);
  dopisane oba odczyty. Podwójny nawias w CI 0,061 [0,053, 0,070]].
- **Rozdz. 8 (RQ3):** „fałszywe alarmy 100% → 0%” → 59% → 0% przy FPR 1%.
- **Rozdz. 6, RQ1:** kontrola warstwowana artefaktu definicji prawdziwości
  (`code/experiments/exp_fab_stratified.py`, `exp_fab_stratified.csv`): w obrębie
  warstw liczby wspólnych społeczności wsparcie strukturalne ma AUC 0,50–0,51
  (surowe 0,56–0,64) — odczytanie potwierdzone.
- **Rozdz. 6, detekcja klastrów:** zrealizowany FPR „≤ 0,011” (maksimum per ziarno)
  przy czułości zbiorczej → 0,010 (wartość zbiorcza, jak czułości 0,004/0,017).

PDF zbudowany XeLaTeX-em: 115 stron, zero „??”.
