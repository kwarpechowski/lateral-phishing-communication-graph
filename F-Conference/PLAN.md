# Praca F — plan badawczy (dzień zero, przed jednym uruchomieniem)

**Tytuł roboczy:** *The price of the graph: a cost–quality–maintenance benchmark of GraphRAG, and an LLM-free multiplex alternative*
(alternatywy: *GraphRAG costs two orders of magnitude more to index — and mostly for structure you can compute for free*; *Frugal graphs for retrieval*)

**Linia:** C (stack LightRAG 1.5.7 + MS GraphRAG + GLM-5.2 + bge-small; korpusy NQ/HotpotQA z BEIR;
obserwacja kosztowa: indeks GraphRAG na pełnym korpusie 5500 dokumentów od-notowany jako zbyt drogi) × B (multipleks warstw strukturalnych liczonych bez LLM — metodologia warstw + provenance).
**Cel publikacyjny:** konferencja systemowo-IR (SIGIR short / ECIR / ACL short — efficiency track) albo IEEE conf w stylu B/C/E; fallback: Information Processing & Management.
**Autorzy (propozycja):** Warpechowski (infra, benchmark, metoda), Kuraś (protokół, analiza), ewent. Kleczyński.

---

## 1. Teza i motywacja (zdanie osadne)

GraphRAG (i rodzina: LightRAG, HippoRAG) płaci **1–2 rzędy wielkości więcej za indeksowanie** niż zwykły dense RAG —
bo budowę grafu wiedzy robi LLM (ekstrakcja encji/relacji z każdego chunka, plus community reports u MS). Praca C
zmierzyła to boleśnie w praktyce: trzy osobne indeksy GraphRAG na pełnym korpusie NQ (5500 dok.) odnotowane jako
poza budżetem endpointu; zredukowano korpus do top-5 dok./pytanie (~500 dok.), by w ogóle zmieścić się w rundzie R8/R9.

**Hipoteza robocza (niezatestowana, do przetestowania):** większość zysku jakościowego GraphRAG nad dense RAG
na pytaniach multi-hop pochodzi od **struktury grafu** (drogi po krawędziach łączące rozłączne lexne trójki),
a nie od **LLM-wyekstrahowanej semantyki** węzłów. Jeśli to prawda, graf zbudowany **bez żadnego wywołania LLM**
(z warstw: embedding-kNN, ko-występowanie leksykalne, provenance) powinien odzyskać większość zysku za ułamek kosztu.

**Wkład:**
1. **Benchmark koszt–jakość–utrzymanie** (3 osie, nie 1): indeksowanie (wywołania LLM, tokeny, wall-clock, $),
   zapytanie (latencja, tokeny kontekstu), **aktualizacja przyrostowa** (koszt dodania/usunięcia dokumentu —
   nikt z rodziny GraphRAG nie raportuje tej osi, a w praktyce C było to powodem cięcia korpusu).
2. **FrugalGraph (robocza nazwa)**: multipleksowy graf chunków liczony wyłącznie lokalnie (embeddingi + NER bez LLM +
   provenance), retrieval = Personalized PageRank z seedów dense, LLM dopiero przy odpowiedzi.
   Reuse metodologiczny: warstwy z B, provenance registry z C.
3. **Rozplątanie structure-vs-semantics**: ablacja, która warstwa gra ile (kNN struktura vs regułowe trójki vs
   opcjonalne leniwe opisy LLM liczane on-demand tylko dla odwiedzonych węzłów).

## 2. Pytania badawcze (prerejestracja)

- **RQ1 (benchmark kosztów):** ile kosztuje indeksowanie 1k dokumentów w każdym pipeline (wywołania LLM, tokeny,
  wall-clock, $) przy równym korpusie i równym answering LLM? — *H1: GraphRAG ≥ 50× więcej wywołań LLM na
  indeksowanie niż dense RAG (0) i ≥ 10× więcej niż FrugalGraph (0); LightRAG pomiędzy.*
- **RQ2 (koszt a jakość):** jaki jest frontier koszt–jakość na NQ (single-hop), HotpotQA i 2WikiMultiHopQA
  (multi-hop)? — *H2: na single-hop GraphRAG nie przewyższa dense RAG o więcej niż 2 pp EM przy 50× koszcie
  indeksacji; na multi-hop GraphRAG wygrywa z dense o ≥ 5 pp; FrugalGraph odzyskuje ≥ 70% tej przewagi
  GraphRAG-over-dense przy < 5% kosztu indeksacji GraphRAG.*
- **RQ3 (struktura vs semantyka):** ile z przewagi multi-hop GraphRAG zostaje, gdy zastąpić LLM-ekstrakcję
  węzłów grafu bezLLMową (FrugalGraph), zostawiając identyczny algorytm chodzenia po grafie? — *H3:
  ≥ 60% przewagi zostaje (gdyby < 60% — semantyka LLM jest istotna, odnotowujemy to jako wynik negatywny
  dla tezy i pozytywny dla GraphRAG).*
- **RQ4 (leniwa semantyka):** czy opisy LLM liczone on-demand tylko dla węzłów odwiedzonych przez PPR
  (amortyzacja) domykają resztę przewagi przy koszcie zależnym od ruchu, nie od korpusu? — *H4: koszt leniwy
  ≤ 20% kosztu pełnej indeksacji GraphRAG przy jakości ≥ FrugalGraph.*
- **RQ5 (utrzymanie):** koszt aktualizacji (dodanie 100 dokumentów do korpusu 10k): pełna re-indeksacja vs
  przyrostowo. — *H5: FrugalGraph aktualizuje się w O(dok.) bez LLM; LightRAG/GraphRAG wymagają re-indexu
  dotkniętych chunków z LLM (raportujemy empirycznie, bez progu — pierwsze pomiary tej osi).*

## 3. Pipelines i komponenty

| Komponent | Kandydat | Status |
|---|---|---|
| Pipeline LLM-graph 1 | Microsoft GraphRAG (PyPI `graphrag` 3.x, local search) | spięty z GLM-5.2 w C (proxy embeddings bge) — reuse |
| Pipeline LLM-graph 2 | LightRAG 1.5.7 | działający w C (+ monkey-patch WinError 5 z C: `run_r8_local.py`) — reuse |
| Pipeline LLM-graph 3 | HippoRAG 2 | C odnotował: GitHub-only, ciężkie piny — **próbujemy instalacji w tyg. 1** (budżet tokenów nieograniczony, jedynym ograniczeniem jest wall-clock instalacji); jeśli nie wstanie, odchylenie zapisane (jak w R8). HippoRAG 2 jest naturalnym trzecim punktem: jego autorskim celem jest multi-hop przy niższym koszcie niż GraphRAG |
| Baseline dense | Contriever / bge-small, top-k | clean rankings z protokołu PoisonedRAG — reuse z C |
| Baseline lexical | BM25 (pytance) | tani, domyka spód frontieru |
| **Nasza metoda** | **FrugalGraph**: warstwa A = kNN-embedding chunków (bge, k∈{8,16} do walidacji); warstwa B = ko-występowanie encji/fraz (spaCy NER — bez LLM); warstwa C = provenance (dokument/domena/czas — registry z C); retrieval = PPR z seedów top-k dense, wagi warstw z walidacji; LLM tylko answer | **nowy kod**, ale każdy składnik istnieje w repo w jakiejś formie (warstwy B, registry C) |
| Answering LLM / judge | GLM-5.2, endpoint OpenAI-compatible, te same stałe prompty co w C (`exp_gate_r8`) | porównywalność ASR/EM między pipeline'ami |
| Korpusy | NQ + HotpotQA (rebuild z BEIR, procedura z C z 24.11 — zipsy + filtracja top-100/pytanie) + **2WikiMultiHopQA** (nowy, multi-hop; uzasadnienie: NQ/HotpotQA wyczerpują single-hop) | procedura znana |
| Metryki jakości | EM, F1, LLM-judge (walidacja ręczna ≥ 50, jak R8-C3) | reuse |
| Metryki kosztu | indexing: # wywołań LLM, tokeny in/out, wall-clock, $ (cennik endpointu), # embeddingów, RAM; query: latencja p50/p95, tokeny kontekstu; maintenance: koszt Δ100 dok. | **nowe liczniki** — instrumentacja wrapperem endpointu (proxy liczący wywołania per etap: index/query) |

