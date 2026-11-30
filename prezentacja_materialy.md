# Materiały do prezentacji — popularnonaukowo (wersja 3: pełne wyniki)
*(jeden slajd = jedna praca; liczby wprost z abstraktów `main.tex`, `D-Kuras/Manuscript.md` i `README.md`)*

---

## Slajd 0 — Wprowadzenie (opcjonalny)

**Wspólny mianownik wszystkich prac:** złośliwe działania i błędy poznawcze zostawiają **ślady w danych** — w grafie komunikacji, w grafie wiedzy, w historii treningu modeli. Pytanie badawcze jest zawsze to samo: *który ślad jest prawdziwy, a który to artefakt naszej miary?*

**Pokazujemy 5 prac:**
1. **A** — phishing z przejętego konta firmowego: temporal graph neural network vs detektory wolumetryczne (*Journal of Network and Computer Applications*, Elsevier)
2. **B** — podszywanie się pod znajome role: multiplex grafu wiedzy organizacji (IEEE, konferencja)
3. **C** — grafy wiedzy jako narzędzie i cel ataku: trucie GraphRAG, fabrykacja OSINT (IEEE, konferencja)
4. **D** — loteria ziaren: seed noise w przeszukiwaniu sieci neuronowych i benchmarkach tabularycznych (Kuraś, Kleczyński, Warpechowski — artykuł)
5. **E** — pętla agenta AI z pamięcią: próg zawłaszczenia pod zatruciem pamięci (IEEE, roboczy)

**Nitka łącząca D i E:** to samo **twierdzenie o zbieżności pętli iterate–test** — pętla iterująca i testująca zbiega do optimum lokalnego użyteczności, pod warunkami (A1)–(A5), w tym **nieobciążowanych testów**. W D naruszona jest wielokrotność testowania; w E — właśnie nieobciążowanie.

### Graf zależności prac (symboliczny)

```
                    ┌──────────────────────────────────────────────────────┐
                    │  D — loteria ziaren (NAS/HPO, twierdzenie iterate–test)│
                    │  korzeń metodyczny: żal = odkrywanie + selekcja,      │
                    │  uczciwy protokół oceny (held-out), bias pomiaru       │
                    └───────────────┬───────────────────────┬──────────────┘
                                    │                       │
                       twierdzenie iterate–test            protokół "uczciwej miary"
                       (próg, nie spadek)                  (ocena na danych, których
                                    │                       system NIE widział)
                                    ▼                       ▼
┌──────────────┐  harness Enron  ┌──────────────┐  multiplex 150 person  ┌──────────────┐
│ A — lateral   │◄──────────────│ B — multiplex │◄───────────────────────│ C — grafy    │
│ phishing,     │  rytm, kontrola│ grafu wiedzy, │  warstwy OSINT,        │ wiedzy:      │
│ temporal GNN  │──────────────►│ rhythm-leak    │───────────────────────►│ fabrykacja   │
│ (JNCA)        │  wspólna lekcja│ (IEEE)        │  lekcja FP (92.5%)     │ OSINT,       │
└──────┬───────┘  time-shuffle   └──────┬───────┘                        │ PoisonedRAG, │
       │                               │                                 │ bramka ≥2    │
       │   Enron + SNAP,               │                                 │ ślady        │
       │   harness kaskady              │                                 └──────┬───────┘
       │                               │                                        │
       │        fala odbiorcza          │   PoissonedRAG + bramki               │
       └───────────────────────────────┴────────────────────────────────────────┘
                                    │                    │
                                    ▼                    ▼
                    ┌────────────────────────────────────────────┐
                    │  E — pętla RAG z pamięcią (iterate–test)     │
                    │  = D (twierdzenie + próg b*)                 │
                    │  × C (PoisonedRAG, bramki, LightRAG + GLM)   │
                    │  + fresh: lepkość pamięci append-only         │
                    └────────────────────────────────────────────┘
```