**Zasada uczciwości benchmarku:** (a) wszystkie pipeline'e na tym samym answering LLM, tych samych promptach
odpowiedzi, tym samym top-k kontekstu (budżet tokenów kontekstu wyrównany); (b) każdy pipeline dostaje
**identyczny budżet tuningu** (≤ 8 punktów siatki na walidacji, wybrane przed testem, test raz — reguła z C);
(c) GraphRAG dostaje domyślny prompt ekstrakcji (nie sabotażujemy), odnotowujemy wersję i parametry;
(d) koszty liczonymy z proxy-logów, nie z deklaracji autorów bibliotek.

## 4. Projekt eksperymentu

### Warstwa 1 — benchmark (RQ1, RQ2)

- **Korpusy:** NQ i HotpotQA z C (9844/9153 dok., filtracja top-100) — **full, wszystkie 3 korpusy**.
  Budżet tokenów jest nieograniczony, więc cięcia korpusowe z C (top-5/pytanie) NIE obowiązują —
  mierzymy dokładnie to, co w C zabolało: pełny koszt indeksacji. **Kontrola liniowości kosztu**
  ( sanity check, nie plan B): koszty GraphRAG mierzone na podzbiorach 1k i 5k dok. — jeśli
  koszt/dok. nie jest w przybliżeniu stały, raportujemy i odnotowujemy (nieliniowość byłaby
  sama w sobie odkryciem utrzymaniowym).
- **Zbiory pytań:** 100 pytań/korpus (z protokołu C; dla 2WikiMultiHopQA — split walidacyjny/testowy jak wyżej).
- **Siatka:** pipeline' ∈ {BM25, dense, FrugalGraph, LightRAG, MS GraphRAG, HippoRAG 2} × korpus ∈ {nq, hotpot, 2wiki}
  × seedy {0..4} answer+judge (indeks raz na pipeline×korpus; niedeterminizm oceniany po seedach odpowiedzi).
  Budżet tokenów nieograniczony → **pełna siatka, bez cięć**; ewentualne ograniczenie to wyłącznie
  wall-clock (patrz §7).
- **Mierzone:** koszt indeksacji (proxy), jakość (EM/F1/judge), latencja zapytania, rozkład tokenów kontekstu.

### Warstwa 2 — ablacje FrugalGraph (RQ3, RQ4)

- **A1 (warstwy):** FrugalGraph z siatki warstw {A, A+B, A+C, A+B+C} na 2wiki — ile daje każda warstwa.
- **A2 (chodzenie):** PPR vs prosty k-hop expansion z seedów dense (tej samej strukturze grafu inny algorytm) —
  ile daje sam algorytm, ile struktura.
- **A3 (leniwa semantyka):** FrugalGraph + on-demand opisy LLM odwiedzonych węzłów (cache per węzeł);
  budżet LLM mierzony jako funkcja ruchu (100 pytań) vs pełna indeksacja.
- Tuning wag warstw PPR: walidacja (20% pytań 2wiki), ≤ 8 konfiguracji, test raz — reguła parity z C.

### Warstwa 3 — utrzymanie (RQ5, unikatowa oś)

- Protokół: indeks na korpusie 10k (lub maks. dostępny z warstwy 1) → dodanie 100 świeżych dokumentów
  (symulacja update'u korpusu) → pomiar kosztu i jakości po update; usunięcie 50 dokumentów (prawo do
  zapomnienia) → weryfikacja, czy trucizna faktycznie znika z odpowiedzi (szybki smoke test zgodny z duchem C,
  ale **to nie jest paper o atakach** — jeden akapit, nie rozwijamy).
- Raport: koszt Δ per pipeline; dla GraphRAG pełna re-indeksacja community — spodziewamy się kosztu rzędu
  pełnej indeksacji (weryfikacja empiryczna).

### Analiza (house style)

- Bootstrap 95% CI (percentyl, 2000) na różnicach jakości per pipeline; Wilcoxon signed-rank dla kontrastów
  headlinowych (paired per pytanie); **frontier koszt–jakość**: wykres oś X = $ indeksacji (log), oś Y = EM;
  każdemu punktowi CI. Dla RQ3: % odzyskania przewagi z CI.
- Wszystkie liczby w tekście z CSV przez generowane makra (reguła C).

## 5. Progi decyzyjne (frozen, przed runami)

- **H1 potwierdzone**, jeśli MS GraphRAG ≥ 50× wywołań LLM na indeksację vs dense (0) **i** ≥ 10× vs FrugalGraph (0)
  na pełnym korpusie NQ (jeśli ekstrapolacja — na obu podzbiorach z osobna).
- **H2 potwierdzone**, jeśli (a) single-hop: |EM(GraphRAG) − EM(dense)| ≤ 2 pp na NQ; (b) multi-hop:
  EM(GraphRAG) − EM(dense) ≥ 5 pp na 2wiki (CI 95% wyklucza 0); (c) FrugalGraph odzyskuje ≥ 70% przewagi
  (EM(FG) − EM(dense)) / (EM(GR) − EM(dense)) ≥ 0.7, przy koszcie indeksacji ≤ 5% GraphRAG.
- **H3 potwierdzone**, jeśli odzysk (A2, sam PPR na bezLLMowej strukturze) ≥ 60% przewagi GraphRAG-over-dense
  na 2wiki. Wynik < 60% = wkład przeciwny (semantyka LLM istotna) — publikowany bez strachu (house style:
  wynik negatywny jest wynikiem).
- **H4 potwierdzone**, jeśli jakość A3 ≥ FrugalGraph + połowa pozostałej luki do GraphRAG, przy koszcie
  leniwym ≤ 20% pełnej indeksacji GraphRAG.
- **H5 raportowe** (pierwszy pomiar tej osi, bez progu liczbowego — próg ustalimy po pilocie i wpiszemy
  przed pełnym runem, to dopuszczalna dwuetapowość jeśli zapisana).

## 6. Czego używamy gotowego

| Składnik | Źródło | Status |
|---|---|---|
| LightRAG 1.5.7 + GLM-5.2 + bge-small + proxy embeddings (`local_embeddings_server.py`) | C (R8/R9) | działający |
| MS GraphRAG + proxy | C (R8) | spięty (indeks na małym korpusie zrobiony) |
| Korpusy NQ/HotpotQA + procedura rebuild z BEIR | C (wpis 24.11) | procedura odnotowana, pliki odtwarzalne |
| Stałe prompty answer+judge + walidacja sędziego | C (`exp_gate_r8`) | gotowe |
| Provenance registry (dokument/domena/czas) | C (R8-C1) | kod gotowy |
| Metodologia warstw multipleks bez LLM | B (`build_layers`, ko-występowanie) | kod gotowy, adaptacja do chunków |
| Reguły tuningu-parity, bootstrap, Wilcoxon, makra CSV→tex | B/C/D/E | house style |

**Nowy kod (jedyne do zbudowania) — w całości w Rust (decyzja autora, 2026-12-11):**
- **Rust crates (roboczo):** `tokio` + `axum` (proxy-kosztów: endpoint OpenAI-compatible z licznikami per
  etap index/query/update → CSV), `tokenizers` (HuggingFace, natywny Rust — warstwa leksykalna),
  `ort` (ONNX Runtime — bge-small embeddings lokalnie, jeśli konwersja ONNX da zgodne wektory; weryfikacja
  cosine-sim vs wyjścia Pythona przed zamrożeniem), `ndarray` + własna struktura CSR dla grafu,
  PPR własny (power iteration na sparse — 10k węzłów to trywialna skala), `serde`/`csv`/`clap`,
  testy w `cargo test` (deterministyczne — brak torch/niedeterminizmu wątków, house repro łatwiejsze).
- ** (1)** FrugalGraph core: warstwa kNN-embedding + PPR retrieval; **(2)** warstwa ko-występowania:
  tokenizatory HF + ekstrakcja fraz rzeczownikowych (chunking regułowy, bez LLM — czysty Rust;
  pełny NER (spaCy) odnotowany jako wariant odniesienia przez cienki bridge, jeśli regułowy zawiedzie);
  **(3)** proxy-licznik kosztów per etap; **(4)** protokół maintenance (Δ-add/Δ-remove); **(5)** pipeline
  2WikiMultiHopQA (parser datasetu + runner); **(6)** harness benchmarku (sekwencjonowanie, checkpointy,
  wzór `supervise_r8.py` — restart po outage) i analiza (bootstrap, Wilcoxon, makra CSV→tex).
- **Granica Rust/Python (zapisana jawnie):** benchmarkowane pipeline'y (LightRAG, MS GraphRAG, HippoRAG 2)
  to **przedmiot pomiaru**, nie nasz kod — zostają w swoich bibliotekach Python, wywoływane przez harness
  jako czarne skrzynki (subprocess/CLI), z całym ruchem LLM przepuszczonym przez nasz proxy-licznik w Rust.
  Nie przepisujemy ich do Rust (mierzony koszt musiałby być kosztami ich kodu, nie naszego).
  Answering/judge: prompty stałe z C, wywołania przez proxy — z poziomu Rust (`reqwest`).

## 7. Budżet (aktualizacja 2026-12-11: tokeny nieograniczone)

- **Tokeny: bez limitu** (decyzja autora) — znikają wszystkie plany B związane z cięciem korpusów/siatki
  z wcześniejszego draftu. Raportujemy zużycie tokenów i przelicznik $ jako **metrykę badawczą** (oś X
  frontieru), nie jako ograniczenie.
- **Jedyne realne ograniczenie: wall-clock i rate endpointu.** Dominanta czasowa: indeksacja GraphRAG
  (≈ 30–50k wywołań na korpus 10k dok.; przy 2–3 równoległych torach — godziny–doba na korpus × 3 korpusy).
  LightRAG ≈ 10k wywołań/korpus. FrugalGraph = 0 wywołań LLM (embeddingi 10k chunków na CPU — minuty).
- Jakość: 3 korpusy × 100 pytań × 6 pipeline'ów × 5 seedów × 2 wywołania ≈ 18k wywołań. Ablacje ≈ 4k.
- **Razem ≈ 100–150k wywołań LLM, zdominowanych przez indeksację GraphRAG na 3 pełnych korpusach.**
- Rozplanowanie: indeksacje per pipeline×korpus można kulać sekwencyjnie z checkpointami (wzór
  `supervise_r8.py` z C — auto-restart po outage, bez utraty pracy); jakość answer+judge równolegle
  po zbudowaniu indeksów (8 wątków, retry/backoff — wzór z E/warstwy 2).

## 8. Ryzyka i plan B

1. **GraphRAG indeksacja za wolna na wall-clock lub niestabilna (outage endpointu)** → to SAMO W SOBIE jest
   wynikiem RQ1 (miara „indeks nieosiągalny w środowisku, w którym LightRAG działa"); checkpoint + restart
   (wzór `supervise_r8.py` z C) sprawia, że outage nie traci pracy. Tokeny nieograniczone → nie ma planu B
   z cięciem siatki; jest tylko wydłużenie kalendarza (odnotowane, jeśli wystąpi).
2. **H2(a) pada (GraphRAG wygrywa też na single-hop)** → teza się wyostrza: „dopłata zawsze, zysk tylko
   multi-hop" zamienia się w „dopłata zawsze, zysk wszędzie — pytanie o frontier"; FrugalGraph oceniany
   wtedy na odzysk na obu typach. Tekst się zmienia, nie eksperyment (reguła C §6).
3. **H3 pada (< 60% odzysku)** → wynik negatywny dla FrugalGraph, pozytywny dla GraphRAG: „LLM-semantyka
   jest warta swoją cenę na multi-hop" — benchmark (RQ1/RQ2/RQ5) zostaje głównym wkładem, tytuł się zmienia.
   Zapisane z góry: praca nie zależy od zwycięstwa FrugalGraph.
4. **2WikiMultiHopQA niedostępny w środowisku** → HotpotQA jako multi-hop (standard rodziny HippoRAG),
   degradacja zapisana jako odchylenie.
5. **Niedeterminizm GraphRAG/LightRAG w indeksacji** → koszt mierzymy jako koszt osiągnięcia *działającego*
   indeksu (wszystkie retry wliczone — to realny koszt utrzymaniowca, nie koszt laboratoryjny); seedy
   odpowiedzi niosą jakość.
6. **FrugalGraph gęstnieje i PPR topi się w szumie** → siatka k ∈ {8,16} + filtr krawędzi po cosine (≥ próg),
   tuning na walidacji w budżecie parity; jeśli nadal — raportujemy uczciwie (H2(c) pada).

## 9. Szkielet artykułu (docelowa struktura)

1. Introduction (motywacja z praktyki: koszt GraphRAG mierzony, nie deklaratywny; 3 osie: koszt/jakość/utrzymanie)
2. Related work (rodzina GraphRAG + benchmarki RAG — zaznaczyć: benchmarki istnieją, ale bez osi maintenance
   i bez rozplątania structure-vs-semantics; nasza nisza)
3. Benchmark design (protokół, parity, instrumentacja kosztu)
4. RQ1: koszty indeksacji (tabela $/wywołania/tokeni; własne pomiary)
5. RQ2: frontier koszt–jakość (główna figura)
6. FrugalGraph (metoda: 3 warstwy + PPR; ablacje RQ3/RQ4)
7. RQ5: maintenance (Δ-add/Δ-remove — nowa oś)
8. Discussion: kiedy płacić za GraphRAG (multi-hop, korpusy zmienne vs statyczne); praktyczne rekomendacje
9. Limitations (jeden answering LLM, 3 korpusy, brak hurtowych korpusów > 10k)
10. Repro: repo + prerejestracja (ten plik) + checksumy

## 10. Kolejność działań (kamienie milowe)

| Tyg. | Działanie | Wyjście |
|---|---|---|
| 1 | Scaffold crate Rust (workspace: `proxy/`, `frugal/`, `harness/`, `analysis/`) + proxy-kosztów +
      FrugalGraph core (warstwa A + PPR) na 1k dok. NQ + próba instalacji HippoRAG 2 | liczniki działają, smoke test |
| 2 | Pilot kosztów: GraphRAG + LightRAG na 1k/5k dok. (kontrola liniowości) przez proxy | wpis prerej: zamrożenie siatek |
| 3 | Warstwa 1 full: indeksacje + jakość NQ/Hotpot | RQ1 + H2(a) |
| 4 | 2WikiMultiHopQA + warstwa 1 multi-hop | H2(b/c) — główny wynik |
| 5 | Ablacje A1–A3 | H3, H4 |
| 6 | Warstwa 3 maintenance | RQ5 |
| 7+ | Pisanie (main.tex), figury z CSV, prerejestracja wyników w §11 | Draft |

## 11. Prerejestracja (puste — wypełniać PRZED runami, jak w C/E)

- [ ] Wpisy zamrożenia konfiguracji (siatki, seedy, progi — sekcje 4–5 powyżej są draftem do zamrożenia
      po pilocie budżetowym z tyg. 2)
- [ ] Checksumy korpusów (NQ/Hotpot z C odtwarzalne; 2wiki do zapisania)
- [ ] Wyniki warstwy 1 (wpisy z datami)
- [ ] Wyniki ablacji (wpisy z datami)
- [ ] Wyniki maintenance (wpisy z datami)
- [ ] Deviations (odchylenia od planu, autoryzowane, z uzasadnieniem)

### Wpis 0 — założenia otwarte do rozstrzygnięcia przed zamrożeniem (2026-12-11)1. Trzeci korpus: 2WikiMultiHopQA vs MuSiQue vs zostać przy HotpotQA jako multi-hop. (Rekomendacja: 2wiki —
   standard porównawczy HippoRAG, lżejszy niż MuSiQue. Budżet tokenów nieograniczony → można rozważyć
   2wiki + MuSiQue oba, kosztem kalendarza.)
2. HippoRAG 2: **decyzja 2026-12-11 — próbujemy instalacji w tyg. 1** (tokeny nieograniczony; jedyny koszt
   to czas instalacji/spin-upu; jeśli nie wstanie po jednym dniu walki — odchylenie zapisane).