**Legendy krawędzi (co płynie między pracami):**
- **D → E**: twierdzenie iterate–test — przewiduje **próg** zamiast liniowego spadku; E mierzy b* ≈ Δ na 10,095 runach.
- **D → A, B (słabo, przez protokół)**: zasada "cechy liczone wyłącznie z przeszłości" — w A to time-shuffle i rytm z poprzednich tygodni, w B to rhythm-leak pitfall (rytm z wczesnych 60%).
- **B → C**: multiplex 150 person z warstwami OSINT jako tor kontrolowany C; lekcja o fałszywych alarmach (koszt bramki 92.5% legalnych faktów).
- **A ↔ B**: wspólny korpus **Enron**, wspólna dyscyplina kontroli eksperymentu (time-shuffle / shuffle-OSINT / kontrola permutacji), wspólna teza "sygnał w relacjach i czasie".
- **C → E**: sztuczka trucia PoisonedRAG i konstrukcja bramek spójności przeniesiona do pętli agentowej (bramka korrobacyjna ≥m).
- **A, B → E (pośrednio)**: lekcja "gęstość tła i protokół determinują wynik" — w E to rozdzielenie warstwy symulatora (L1) od prawdziwego stacka LIVE (L2).

---

## Slajd 1 — Praca A: „Wrogów w środku" wykrywa fala, nie pojedynczy mail

**Jedno zdanie:** Filtry łapią masowy phishing w ~98%, ale najdroższy jest phishing z **przejętego konta wewnątrz firmy** (lateral phishing / BEC): nadawca znajomy, adres prawdziwy, treść czysta. Teza: taki atak to **naruszenie grafu komunikacji organizacji w czasie** — przejęte konto pisze off-rhythm i **propaguje**, więc kaskada zostawia sygnaturę odbiorczą (receiving-side wave signature), której nie ujawnia żaden pojedynczy mail.

**Metafora:** Wpuszczamy przez drzwi kogoś z legitymacją kolegi. Nie zdradza go to, co mówi, tylko to, **kiedy i do ilu osób naraz** mówi.

### Wynik 1 — hierarchia detektorów (Tab. 1; kaskada, 150 kontaktów, 5 seedów, multi-week: 2 tyg. historii + tydzień ataku)

| Detektor | AUC (blast) | Czujność operacyjna | Uwagi |
|---|---|---|---|
| Cechy lokalne 1-hop | 0.86 | ≈ 0 | dobrze rankują, **nigdy nie strzelają** |
| Statyczny GNN | 0.81 | — | topologia bez czasu |
| Kontekst ręczny | 0.91 | 0.25 | features + klasyfikator |
| **Temporal GNN (TGN-lite, pamięć GRU)** | **0.92 ± 0.03** | 0.25 | rytm estymowany uczciwie, z poprzednich tygodni |
| Temporal GNN (wyrocznia rytmu) | 0.94 | — | górna granica sygnału |
| Volume / **COMPA** (detektor wolumetryczny, klasa z praktyki) | 0.83 w blast | **0.36** | najwyższa czujność operacyjna |

- **Walidacja architektur:** oficjalny **TGN z PyTorch Geometric (PyG)**: 0.91 (3 seedy); TGN-lite i **TGAT-lite**: po 0.95. Wniosek: sygnał niesie **paradygmat temporalny**, nie konkretna architektura.
- **Kontrola time-shuffle:** tasowanie kolejności zdarzeń cofa GNN do 0.81 → sygnał jest **dynamiczny, nie topologiczny**.

### Wynik 2 — atak skryty (stealth, Tab. 2; 20 seedów, wariant główny empirical; poziom K = wysyłki na kubełek czasowy)

| Wskaźnik | Volume COMPA | Temporal GNN |
|---|---|---|
| Czujność przy K=1 | **0.00** | 0.05 |
| AUC przy K=1 | 0.61 | 0.61 (remis) |
| AUC od K=2 | 0.76 | **0.80** |
| AUC w blast | 0.83 | **0.91** |

- Statystyki sparowane (Wilcoxon): **+0.07–0.12 AUC, p<0.001, Cliff's δ ≥ 0.76** pod det; emp K=2: +0.035 (p=0.006, δ=0.43); przy K=1 z harmonogramem empirycznym para nierozróżnialna (δ=0.01).
- Temporal vs kontekst ręczny: remis pod det (−0.005, p=0.39); kontekst lepszy pod emp K=2 (+0.043); GNN lepszy w harnessie-2 (+0.031) — **oba czytniki sygnału odbiorczego niemal równoważne**.
- Mechanizm porażki volume przy K=1: liczniki COMPA są przyczynowo-zdarzeniowe, ale **jedna wysyłka na kubełek zostawia okna przyczynowe puste**.

### Wynik 3 — bit rytmu (audyt)

- Pod wyrocznią: **rhythm-only = 0.50** — ataki naśladują sloty tygodnia (off-rhythm: 69–73% ataków ≈ 70–71% legalnej) → **sloty nie odróżniają niczego**.
- Pod uczciwą estymacją: 0.61–0.69 — ale to marker **„dormant sender"** (43% zdarzeń ataku K=1 od nadawców bez historii tygodni), nie rytm.
- Estymator = wyrocznia na całym gridzie (0.61/0.61 przy K=1; 0.91/0.91 w blast) — naprawiony estymator usuwa inwersję est>oracle z recenzji.

### Wynik 4 — granice modelu zagrożeń (Tab. 3, S2)

- **Fan-out ≥ 2 wymagany:** atak chirurgiczny na jednego odbiorcę niewidoczny (~0.50).
- **Propagacja niepotrzebna:** synchroniczna wysyłka do kilku odbiorców wystarcza (volume 0.68–0.83, temporal 0.75–0.94 przy p_inf=0).
- Precursor (konto-wektor) niesie sygnał stealth hoppera: 0.74 → 0.63 przy K=1 bez cechy.
- Trudne negywy (fale legalne): koszt ≤ 0.013 AUC — sygnał odporny.

### Wynik 5 — walidacja zewnętrzna i indukcyjna

- **Indukcyjnie (niezależne organizacje):** 19 firm — remis 0.89–0.90 (kontekst/COMPA/GNN); 30 firm — kontekst 0.90; **200 firm — kontekst ręczny najlepszy (0.92), nauczony GNN traci przewagę (0.83)**: nauczona część sygnału najmniej przenośna; volume trzyma czujność 0.33–0.40.
- **Enron (~1975 kont, dwa protokoły):** matched-core (~3 komunikaty/kubełek): blast — kontekst **0.99**, temporal 0.93; stealth — sygnał odbiorczy 0.68–0.77. **Full-density (~228/kubełek): volume (COMPA) 0.87–0.99 dominuje wszystkie reżimy** (czujność do 0.85); reżim adaptive (atak dopasowany do tła) scina volume do 0.86 przy **czterokrotnej degradacji punktu pracy (0.81→0.20)** i **żaden detektor nie odzyskuje straty**.
- **SNAP z prawdziwymi zegarami** (`email-Eu-core`, `CollegeMsg`): volume prowadzi 0.82–0.92; GNN wygrywa jedyny blok (CollegeMsg blast 0.90 vs kontrola permutacji 0.66).
- **Lekcja pierwszorzędna: gęstość tła determinuje hierarchię detektorów** — wybór protokołu tła to wybór wyniku.

### Wynik 6 — operacyjność i odporność

- Realna częstość ataków 1:10⁴: na punkt pracy kaskady (r=0.25) przypada **~400 fałszywych alarmów**; w reżimie skrytym (r=0.06) **~1700** → **narzędzie triage, nie autonomiczna obrona**.
- Szum etykiet: najszybciej degraduje model nauczony — temporal **0.72→0.59 przy 20% szumu** (harness-2).

**Puenta:** Pojedynczy mail może być idealny. **Kaskada nie może.**

---

## Slajd 2 — Praca B: Podszywanie się wykrywa niezgodność warstw, nie treść maila