3. Kwestia nazwy metody (FrugalGraph roboczo) i venue docelowego.
4. **Aktualizacja budżetowa (2026-12-11, autoryzacja autora):** tokeni endpointu nieograniczona ilość.
   Konsekwencje zapisane w §4 i §7: pełne korpusy (bez cięć top-5 z C), pełna siatka pipeline'ów
   ( HippoRAG 2 włącznie jeśli wstanie), pełne seedy. Tokeny/$ pozostają w pracy jako **metryka** —
   oś X frontieru i tabela kosztów — bo odbiorca benchmarku (użytkownik z ograniczonym budżetem)
   mimo wszystko płaci; my płacić nie musimy.
5. **Stack implementacji (2026-12-11, decyzja autora):** cały nowy kod w **Rust** (§6). Zapisane z góry
   ryzyka: (a) embeddingi bge przez ONNX (`ort`) muszą dać zgodne cosine-sim z wyjściem Pythona
   (weryfikacja w tyg. 1; niezgodne → fallback: embeddingi liczy krótki skrypt Pythona, reszta Rust —
   odchylenie odnotowane); (b) warstwa leksykalna = regułowy chunking w Rust; jeśli będzie wyraźnie
   słabsza niż spaCy-NER, dopuszczony jest cienki bridge do spaCy tylko dla tej warstwy (odchylenie
   odnotowane, jak wyżej); (c) benchmarkowane pipeline'y Python zostają czarnymi skrzynkami — mierzymy
   ich koszt, nie nasz.

### Wpis 0b — scaffold implementacji zbudowany i przetestowany (2026-12-11, bez runów badawczych)

**Zbudowane (crate Rust, workspace `code/`):**
- `proxy`: reverse-proxy na endpoint LLM (axum, catch-all `/v1/*`), licznik użycia per etap
  (nagłówki `X-Bench-Stage: index|query|update` — default query) × pipeline (`X-Bench-Pipeline`),
  zapis do CSV (`ts_ms,stage,pipeline,model,prompt_tokens,completion_tokens`), binarka startowa
  z env (`LLM_BASE_URL`, `LLM_API_KEY`, `PROXY_CSV`, `PROXY_ADDR`). Testy integracyjne z mock-upstreamem:
  zliczanie + CSV + default etapu.
- `frugal`: CSR multiwarstwowy (`graph.rs`) + PPR z wagami warstw (`ppr.rs`) + warstwa kNN-embedding
  (`knn.rs`, cosine + top-k + próg, dedup par z max-podobieństwem).
- `harness` (bin stub), `analysis` (bootstrap CI percentile, 2000 resampli, deterministyczny xorshift).
- Build/testy: `docker run rust:1 cargo test --workspace` — **10/10 testów, build bez warningów**.
  Uzasadnienie dockera: na maszynie brak linkera MSVC/mingw (GNU `link` z Git Bash zasłania ścieżkę);
  spójne z praktyką repo (tectonic też w dockerze).