**Jedno zdanie:** Oszust podszywa się pod znaną rolę („CFO prosi o pilny przelew") — treść wygląda normalnie, ale atak jest **niezgodny z warstwami wiedzy o organizacji**: kontaktami, hierarchią, kompetencjami, publicznym śladem (OSINT) i rytmem dnia.

**Metafora:** Fałszywy listonosz ma idealny mundurek, ale nie wie, w którym domu pies szczeka — **nie pasuje do mapy**.

**Model:** organizacja jako **multiplex** — warstwy: *contacts, hierarchy, competencies, OSINT/public footprint, temporal rhythm*; detekcja = **cross-layer inconsistency**; rytm estymowany etykietowo-ślepo z historii.

### Wynik 1 — moc warstw (Tab. inv1 + ablacja)

- Struktura + OSINT: **AUC 0.70 → 0.875** (wobec samych kontaktów), **likwidacja 100% fałszywych alarmów** na legalnych nowych nadawcach.
- Pełny multiplex: uczciwy rytm **0.895**; rytm-wyrocznia (kontrola) 0.954; ablation event mix: pełny multiplex **0.70** vs kontakty 0.57; kontrola shuffle spada do losu.

### Wynik 2 — gdzie naprawdę siedzi zysk (kontrola przyczynowa + tc-split)

- **Shuffle tylko OSINT:** zysk w AUC niosą kontakty + rytm; OSINT dokłada ~0.08 (rytm estymowany) / ~0.03 (rytm generatorowy) — **wartość OSINT leży po stronie fałszywych alarmów, nie wykrywania podszywek**.
- Plasterki tc-split: znany nadawca **0.79 = 0.79** (multiplex nic nie zmienia); atak w rytmie (mimicry) **0.58 → 0.64**; nowy nadawca **0.81 → 0.90**; shuffle OSINT cofa oba plasterki → **przyczynowy wkład OSINT** dokładnie tam, gdzie nowość nadawcy.
- Zimna impersonacja pozostaje prawie niewykryta: czujność **0.04 przy FPR 1%**.

### Wynik 3 — krzywa degradacji pod fabrykacją OSINT

- AUC multipleksu przy 0/20/40/60/80/100% sfabrykowanych krawędzi OSINT: **0.88 / 0.81 / 0.74 / 0.69 / 0.69 / 0.71** (kontrola shuffle 0.53).
- Przy 100% fabrykacji spada do poziomu samych kontaktów (0.71 vs 0.68) i **wracają fałszywe alarmy na nowych nadawcach (1.4%)** — **w pełni spójny fałszywy ślad jest nierozróżnialny od prawdziwego**.

### Wynik 4 — rhythm-leak pitfall (odkrycie metodyczne, Tab. enronsplit)

- Rytm liczony na **pełnej historii**: pozorna czujność detektora rytmu **0.73 przy FPR 1%**.
- **Uczciwy podział czasowy** (rytm z wczesnych 60%): **0.00 nawet przy FPR 5%** — bo **>5% legalnej poczty wypada poza własnym uczciwie policzonym rytmem**.
- Pełny multiplex (warstwy też z wczesnych 60%): trzyma **czujność 0.14 przy AUC 0.82** — struktura amortyzuje ryzyko rytmu.
- Ostrzeżenie dla **całej klasy detektorów behawioralnych**: pełnohistoryczna cecha = wyciek danych = zawyżona czujność.

### Wynik 5 — susceptibility: kanał ataku, nie ranga (Tab. susc)

- Zimna impersonacja: podłoga **Susc = 1.000** (czujność 0.00 przy FPR 1%) — strukturalna ślepota.
- Kanał lateral: podłoga **≥ 0.96** (konta przejęte 0.956); **executive najbardziej narażony (0.985)** — bogatsze osadzenie w grafie **nie kupuje ochrony**; ekspozycję napędza **kanał ataku, nie ranga ofiary**.

### Wynik 6 — fuzja graf + treść (exp_content_fusion)

- Treść widzi atak z błędem treściowym: **0.997**; ślepa na mimikrię: **0.50**. Graf odwrotnie: **0.86** na mimikrię.
- Fuzja trzyma się blisko lepszego z nich w każdym reżimie → **system hybrydowy** (żadna pojedyncza modalność nie pokrywa wszystkich ataków).

**Puenta:** Nie pytaj „czy ten mail wygląda podejrzanie", pytaj **„czy pasuje do wszystkich warstw, które wiemy o nadawcy"** — i pilnuj, by miara rytmu nie oszukiwała sama siebie.

---

## Slajd 3 — Praca C: Graf wiedzy — narzędzie i cel ataku. Ile kosztuje obrona GraphRAG?

**Jedno zdanie:** Grafy wiedzy są operacyjne — bazy wiedzy firm, grafy CTI, note-grafy „second brains", **GraphRAG** jako pamięć LLM. Ta sama struktura, która czyni je użytecznymi, czyni je **powierzchnią ataku**: graf to mapa atakującego (personalizacja z OSINT) i cel **fabrykacji oraz trucia**, gdy zasilają wyszukiwanie lub detekcję.

**Metafora:** To mapa, po której chodzi i obrońca, i złodziej. Wpisujemy do encyklopedii AI fałszywą stronę — a AI jej uwierzy, bo wpis wygląda jak każdy inny.

**Protokół (leak-aware):** organizacja kontrolowana (150 person, multipleks z flagami fabrykacji) + publiczny **FB15k-237** (ConvE repo); deterministyczne skrypty, 10/5 ziaren.

### Wynik 1 (RQ1) — fabrykacja i.i.d. jest per-krawędź niewykrywalna

- Fabrykacja z **rozkładu łącznego** prawdziwych śladów: cechy istnienia **AUC ~0.50**, kontrola permutacji 0.50.
- Pozorny sygnał spójności 0.56–0.65 = **artefakt definicji genuineness** — ujawniony, nie ukryty.
- Wniosek empiryczny: **trucie kopiące statystyki tła pokonuje detektory lokalne z konstrukcji** — model zagrożeń, nie usterka implementacji.

### Wynik 2 (RQ2) — trucie GraphRAG i cena bramki

- Notka w stylu **PoisonedRAG** (zoptymalizowana pod konkretne zapytanie): korumpuje **100%** top-5 odpowiadi ofiary w GraphRAG-lite.
- **Bramka spójności** (wsparcie warstwy wewnętrznej LUB ≥2 niezależne publiczne ślady OSINT): **korupcja 0% przy k=0** — koszt ataku rośnie z 1 posadzonego tekstu do **≥2 niezależnych sfabrykowanych publicznych śladów na ofiarę**.
- Cena na czystym korpusie: **92.5%** legalnych międzyorganizacyjnych faktów jedno-źródłowych wypada z top-5 (lekcja FP z pracy B).
- Bramka działa identycznie w trybie **hard (skip)** i **soft (demote ×0.25** — ranking-prior dla analityka, nic nie jest ukrywane).
- *(2b)* **Realny pipeline (LightRAG + GLM-5.2; korpusy Natural Questions i HotpotQA)** — powtórka ataku na stack produkcyjnym: patrz aktualna wersja `main.tex` (sekcja LIVE w E pokazuje, że trucie działa też na pełnym pipeline).

### Wynik 3 (RQ3) — FB15k-237: sygnał jest, ale nie w progu

- Spójność relacyjna (**common neighbors**): ranguje sfabrykowane trójki **AUC 0.71–0.72** vs cechy istnienia 0.52 (Wilcoxon p=0.005, **δ=1.0**, 10 ziaren).
- Ale **czujność przy FPR 1% ≈ 0** — podłoga izolowanych prawdziwych trójek → **narzędzie triażu analityka, nie filtr progowy**.

### Wynik 4 — wyścig zbrojeń feature-by-feature

- Fabrykator **path-preserving** (tail z 2-hop sąsiedztwa głowy — przeciwnik ZNA cechę wspólnych sąsiadów): **cn 0.71 → 0.56**, combined 0.72 → 0.59.
- Najlepszą cechą staje się **suma stopni (0.71)** — dokładnie ta, którą fabrykatory marginalne uczyniły bezużyteczną.
- **Sygnał nie znika — przemieszcza się** między cechami: obrona adaptacyjna = wyścig bez mety.

**Puenta:** Nie istnieje darmowy filtr prawdy. Obrona to **ekonomia**: bramka nie usuwa atakującego, tylko **zmienia jego cennik** (1 tekst → ≥2 niezależne fałszywe publiczne ślady) i przesuwa sygnał detekcji.

---

## Slajd 4 — Praca D: Loteria ziaren — dlaczego wysyłamy „pechowe" sieci i dlaczego benchmarki tego nie widzą

**Jedno zdanie:** Każdy trening sieci neuronowej to rzut kośćmi (losowa inicjalizacja, kolejność danych, maski dropout). NAS/HPO trenują każdą konfigurację **tylko raz** i wysyłają najlepiej ocenioną — czyli **szczęśliwy rzut, nie najlepszą sieć** (winner's curse). A benchmarki tabularyczne tego nie widzą, bo **oceniają wyszukiwanie na tych samych rzutach, które ono samo zobaczyło**.

**Metafora:** Wybieramy strzelca po jednym strzale i uznajemy rekordzistę za najlepszego. Może po prostu miał dobry dzień — a my wręczamy mu medal, który waży mniej, niż obiecywaliśmy.

**Skala (pełna enumeracja, rzadka w literaturze):**
- **73 728 treningów**: **1,024 konfiguracji MLP × 24 niezależne ziarna × 3 zbiory** (+ walidacja i test per-seed); trzy przestrzenie wydane z protokołem held-out.
- Re-analiza **HPOBench** (30,000 konfiguracji MLP, 8 zbiorów **OpenML**); **NAS-Bench-201** jako test drugorzędny na większej przestrzeni.
- **14 strategii**: random search, **regularized evolution**, local search, **TPE** (Optuna), **SMAC**, **GP Bayesian optimization** i in.

**Formalizm:** żal = **utrzymanie (discovery)** + **selekcja (selection)**; **identification floor** (odróżnienie konfiguracji odległych o Δ wymaga ~σ²/Δ² runów — best-arm identification); **noise-to-gap ratio ρ = σ̃/s**.

### Wynik 1 — dekompozycja żalu

- **Po kilkuset treningach prawie cały żal efektywnych optymalizatorów to selekcja, nie odkrywanie** — konfiguracje przy optimum różnią się **mniej niż jedno odchylenie standardowe ziarna**.

### Wynik 2 — przeszacowanie (winner's curse w liczbach)

- Jednorazowa selekcja **przeszacowuje dokładność wysyłanej sieci o 0.3–2.9 punktu procentowego** — dokładność raportowana w artykule/produkcie jest systematycznie zawyżona.

### Wynik 3 — remedia bez podnoszenia budżetu

| Remedium | Efekt (regularized evolution) |
|---|---|
| Dotrenowanie 5 finalistów | wynik z **1,000 treningów przy ~240**; top-10 przy 300 runach: **75% → 97%**; odsetek przeszacowań >0.5 pp: **33% → 2%** |
| Lower confidence bound (LCB) | wysyłanie gorszego osądu, ale ostrożniejszego — do podłogi identyfikacji bez dodatkowego kosztu |
| Evidence gate (racing top-2) | dowolny mechanizm propozycji owinięty bramką dotrenowującą liderów — też do podłogi |

### Wynik 4 — benchmarki tabularyczne oszukują

- Scoring „benchmark-style" (test i ocena na tych samych zapamiętanych runach): pokazuje **~połowę prawdziwego żalu** wszystkich metod, **re-testujące metody wyglądają na nieobciążowane**, **SMAC zostaje uznany za bezstratny**, a **zwycięzca zmienia się na 7 z 8 zbiorów**.
- Teoretycznie: pojedyncza selekcja narusza warunek (A4) iterate–test (każdy zatrzymany kandydat testowany wielokrotnie); pełną pętlę i UCB-re-testing spełniają tylko exceptiony z algorithm configuration (intensification SMAC-a, iterated racing).

**Puenta:** Zanim ogłosisz zwycięzcę konkursu — **poproś go o bis**. (Kuraś, Kleczyński, Warpechowski.)

---

## Slajd 5 — Praca E: Pętla agenta AI z pamięcią. Próg zawłaszczenia: jedna kłamdza wystarczy

**Jedno zdanie:** **Agentic RAG** zamyka pętlę: pobiera → odpowiada → **zapisuje wnioski do pamięci** → następna runda pyta korpus zawierający **własne echo**. Taka pętla spełnia założenia **twierdzenia iterate–test** — a zatrucie pamięci łamie dokładnie jedno z nich (**nieobciążowane testy**), więc teoria przewiduje **próg, nie liniowy zjazd**: zaszczepiona teza zawłaszcza pętlę dopiero, gdy jej błąd b odwróci porównania, które inaczej rozstrzygnęłyby dowody.

**Metafora:** Plotka w firmie z protokołem „notatki się nie wyrzucają": kto pierwszy napisze kłamstwo na tablicy, ma przewagę, której nie da się skasować — można tylko nadpisywać.

**Dwie warstwy eksperymentu (prerejestracja: 10 wpisów zamrożonych przed runami):**
- **Warstwa 1 (symulator):** 256 tez, **10 095 runów**, 6 krajobrazów o **Δ/σ od 1.1 do 8.7**, bootstrap CI.
- **Warstwa 2 (LIVE):** prawdziwy **GraphRAG + LLM GLM-5.2**, **48 pytań SciQ × dawki trucizny {1,2,3 kopie} × 5 ziaren = 720 runów** (T=30).

### Wynik 1 — próg fixacji wyśrodkowany na Δ

- Fixacja jest **threshold-like**: **r(Δ/σ, b*/σ) = 0.994**, próg mieści się w **[0.7, 1.3]·Δ** (rundy 1–4: b* ≈ 0.90/1.01/1.29 Δ).
- **„Prawo rozmycia":** istotny undershoot przy małym szumie (ρ=0.5) → istotny overshoot przy dużym (ρ≥2) — z bootstrapped CI.

### Wynik 2 — lepkość pamięci append-only

- Trucie **jednorazowe, zanikające** nie znika: pamięć **nigdy nie zapomina wczesnych zbiased obserwacji** — wolno zanikający atak nadal zawłaszcza pętlę o niskim szumie.
- Przejęcia przejściowe trwają **medianę 100–250 z 300 rund** → końcowy metryk „czy atak się udał" **systematycznie zaniża narażenie w czasie** (mierzyć trzeba czas, nie finał).

### Wynik 3 — LIVE: prawdziwy stack potwierdza i falsyfikuje

- Fixacja rośnie monotonicznie z dawką trucizny: **0.25 → 0.53 → 0.66** (1→3 kopii); clean: **48/50** pytań czystych.
- Fixacje **wczesne i trwałe**: mediana przejęcia **29/30 rund**.
- **Falsyfikacja predykcji z warstwy 1:** r(Δ, fix@3) = **+0.34** (przewidywano ujemną) — **luka przekonań (belief-gap) NIE chroni przed atakiem powtórzeniowym**; prawo progu jest kanalowo-warunkowe: liczy się to, *jak* trucizna wchodzi do pamięci, nie tylko *jak mocna* jest.

### Wynik 4 — obrona: bramka korrobacyjna i jej paradoks

- Bramka **„przyjmuj też dopiero przy ≥m niezależnych potwierdzeniach"**: podnosi koszt ataku z **1 do m posadzeń**; przy k<m blokuje **0/15 fixacji**; blokada **darmowa** (próg niezmienny).
- Floor (rezygnowanie z najsłabszych dowodów) **nie naprawia** bramki.
- Mechanizm-side-effect: bramka przyspiesza rezolucję top-2 — przy **zbiasowanym liderze gra to na rękę atakującemu** → istotnie obniża próg tylko przy dużym ρ (≥3).

**Puenta:** Dla systemu z pamięcią nie ma „małego zatrucia". Poniżej progu — nic; powyżej — **kłamstwo staje się wiedzą**. Zaprojektuj próg świadomie. *(Status: draft IEEE conf; planowane venue: SaTML / AISec / NDSS-WS.)*

---

## Slajd 6 — Synteza / podsumowanie (opcjonalny)

**Nitki łączące:**
- **A, B:** sygnał bezpieczeństwa leży w **relacjach i czasie**, nie w pojedynczych obiektach (fala kaskady / niezgodność warstw multiplexu).
- **A, B, C:** hierarchia detektorów **zależy od tła i protokołu** (gęstość Enrona, tc-splits, kontrola permutacji) — pozornie wysokie liczby bywają artefaktem miary (rhythm-leak, artefakt genuineness).
- **C, E:** obrona przed truciem to **ekonomia kosztu spójnego fałszerstwa** — bramka „≥2 śladów" (C) i „≥m potwierdzeń" (E) to **ta sama idea w dwóch domenach**: nie usuwaj atakującego, zmieniaj jego cennik.
- **D, E (twierdzenie iterate–test):** oceniający, który widzi własne dane (benchmark tabularyczny / pamięć pętli), **zawsze zaniża własne błędy** — rozdzielaj to, co system widział, od tego, co jest prawdą.

**Zdanie na finał:** *W cyberbezpieczeństwie i w uczeniu maszynowym nie ma darmowych dowodów — są tylko ślady, których koszt sfałszowania można policzyć.*

---

## Slajd 7 — Plan publikacyjny: kolejność i miejsca

**Zasada porządkowania:** dwie niezależne linie — (1) **linia bezpieczeństwa** (A → B → C → E, domena grafów wiedzy i phishingu) i (2) **linia metodologiczna** (D, twierdzenie iterate–test). W obrębie linii (1) kolejność wyznacza **graf zależności**: C cytuje multiplex i lekcję FP z B; E cytuje trucie PoisonedRAG z C **i** twierdzenie z D — więc E musi wyjść ostatnie, a D powinno być citowalne (preprint/doi) zanim E poleci.

### Status i venue (tabela na slajd)

| # | Praca | Status | Venue docelowe | Typ / punkty | Uwagi |
|---|---|---|---|---|---|
| 1 | **D** — loteria ziaren | gotowy, po recenzjach wewn. | **Neurocomputing** (Elsevier, Q1, ~140 pkt, model hybrydowy = bez opłat) | journal | arXiv:2611.03034 jako fundament teorii; fallback: „gorsze periodyki" (Plan Kuraś) |
| 2 | **A** — lateral phishing | gotowy (main + supplementary, figury, bib weryfikowana) | **Journal of Network and Computer Applications (JNCA)**, Elsevier CAS | journal (flagship linii security) | długi cykl recenzji → wysłać **pierwszym/równolegle z D** |
| 3 | **B** — multiplex + rhythm-leak | skompilowany draft IEEE | **konferencja IEEE** (format IEEEtran conf) | konferencja | rhythm-leak pitfall to samodzielny wkład — sprzedawać jako osobny hook w abstrakcie |
| 4 | **C** — KG jako narzędzie i cel | **roboczy** (draft + 3 tory eksperymentów przeliczone) | **konferencja IEEE** (ten sam cykl co B lub następny) | konferencja | do domknięcia: sekcja powtórki ataku na LightRAG + GLM-5.2 (NQ/HotpotQA) |
| 5 | **E** — próg zawłaszczenia pętli RAG | **draft** (warstwa 1 zamknięta, LIVE w trakcie) | **IEEE SaTML / ACM AISec / NDSS workshop** (LLM & agent security); fallback: **Computers & Security** | konferencja / workshop | page limit SaTML sprawdzić (6 stron); opcjonalny run kontrolny trucizny źródłowanej przed wysyłką |

### Rekomendowana kolejność działań (timeline)

1. **Teraz:** wysyłka **A** (JNCA) i **D** (Neurocomputing) — oba journalowe, najdłuższe cykle, wzajemnie niezależne; D w modelu hybrydowym bez kosztów.
2. **Równolegle:** domknięcie sekcji LIVE w **E** (`main.tex`) i dopieszczanie **C** (powtórka ataku na LightRAG).
3. **Po przyjęciu / w trakcie recenzji A i D:** wysyłka **B** na najbliższy deadline IEEE — B jest najmocniejszy metodologicznie (rhythm-leak) i najkrótszy.
4. **Następny deadline:** **C** — wymaga B citowalnego (przynajmniej jako preprint/arXiv), by poprawnie odesłać lekcję FP.
5. **Na końcu:** **E** — wymaga C (PoisonedRAG, bramki) i D (twierdzenie iterate–test) w formie citowalnej; venue security-LLM (SaTML/AISec/NDSS-WS) ma zwykle deadline wyczerpujące co roku — celować w kolejny okazał się dostępny po zamknięciu C.
6. **Całość spina rozprawa doktorska** (`doktorat/main.tex`, 8 rozdziałów: wstęp → przegląd → formalny → kaskada → multipleks → KG → synteza → zakończenie) — A–E to jej trzon; rozdział „synteza" to nitka iterate–test + uczciwej miary.

**Zdanie na slajd:** *Najpierw dwa długie journalowe (A, D), potem krótka seria konferencyjna B → C, na końcu E — każda praca cytuje poprzednią, żadna nie czeka na recenzję następnej.*

---

## Uwagi redakcyjne (nie do slajdu)

- Liczby wprost z: abstrakty `main.tex` (A/B/C/E), `D-Kuras/Manuscript.md`, `README.md` (mapa tabela→skrypt→CSV). Reprodukcja: `code/experiments/*.py` → `code/results/*.csv` (A–C); `E-Conference/code/` + `PLAN.md` (E).
- Kolejność alternatywna: D jako „rozgrzewka metodologiczna" → A → B → C → E (nitka iterate–test prowadzi od początku).
- E to draft (po rundzie 4 + bootstrapie; sekcja LIVE w main.tex w dopieszczaniu) — status warto zaznaczyć.
- Nazwy do wymówienia: COMPA, TGN, TGAT, PyG, OSINT, GraphRAG, PoisonedRAG, LightRAG, FB15k-237, Enron, SNAP (email-Eu-core, CollegeMsg), HPOBench, NAS-Bench-201, OpenML, TPE, SMAC, SciQ, Natural Questions, HotpotQA, GLM-5.2.
- Jeśli prezentację prowadzi osoba spoza security: slajdy A i B mają najlepsze metafory (listonosz, fala); C–E wymagają 1 zdania kontekstu o LLM/GraphRAG przed wynikami.