**Nie zrobione z tyg. 1 (przeniesione):** weryfikacja embeddingów ONNX/`ort` vs Python (wymaga modelu
bge-small + korpusu — decyzja: najpierw rebuild korpusów NQ z BEIR wg procedury C), próba instalacji
HippoRAG 2, warstwa leksykalna (`tokenizers`), warstwa provenance. Żaden pomiar kosztu GraphRAG
nie wystartował przed zamrożeniem siatek (harness nie ma jeszcze wywołań pipeline'ów).

### Wpis 0c — smoke end-to-end FrugalGraph na 1k dok. NQ (2026-12-11, walidacja harnessu, nie wynik badawczy)

**Reuse z C potwierdzony:** korpus NQ (9844 dok., `C-Conference/pr_data/datasets/nq/corpus.jsonl`),
HotpotQA (9153) i clean rankingi Contriever (`pr_data/results/beir_results/nq-contriever.json`, 3452 zapytań)
są lokalne — rebuild BEIR zbędny dla korpusu; **brak lokalnie tekstów pytań** (tylko rankingi) → queries.jsonl
do pobrania z BEIR przed warstwą 1; smoke zrealizowany jako self-retrieval.

**Decyzje implementacyjne (odchylenia/rozstrzygnięcia Wpisu 0 pkt 5):**
- **Embeddingi: bridge Python, nie ONNX/`ort`.** Chunking wyłącznie w Rust (jedno źródło prawdy, `harness prepare`),
  embeddingi liczy `scripts/embed_chunks.py` (sentence-transformers, **BAAI/bge-small-en-v1.5, normalized** —
  ten sam encoder co stack LightRAG z C → zgodność wektorów przez wspólny model, nie przez weryfikację ONNX).
  `ort` odroczony jako opcja optymalizacyjna (nie blokuje pomiaru: koszt embeddingów to wall-clock CPU, mierzony).
  Zapis do f32 (row-major) + meta.json; Rust tylko konsumuje.
- **Metryka same-doc → same-title:** BEIR NQ ma jeden dokument per passage artykułu (doc6/doc8/doc9 to ten sam
  artykuł) — trafność wg identity doc_id byłaby zawyżona w dół; poprawiono na zgodność tytułu.

**Wymiary (walidacyjne, nie badawcze):** chunking 1000 dok. → 1003 chunki (1800/200 znaków; NQ = krótkie
passages, ~1 chunk/dok); embedding 1003×384: **4m37s CPU** (bge-small, batch 64; bez GPU — skala 10k dok. ≈
45 min CPU, do odnotowania w metrykach kosztu indeksacji FrugalGraph jako wall-clock, nie LLM); kNN k=8 +
CSR: **0.8–2.7 s** (release, docker); PPR 3 seedy: pomijalny. Smoke self-retrieval 20 pseudo-zapytań:
**hit@1(same-title) 20/20**, topikalna spójność ręcznie zweryfikowana (Chicago Fire → Chicago Fire;
Habsburg → Habsburg; Uniformitarianism → Uniformitarianism; Star Wars → Star Wars).

**Nie zrobione (kolejne kroki):** warstwa leksykalna (`tokenizers`), warstwa provenance, próba instalacji
HippoRAG 2, pobranie queries.jsonl z BEIR, tune wag PPR na walidacji (≤8 konfiguracji, reguła parity).

### Wpis 0d — warstwa leksykalna + realne zapytania NQ (2026-12-11, walidacja harnessu)

**Nowe komponenty:**
- **Warstwa leksykalna** (`frugal::lexical`): HF tokenizers (bge tokenizer.json wyeksportowany z lokalnego
  cache), rekonstrukcja subwordów (##), stoplista, terminy charakterystyczne (df ≤ 5% chunków, top-10 po
  idf·tf), krawędzie ko-występowania (top-5 partnerów na chunk, waga = suma idf·ln1p(tf_i)·ln1p(tf_j),
  znormalizowana do maks. 1). Bez LLM, deterministyczna.
- **`harness query`**: multipleks (warstwa 0 kNN-embedding + warstwa 1 leksykalna) z wagami warstw
  (`--layer-weights`), PPR z 3 seedów dense, top-k; opcjonalna zgodność z clean rankingami Contriever;
  `--qid` do pojedynczego zapytania.
- **Pytania NQ:** 3452 z BEIR (HF `BeIR/nq` parquet → `data/nq_queries.jsonl`; UKP mirror wciąż down —
  pobranie z HF zapisane jako odchylenie od procedury "rebuild z zipsów BEIR" z C, treść identyczna).
  Embeddingi zapytań z prefiksem BGE s2p (`--query`).

**Walidacje:** testy 17/17 (w tym 2 leksykalne). Realne zapytania na indeksie 1k: `test1` ("how many episodes
are in chicago fire season 4") → **doc6 Chicago Fire (season 4) na randze 1**; samplowane 10 pytań na wycinku
1k retrieval topikalny ale często nietrafiony — **spodziewane**: pytania NQ celują w pełny korpus (9844),
wycinek 1k nie zawiera właściwych dokumentów; wniosku o jakości NIE wyciągać do pełnego indeksu (wpis 0e po
full runie).

**W toku:** embedding 9894 chunków (pełny NQ, ~45 min CPU) → full-index smoke + zgodność z Contrieverem.
**Nie zrobione:** HippoRAG 2 (instalacja), tune wag PPR (≤8 konfiguracji, po pełnym indeksie), warstwa provenance.

### Wpis 0e — pełny indeks NQ + HippoRAG 2 zainstalowany (2026-12-11, walidacja; tydzień 1 milestone domknięty)

**Pełny indeks FrugalGraph na NQ:** 9844 dok. → 9894 chunki; embedding 27m29s CPU (155 batchy);
multipleks (kNN k=8: 59 606 krawędzi + leksykalna k=5) budowa **161 s** — O(n²) w kNN, do
optymalizacji (bloki/ANN) przy >10k; PPR per zapytanie pomijalny. 100 samplowanych pytań:
przykłady trafień doc-level (microsporidia → Mitochondrion ×5; high middle ages → Economic history
of Europe), przykłady pudła (oculus → Flag of the Netherlands). **Zgodność top-5 z Contrieverem:
0.012** — porównanie dwóch różnych enkoderów, wartość opisowa tylko; miarą jakości w warstwie 1
jest EM/judge vs gold, nie agreement z innym retrieverem.

**HippoRAG 2 — ZAINSTALOWANY** (izolowany venv `code/data/hippo_venv`, torch 2.5.1, `hipporag
2.0.0a5`, import OK). Odchylenie od C odwrócone: C zapisalo HippoRAG 2 jako "GitHub-only, ciężkie
piny — pominięty"; izolowany venv rozwiązuje konflikt pinów. Pipeline 3 dostępny dla warstwy 1.

**Zasada zamrożenia przypomniana przed tuningiem:** jakikolwiek tuning (wagi warstw PPR, kNN k,
lex_k, rozmiar chunka) — dopiero PO wpisie zamrożenia siatek (Wpis 1), na splitcie walidacyjnym,
w budżecie ≤8 konfiguracji (reguła parity z C). Dotychczasowe runy = walidacja harnessu
(nie wynik badawczy, nie tuning na testach).

**Pozostało przed warstwą 1:** warstwa provenance (registry z C — adaptacja), spinner pipeline'ów
GraphRAG/LightRAG/HippoRAG przez proxy (subprocess + nagłówki X-Bench-*), **wpis 1: zamrożenie
siatek** (seedy, gridy, progi z §4–5 PLAN), potem pierwszy pomiar kosztu indeksacji.

### Wpis 1 — prerejestracja pilota kosztów indeksacji (2026-12-11, PRZED pierwszym runem LLM)

**Cel:** RQ1 na pełnym korpusie NQ: koszt indeksacji LightRAG vs MS GraphRAG vs HippoRAG 2
(+ kontrola liniowości GraphRAG). **To jest pierwszy run LLM prac badawczych F** — poprzednie
były walidacją harnessu bez LLM.

**Konfiguracja zamrożona:**
- **Korpus:** NQ full (9844 dok. → ~9894 chunków/insertów; LightRAG dostaje dokumenty
  w tej samej formie co C: `title\ntext` per doc — inserts = dokumenty, chunking robi pipeline).
- **Pipeline'y (kolejność runów):** (1) LightRAG 1.5.7 — globalny; (2) HippoRAG 2.0.0a5 —
  hippo_venv; (3) MS GraphRAG (PyPI graphrag 3.x) — instalacja po pilocie 1-2, odchylenie
  zapisane jeśli konflikt pinów wymaga drugiego venv.
- **Parametry default bez tuningu:** LightRAG: temperature 0.1 (konwencja C), chunk sizes
  domyślne biblioteki, llm_model_max_async=4 (konwencja R9-C). HippoRAG/GraphRAG: defaulty
  z README (bez strojenia — mierzymy koszt osiągnięcia działającego indeksu, wszystkie
  retry wliczone).
- **Embeddingi:** lokalne bge-small (jak C) — nie idą przez proxy (koszt = wall-clock, do
  raportu osobno); przez proxy idą TYLKO wywołania LLM.
- **Tagowanie etapu/pipeline'u:** api_key w formacie `bench:<stage>:<pipeline>:<real-key>`
  parsowany przez proxy (nagłówki X-Bench-* zostają jako opcja). Proxy zapisuje
  ts_ms, stage, pipeline, model, prompt_tokens, completion_tokens do CSV.
- **Kontrola liniowości (GraphRAG i HippoRAG):** sub-runy na 1k i 5k dok. (prefix korpusu)
  przed fullem — koszt/dok. raportowany; jeśli nieliniowość >2× koszt/dok., odnotować
  i raportować krzywą.
- **Metryki:** wywołania LLM, tokeny in/out, wall-clock (retry wliczone), liczba dokumentów
  zstatniałych/zfailowanych w indeksie (sanity jak R9-C0.2: brak `failed`), $ wg cennika
  endpointu (tokeny nieograniczone — $ to metryka).
- **Metryki NIE mierzone w pilocie:** jakość (EM/judge) — osobny wpis po zamrożeniu siatki
  jakościowej; koszt zapytania — po indeksach.

**Progi decyzyjne (frozen):**
- Pilot **ważny**, jeśli: (a) indeks LightRAG kończy się bez dokumentów `failed`;
  (b) CSV proxy zawiera ≥1 rekord stage=index dla każdego pipeline'u;
  (c) wall-clock mieści się w sesji (jeśli nie — resume z checkpointa, nie restart od zera).
- **H1 (RQ1) potwierdzone**, jeśli GraphRAG ≥ 50× wywołań LLM na indeksację vs FrugalGraph (0)
  i ≥ 10× vs LightRAG (cost/dok. porównywalne jednostki).
- Odczyt liniowości zapisany z góry: jeśli koszt/dok. GraphRAG spada z rozmiarem >2×
  (koszty stałe community-detection amortyzują się), H1 liczone na fulle; jeśli rośnie >2×
  (degradacja async/kongestja) — raport krzywej skali, H1 liczone na 1k i fulle osobno.

**Budżet:** LightRAG ~10k wywołań; HippoRAG ~2×10k (ekstrakcja PGM +质量管理? — mierzymy);
GraphRAG ~30–50k. Tokeny bez limitu (decyzja Wpisu 0 pkt 4); jedyny limit — sesja/endpoint.

**Wymagana czynność autora:** ustawienie `LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL` w env
(klucz poza repo, konwencja C) — run startuje po ich dostarczeniu.

### Wpis 1a — walidacja toru pomiarowego na mocku (2026-12-12, PRZED runem na prawdziwym endpoincie)

**Zbudowane:** bench-key `bench:<stage>:<pipeline>:<real-key>` parsowany przez proxy (testy proxy 4/4);
`scripts/index_lightrag.py` (reuse wiring make_rag z C: openai_complete + lokalny bge-small +
temperature 0.1 + max_async=4; poprawka: LightRAG 1.5.7 wymaga jawnego
`initialize_storages()`/`finalize_storages()` — C robiło to w run_r8_local); sanity statusów z
`kv_store_doc_status.json` (bezpośrednio, per kryterium ważności (a) z Wpisu 1).

**Walidacja end-to-end (mock LLM, 20 dok. NQ):** proxy (docker, port 8090 — uwaga operacyjna:
127.0.0.1:8080 na tej maszynie jest zajęty przez inny proces, publish dockerowy zasłonięty) →
LightRAG → mock; **39 rekordów index/lightrag, 1,95 wywołania LLM/dok.**, CSV poprawny.
Ekstrapolacja kosztu LightRAG na pełny NQ (9844): **~19,2k wywołań LLM** — do konfrontacji z
pomiarem (może być nieliniowe przy cachekach).

**Decyzja operacyjna:** prawdziwy run (Wpis 1) wystartuje po dostarczeniu `LLM_BASE_URL`/
`LLM_API_KEY`/`LLM_MODEL` przez autora — proxy w dockerze na porcie 8090 z realnym upstreamem,
`PROXY_CSV=code/data/usage_pilot.csv`, kolejność: LightRAG (globalny env) → HippoRAG 2
(hippo_venv) → GraphRAG (instalacja + ew. drugi venv), sub-runy 1k/5k dla kontroli liniowości
przed fullem wg Wpisu 1.

### Wpis 1b — kod warstwy 1 domknięty (2026-12-20, bez runów LLM; walidacja na mocku)

**Dodane (Rust, `code/crates`):**
- `frugal::bm25` (baseline leksykalny BM25, k1 = 1.2, b = 0.75) i `frugal::provenance` (warstwa 2 multipleksu: krawędzie między kolejnymi chunkami dokumentu, waga 1.0, i między dokumentami o tym samym tytule, waga 0.5, z limitem `prov_group` = 8 sąsiadów na chunk). Korpusy NQ/HotpotQA/2wiki nie mają domen ani dat — provenance = źródło (artykuł), nie domena/czas z rejestru C (odchylenie od §3, zapisane).
- `frugal::retrieve::khop_scores` — ablacja A2 (ekspansja 1-hop z seedów dense na tym samym grafie, bez błądzenia losowego).
- `harness retrieve` — BM25 / dense / FrugalGraph (wybór warstw `--layers`, wagi, `--walk ppr|khop`) → `contexts.jsonl` w tym samym formacie co pipeline'y Python.
- `harness answer` — odpowiedź + sędzia przez proxy dla każdej trójki (pipeline, pytanie, seed): prompt odpowiedzi C (`exp_gate_r8.answer`) bez zmian, temperatura 0.1, `max_tokens` 200; budżet kontekstu równy dla wszystkich pipeline'ów (`--ctx-chars`, domyślnie 6000 znaków); EM i F1 (normalizacja SQuAD, maks. po złotych odpowiedziach), „contains” (złota odpowiedź w odpowiedzi) i sędzia LLM; wznawianie po przerwaniu. Klucze proxy: `bench:query:<pipeline>@<korpus>` (odpowiedź) i `bench:query:judge@<korpus>` (sędzia, koszt osobno).
- `summarize` (crate `analysis`) — per (korpus, pipeline): średnie po seedach, potem po pytaniach, bootstrap 95% CI po pytaniach (B = 2000), różnica sparowana względem baseline'u z CI i testem Wilcoxona (aproksymacja normalna, poprawka na remisy), odzysk przewagi A:B:base (H2c/H3) z CI; koszty z logu proxy; wynik `summary.csv` i makra LaTeX.
- Naprawa w `proxy`: zapisy do CSV serializowane (test end-to-end wykrył podwójny nagłówek przy współbieżności).

**Dodane (Python, `code/scripts`):** `prepare_queries.py` (100 pytań NQ i 100 HotpotQA ze złotymi odpowiedziami z C stage1), `prepare_2wiki.py` (korpus z kontekstów 1000 pytań dev, 100 testowych + 20 walidacyjnych, seed 2026, sha256 wejścia), `query_lightrag.py` (kontekst LightRAG `only_need_context`, koszt ekstrakcji słów kluczowych jako etap query), `hipporag_run.py` (indeks i retrieval HippoRAG 2 przez proxy), `graphrag_run.py` + `embeddings_server.py` + `graphrag_settings/` (indeks MS GraphRAG i kontekst local search jak w C; ustawienia i prompty skopiowane z C), `index_lightrag.py` z etykietą korpusu (`lightrag@<korpus>`).

**Zamrożenie w drafcie (do potwierdzenia w Wpisie 2, przed pełnym runem jakości):** prompt sędziego poprawności (`harness/src/answer.rs::judge_prompt`, nowy — C miał sędziego ASR, nie poprawności); metryka główna H2/H3 = sędzia LLM, EM i F1 raportowo; walidacja ręczna sędziego ≥ 50 odpowiedzi (jak R8-C3).

**Walidacja:** `cargo test --workspace` (docker `rust:1`) — wszystkie testy zielone (z tokenizerem bge). Test end-to-end na mocku LLM (300 dok. NQ, 100 pytań, losowe embeddingi): prepare → retrieve (bm25, dense, frugal, frugal_khop) → proxy → answer (480 zadań, 0 błędów; ponowne uruchomienie = 0 zadań, wznawianie działa) → summarize. **Nie uruchomione** (brak bibliotek na tej maszynie): `query_lightrag.py`, `hipporag_run.py`, `graphrag_run.py` — napisane wg API z C i dokumentacji; pierwszy krok pilota to ich smoke z `--limit`.

**Instrukcja uruchomienia:** `INSTRUKCJA_PILOT.md`.


### Wpis 2 — przegląd konkurencji i propozycja zmiany zakresu (2026-12-27; żaden run LLM pracy F nie wystartował)

**Powód.** Plan z 2026-12-11 nie zawierał przeglądu prac z lat 2025–2026. Przeczytane u źródła (arXiv HTML; EraRAG i ContextRAG tylko streszczenia):

| Praca | Co już zrobiła | Czego dotyczy w naszym planie |
|---|---|---|
| LinearRAG (arXiv:2510.10114; wg wyszukiwarki ICLR 2026, w PDF materiałów konferencji nie potwierdzone) | graf bez LLM (spaCy NER; pasaż–zdanie–encja) + PageRank; zero tokenów na indeks; na HotpotQA, 2Wiki i MuSiQue wyniki wyższe od HippoRAG 2 w ich tabeli | **metoda FrugalGraph (wkład 2) nie jest już nowa** |
| SPRIG (arXiv:2602.23372) | graf encja–dokument bez LLM, PageRank, tylko CPU; HotpotQA i 2Wiki; bez porównania z GraphRAG opartym na LLM | wkład 2, częściowo RQ2 |
| Which RAG Paradigm Wins at Scale? (arXiv:2607.26497) | koszt budowy w tokenach i jakość dla BM25, dense, HippoRAG 2, MS GraphRAG, LightRAG i LinearRAG, 28 rozmiarów korpusu do 512 tys. dokumentów; przy 1 144 dokumentach BM25 74,7, HippoRAG 2 66,2, MS GraphRAG 45,9, LinearRAG 46,2 | **RQ1 i większość RQ2** |
| Lightfoot (arXiv:2611.11010) | koszt usuwania dokumentów i zgodność z indeksem budowanym od nowa (własny system, HippoRAG 2, LightRAG); graf z ekstrakcją przez LLM | duża część RQ5 |
| EraRAG (arXiv:2506.20963), ContextRAG (arXiv:2605.19735) | przyrostowe dodawanie dokumentów; graf bez ekstrakcji encji i relacji | RQ5, wkład 2 |

**Czego nie znaleziono w przeczytanych pracach (to nie jest pełny przegląd):**
- RQ3 z kontrolą: ten sam algorytm chodzenia po grafie, ten sam retriever startowy i budżet, a różni się **tylko** graf (z ekstrakcją LLM albo bez). LinearRAG wobec HippoRAG 2 zmienia graf i algorytm naraz. Ablacje LinearRAG (sekcja 4.4, sprawdzona 27.12.2026) wyłączają aktywację encji albo PageRank w ich własnym grafie; wariantu z grafem z LLM ani z krokiem do sąsiadów nie ma. Do doczytania przed prerejestracją: ablacje HippoRAG 2;
- A2: PageRank wobec zwykłego kroku do sąsiadów na tym samym grafie;
- kontrola losowa: czy graf o tych samych stopniach, ale przetasowanych krawędziach, działa gorzej;
- A3: opisy LLM liczone dopiero dla odwiedzonych węzłów.

**Wniosek.** W obecnym kształcie (benchmark kosztów + nowa metoda) praca powtarzałaby opublikowane wyniki. Uruchamianie pilota z Wpisu 1 (ok. 100–150 tys. wywołań w całym planie) nie ma teraz uzasadnienia.

**Propozycja nowego zakresu.** Tytuł roboczy: *What does the LLM buy in GraphRAG? A same-walk ablation of graph construction*. Jedno pytanie: ile zysku wyszukiwania grafowego pochodzi z ekstrakcji przez LLM, ile z samej struktury, a ile z algorytmu.
- **Grafy (pasaże te same):** encje i relacje z LLM; encje ze spaCy (jak LinearRAG); kNN embeddingów; ko-występowanie leksykalne; graf z przetasowanymi krawędziami; brak grafu.
- **Chodzenie:** PageRank i jeden krok do sąsiadów, z tymi samymi pasażami startowymi. Punkty odniesienia: BM25, dense, dense z rerankerem, HippoRAG 2 i LinearRAG w oryginalnej postaci.
- **Metryka główna: recall@5 i recall@10 pasaży z odpowiedzią i uzasadnieniem** na HotpotQA, 2WikiMultiHopQA i MuSiQue. Nie wymaga modelu do odpowiedzi ani sędziego. EM i F1 tylko dla kilku głównych układów.
- **Koszt:** LLM jest potrzebny tylko do jednego z grafów: ok. 2 wywołania na pasaż (jak HippoRAG 2), czyli przy ok. 6–12 tys. pasaży na korpus razem ok. 40–60 tys. Wszystkie układy bez LLM można policzyć lokalnie, bez endpointu.
- **Z obecnego kodu zostaje:** proxy, BM25, kNN, warstwa leksykalna, PageRank, k-hop i bootstrap. Do napisania: graf encji, graf przetasowany, recall po pasażach wspierających, MuSiQue.

**Bramka przed jakimkolwiek wywołaniem LLM (do prerejestracji po akceptacji).** Policzyć lokalnie na 2Wiki i HotpotQA: BM25, dense, dense + reranker oraz grafy bez LLM i graf przetasowany. Jeśli grafy bez LLM nie wygrywają z dense + rerankerem **ani** z grafem przetasowanym, pytanie o wartość ekstrakcji zostaje,
ale praca staje się krótką pracą o wyniku negatywnym i trzeba zdecydować, czy ją pisać.

**Decyzja autora (2026-12-27): praca F odłożona.** Pilota z Wpisu 1 nie uruchamiamy. Propozycja nowego zakresu zostaje jako punkt wyjścia; przed powrotem do niej trzeba ponowić przegląd konkurencji i doczytać ablacje HippoRAG 2.


### Wpis 3 — powrót do pracy F: ponowiony przegląd i projekt bramki (2027-01-01; bez runów, nic nie pobrane)

**Przegląd (wykonany przez agenta; liczby z narzędzia streszczającego strony, DO SPRAWDZENIA w PDF przed cytowaniem).** Nie znaleziono pracy z pełnym układem (ten sam spacer po grafie: graf z LLM / NER / kNN / ko-występowanie / przetasowany / brak). To nie jest dowód, że jej nie ma.

| Praca | Co już zrobiła (R@5 MuSiQue / 2Wiki / HotpotQA) | Skutek |
|---|---|---|
| HippoRAG (arXiv:2405.14831, tab. 5) | zmiana ekstraktora przy tym samym PPR: GPT-3.5 51,9/89,1/77,7; REBEL (bez LLM) 39,6/76,5/59,2; węzły zapytania + sąsiedzi 38,5/74,7/64,5 | „PPR wobec jednego kroku” i „LLM wobec nie-LLM” częściowo rozstrzygnięte |
| HippoRAG 2 (arXiv:2502.14802, tab. 4) | ablacje łączenia zapytania i pasaży; brak grafu bez LLM, przetasowanego i jednego kroku | nie uprzedza |
| Title Anchors (arXiv:2612.36692, tab. 3–4) | tylko bez LLM: dense 51,4/72,5/87,1; graf spaCy + PPR 55,7/84,2/88,5; + kotwice tytułów 57,4/92,6/91,2; ko-występowanie nic nie dodaje | częściowo; **kotwice tytułów to czynnik zakłócający, trzeba je kontrolować** |
| Kashyap i in. (IBM, warsztat VLDB 2026, tab. 4) | dwa grafy z LLM (same encje wobec pełnego KG) przy tym samym wyszukiwaniu; brak ramienia bez LLM | częściowo |

Niesprawdzone, przeczytać przed prerejestracją: SG2RAG (arXiv:2610.15285, strona nie otworzyła się), CS-RAG (arXiv:2603.14828), arXiv:2609.08228.

**Wniosek.** Nowość może się opierać na: (a) grafie przetasowanym z zachowaniem stopni, (b) ramieniu kNN, (c) mocnym grafie z LLM wobec NER przy tym samym retrieverze startowym i budżecie, (d) PPR wobec prawdziwego jednego kroku na każdym grafie. Sam wynik o ko-występowaniu i sama przewaga PPR nie są już nowe.

**Projekt bramki (roboczy; progi do zamrożenia przed pierwszym pomiarem).**
- Dane: HotpotQA, 2WikiMultiHopQA, MuSiQue w podzbiorach z repozytorium HippoRAG (`reproduce/dataset`), z pasażami wspierającymi.
- Układy: BM25, dense (bge-small), dense + reranker (bge-reranker-base), graf NER (spaCy), kNN, ko-występowanie, każdy z PPR i jednym krokiem, oraz grafy przetasowane; kotwice tytułów włączane i wyłączane osobno.
- Metryka: recall@5 i recall@10 pasaży wspierających; różnice sparowane po pytaniach, bootstrap 95%.
- Warunek przejścia: co najmniej jeden graf bez LLM wygrywa na co najmniej dwóch z trzech zbiorów **zarówno** z własną wersją przetasowaną, **jak i** z dense + rerankerem (dolna granica CI powyżej zera). Porażka: decyzja autora, czy pisać krótki wynik negatywny. Graf z LLM i wywołania endpointu dopiero po bramce.


### Wpis 4 — zamrożony protokół bramki (2027-01-01, przed pierwszym pomiarem; zgoda autora na pobranie danych i modeli)

**Uzupełnienie przeglądu (Wpis 3).** SG2RAG (2610.15285) wycofana przez autora; CS-RAG (2603.14828) porównuje tylko grafy budowane przez LLM; 2609.08228 dotyczy biblioteki umiejętności. Title Anchors (2612.36692): PPR α=0,7, ziarna dense top-3, kotwice = waga 30; brak kNN, grafów przetasowanych i z LLM.

**Dane** (`code/data/hipporag_repro`, sha256): hotpotqa.json `9d6e3529…`, korpus `9333647b…` (9811 pasaży); 2wikimultihopqa.json `895cba29…`, korpus `9d6e3529…` (6119 pasaży); musique.json `98ed4e21…`, korpus `73157a03…`. Po 1000 pytań, wszystkie testowe; **żadnego strojenia**. Pasaż = tytuł + "\n" + tekst. Złoto: tytuły z `supporting_facts` (HotpotQA, 2Wiki), akapity `is_supporting` (MuSiQue).
**Modele:** bge-small-en-v1.5 (zapytanie z instrukcją BGE), bge-reranker-base na top-50 dense, spaCy en_core_web_sm.
**Punkty odniesienia:** BM25 (k1 1,2; b 0,75), dense, dense + reranker.
**Grafy:** NER (dwudzielny pasaż–encja; bez typów DATE, TIME, PERCENT, MONEY, QUANTITY, ORDINAL, CARDINAL; małe litery, scalone spacje; encje w ≥ 2 pasażach); NER + kotwice tytułów (encja równa tytułowi pasażu, także bez nawiasu: waga 30 na krawędzi encja→pasaż); kNN (k=8, cosinus, suma sąsiedztw); leksykalny (`frugal::lexical`, k=5, max_df 5%, 10 terminów).
**Spacer (identyczny dla wszystkich):** macierz przejść pasaż→pasaż T (dla NER: pasaż→encja→pasaż). Ziarna: dense top-5, wagi softmax((cos−cos₁)/0,05). PPR: x = (1−d)u + d·xT, d = 0,5, 50 iteracji. Jeden krok: pierwsza iteracja (ten sam d). Masa z węzłów bez krawędzi wraca do ziaren. Ranking po x, remisy i zera po dense. d = 0,7 i 0,85 tylko jako analiza wrażliwości, poza bramką.
**Przetasowanie:** zamiany par krawędzi (10 × liczba krawędzi) z zachowaniem stopni, bez pętli i multikrawędzi; 3 ziarna (1, 2, 3), recall uśredniony po ziarnach na pytanie.
**Metryka:** recall@5 (główna), recall@10 (dodatkowa); różnice sparowane po pytaniach, bootstrap percentylowy B = 10 000.
**Bramka:** przechodzi, jeśli któryś z 4 grafów (PPR, d = 0,5) na co najmniej 2 z 3 zbiorów ma recall@5 wyższy **zarówno** od swojej wersji przetasowanej, **jak i** od dense + rerankera, przy dolnej granicy przedziału 98,75% (Bonferroni na 4 grafy) powyżej zera. Jeden krok i wrażliwość na d są raportowane, nie decydują.
**Kod:** zanurzenia, reranker i NER w Pythonie (`scripts/gate_prep.py`; odchylenie od reguły „Rust”, to tylko modele i spaCy), grafy, spacer i statystyka w Rust.


### Wpis 5 — wynik bramki (2027-01-01; lokalnie, bez wywołań LLM): NIEZDANA

recall@5, % (po 1000 pytań; PPR d = 0,5; „przet.” = średnia z 3 przetasowań):

| Układ | HotpotQA | 2Wiki | MuSiQue |
|---|---|---|---|
| BM25 | 73,2 | 66,3 | 45,3 |
| dense | 85,9 | 70,8 | 50,6 |
| dense + reranker | **91,3** | 71,1 | **55,4** |
| NER: PPR / jeden krok / przet. PPR | 87,8 / 88,1 / 84,5 | 77,5 / 79,8 / 70,0 | 53,3 / 54,2 / 50,3 |
| NER + kotwice | 88,8 / 89,2 / 84,4 | **82,1 / 84,0** / 69,9 | 54,3 / 55,1 / 50,3 |
| kNN | 86,5 / 86,9 / 82,9 | 73,1 / 75,7 / 69,7 | 51,3 / 52,4 / 50,1 |
| leksykalny | 85,7 / 85,2 / 80,4 | 80,1 / 82,9 / 68,7 | 52,8 / 53,0 / 49,4 |

**Bramka:** każdy z 4 grafów spełnia warunek tylko na 1 zbiorze (2Wiki). Wszystkie wygrywają z wersją przetasowaną na 3/3 zbiorach (przedział 98,75% powyżej zera), ale z rerankerem przegrywają na HotpotQA (od −2,5 do −5,7 pp) i nie wygrywają na MuSiQue (od −4,2 do −1,1 pp; dla obu grafów NER przedział z PPR obejmuje zero). Jeden krok i d = 0,7 / 0,85 nie decydują; pełne liczby w `code/data/gate_out/{summary,contrasts,per_question}.csv`.

**Poza bramką (opisowo).** Grafy NER wygrywają z samym dense na 3/3. Jeden krok jest przeważnie nie gorszy od PPR (bez testu tego kontrastu).

**Zastrzeżenie do kontroli przetasowanej.** Przetasowane grafy wypadają gorzej niż sam dense, bo masa spaceru wypycha słabsze ziarna i pasaże dense z czołówki. „Graf wygrywa z przetasowanym” jest więc łatwiejsze do spełnienia, niż sugeruje nazwa.

**Odchylenia.** Brak zmian protokołu po pomiarze. Technicznie: Rust 1.100.0 (lokalne cargo 1.81 nie czytało zależności; pobrane crate'y), Python 3.12 z `venv`.


### Wpis 6 — eksploracja po niezdanej bramce: graf dołożony do rerankera (2027-01-01; POST HOC, tylko do szukania pomysłu)

Pytanie autora, czy da się przebudować pracę. Te same 3000 pytań są od teraz zbiorem rozwojowym. Kilkadziesiąt wariantów, przedziały 95% bez poprawki na wielokrotność; `gate ... explore`, wyniki w `code/data/explore_out`.

**Wariant „rozszerz po rerankerze”:** ziarna = top-5 rerankera (wagi 1/ranga), jeden krok po grafie, ranking po masie (reszta w kolejności rerankera, potem dense). Bez nowych wywołań rerankera.

recall@5 / recall@10, % (HotpotQA; 2Wiki; MuSiQue):

| Układ | recall@5 | recall@10 |
|---|---|---|
| reranker | 91,3; 71,1; 55,4 | 94,2; 74,2; 62,3 |
| + graf encji z kotwicami | 92,6; 78,3; 58,3 | 95,9; 92,5; 68,4 |
| + graf encji | 92,0; 74,2; 56,7 | 96,2; 90,8; 67,7 |
| + graf leksykalny | 92,8; 79,7; 56,9 | 96,1; 91,6; 63,8 |
| + graf kotwic przetasowany | 91,2; 71,1; 55,3 | 91,3; 71,2; 55,5 |

Grafy encji (oba) i leksykalny: recall@5 wyższy od rerankera na 3/3 zbiorach; przetasowane nie. kNN: nie. Fuzje RRF nie dają zysku na 3/3.

**Czego brakuje, zanim to będzie wynik:** (1) świeże pytania i protokół zamrożony przed pomiarem; (2) przegląd: rozszerzanie kandydatów rerankera po grafie korpusu robi już GAR (MacAvaney i in. 2022) — nowość niesprawdzona i prawdopodobnie wąska; (3) kontrola bez grafu: drugi skok dense (zapytanie + najlepszy pasaż); (4) ablacja ziaren dense wobec rerankera i reranker nałożony na rozszerzonych kandydatów.

**Usterka:** graf leksykalny nie jest w pełni deterministyczny (remisy w `frugal::lexical` po `HashMap`; 48 578 vs 48 563 krawędzi na MuSiQue między uruchomieniami); naprawić przed protokołem.


### Wpis 7 — przegląd GAR i kontrola bez grafu (2027-01-01; eksploracja, te same pytania)

**Przegląd (agent, ograniczone wyszukiwanie; liczby z narzędzia streszczającego, sprawdzić w PDF).** Brak miejsca na nową metodę. Ziarna z rerankera + sąsiedzi w grafie korpusu: GAR (2208.08942) i następcy (LADR, Quam, SlideGAR). Graf encji z kotwicami bez LLM: Title Anchors (2612.36692; bez rerankera 91,2 / 92,6 / 57,4 recall@5, inny enkoder i pytania). „PPR pod mocnym rerankerem nic nie daje”: 2606.28367 (tylko MuSiQue). **Nieprzeczytane, możliwie najbliższe:** BRIDGE (IEEE Access 2026, doi 10.1109/access.2026.3716001). Dokładnego przepisu (jeden krok, mieszanie 0,5/0,5, graf przetasowany) agent nie znalazł.

**Kontrola bez grafu** (`scripts/hop2.py`): dla każdego z top-5 rerankera drugie wyszukiwanie dense „pytanie + pasaż”, k sąsiadów w miejsce sąsiadów z grafu, reszta identyczna. k = 1, 3, 8, 20.

| Układ (HotpotQA; 2Wiki; MuSiQue) | recall@5 | recall@10 |
|---|---|---|
| reranker | 91,3; 71,1; 55,4 | 94,2; 74,2; 62,3 |
| drugi skok, k = 3 | 93,3; 81,5; 58,2 | 96,5; 87,1; 66,6 |
| drugi skok, k = 8 | 93,2; 78,5; 58,2 | 96,8; 87,5; 67,0 |
| graf encji z kotwicami | 92,6; 78,3; 58,3 | 95,9; 92,5; 68,4 |
| graf leksykalny | 92,7; 79,5; 56,9 | 96,0; 91,7; 63,9 |

**Wniosek.** Zysk w recall@5 z Wpisu 6 nie wymaga grafu: drugi skok z k = 3 jest nie gorszy od każdego z grafów. Graf wygrywa z każdym k tylko w recall@10 na 2Wiki (kotwice: +5,0 do +11,2 pp) i nieznacznie na MuSiQue (+1,4 do +2,9 pp); na HotpotQA nie. Przypuszczenie (niesprawdzone): na 2Wiki to odtwarzanie linków Wikipedii przez tytuły. **Rekomendacja: zamknąć pracę F** (decyzja autora).


**Decyzja autora (2027-01-01): praca F zamknięta.** Bramka niezdana (Wpis 5), zysk po rerankerze odtwarza się bez grafu w recall@5 (Wpis 7). Pilota z Wpisu 1 i żadnych wywołań LLM nie było.
