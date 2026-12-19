# Lateral Phishing as a Violation of the Organizational Communication Graph

Repozytorium dwóch powiązanych artykułów o detekcji phishingu ukierunkowanego
na grafie komunikacji organizacji + pakiet reprodukcyjny eksperymentów.

| Katalog | Zawartość |
|---|---|
| `A-Journal/` | Artykuł A (journal, Elsevier CAS): kaskadowy lateral phishing, temporal GNN vs detektory wolumetryczne, kontrola time-shuffle, walidacja Enron + SNAP |
| `B-Conference/` | Artykuł B (konferencja IEEE): multiplex grafu wiedzy domenowej, cross-layer inconsistency, rhythm-leak pitfall na Enronie |
| `code/` | Pakiet reprodukcyjny: generator populacji, warstwy grafu, detektory, skrypty eksperymentów i **przeliczone wyniki CSV** (`code/results/`) |

Wszystkie liczby w artykułach pochodzą wprost z plików `code/results/*.csv`.

## Odkrycia i wyniki

### Artykuł A (JNCA) — lateral phishing jako naruszenie grafu komunikacji w czasie

Wyniki po rundzie R11 (30.11.2026): harness multi-week (3 tygodnie = 2 tyg. historii + tydzień
ataku), **ocena detektorów wyłącznie na tygodniu ataku** (poprzednie liczby liczyły się na
wszystkich tygodniach — sam numer kubełka dawał wtedy AUC 0.89), rytm generatora per-seed
zgodny z wyroczną, benign 85/15 w rytmie, bit rytmu usunięty z uprzęży cb (wariant 2).
Przed/po w `code/results/R11_CHANGES.md` + `R11_numbers_po.csv`.

- **Hierarchia detektorów** (kaskada, graf 150 kont, 5 seedów, attack-week eval): **ręczny
  kontekst 0.85** prowadzi (czujność 0.12), statyczny GNN 0.84, temporal GNN 0.81 ≈ 1-hop 0.81,
  COMPA 0.77 w rankingu ale z najlepszą czujnością (0.24). **Nauczony temporal GNN nie daje
  przewagi nad cechami ręcznymi** (wyrocznia: 0.86 vs 0.89); tasowanie czasu go nie porusza
  (0.82→0.82) — stara przewaga 0.92±0.03 i jej znikanie po shuffle były artefaktem oceny na
  wszystkich tygodniach (kontrola samego numeru kubełka: 0.66). TGN z PyG: 0.83 (3 seedy).
  Bez bitu rytmu kontekst trzyma 0.81, GNN spada do 0.74.
- **Atak rozłożony w czasie (stealth, 20 seedów, emp główny)**: COMPA nigdzie nie ma sygnału
  (0.49–0.59, czujność ≤0.03); **kontekst ręczny prowadzi przy K≤2** (K=1: 0.61 emp / 0.72 det,
  czujność 0.04/0.15), temporal GNN wyrównuje od K=3 i wygrywa w blast (0.82 vs 0.79). Kontrasty
  parowane det: **ctx vs COMPA +0.15–0.27 AUC, p<1e-3, δ≥0.89**; tgn vs COMPA +0.08–0.25;
  tgn vs ctx: ctx wygrywa K≤2 (δ −0.64/−0.92), tgn od K=5.
- **Bit rytmu po naprawie generatora**: pod wyroczną **rhythm-only = 0.77–0.79 na każdym K**
  (ataki ~70% off-rhythm vs benign 15% — stara wartość 0.50 „slot-indistinguishable" była
  artefaktem rytmu z seeda 0); estymacja etykietowo-ślepa głodzona nadawcami bez historii
  (44% ataków K=1, ale też 40–47% legalnej tygodnia ataku) — 0.53 przy K=1, 0.69 w blast.
- **Uprząż cb (wariant 2, bez bitu rytmu)**: w reżimie skrytym **statyczny GCN 0.79 dominuje**
  (vs temporal 0.66, +0.126, δ=0.92; vs COMPA +0.198, δ=1.00); kontrast główny żyje: temporal vs
  COMPA **+0.072, p=4e-4, δ=0.73**, reczny vs COMPA +0.046 (p=0.001), temporal vs reczny remis
  (+0.026, p=0.20).
- **Granica modelu zagrożeń**: sygnał wymaga fan-outu ≥ 2 — atak chirurgiczny na jednego
  odbiorcę jest niewidoczny (0.48–0.53). Propagacja nie jest konieczna (volume 0.69–0.83,
  temporal 0.75–0.93 przy p_inf=0). Precursor nosi sygnał stealth hoppera (0.66→0.51 przy K=1
  bez cechy). Trudne negatywy (fale legalne, R13 po przeniesieniu na protokół 3-tygodniowy):
  kontekst ręczny odporny (0.85→0.86→0.84), temporal GNN 0.81→0.81→0.79 (hard waves
  już nie pomagają), volume 0.77→0.75.
- **Indukcyjnie (niezależne organizacje)**: kontekst ręczny najlepszy na każdej skali
  (0.86 / 0.84 / 0.87 przy 19/30/200 firmach), nauczony GNN 0.83/0.79/0.81, volume trzyma
  czujność 0.22–0.29 — nauczona część sygnału najmniej przenośna, w rankingu również.
- **Walidacja na prawdziwych topologiach** (bez zmian w R11 — real-grafo nie przeliczane):
  Full-density Enron (~228/kubełek): volume (COMPA) 0.98–0.99 dominuje reżimy plain (czujność do
  0.85); reżim adaptive (nieograniczony) scina volume do 0.86 z prawie czterokrotną degradacją punktu
  pracy (0.81→0.22) i żaden detektor nie odzyskuje straty. SNAP (prawdziwy zegar, 10 seedów):
  volume prowadzi 0.82–0.92, GNN wygrywa jedyny blok (CollegeMsg blast 0.90, kontrola permutacji
  0.66); **adaptive bounded** (najbliższe aktywne kubełki, H≤7 dni) degraduje volume dalej
  (0.78/0.75), ale sonda czasu pokazuje: mediana opóźnienia iniekcji tylko 1.2–1.4 dnia (vs
  14–51 dni unbounded), sam czas iniekcji separuje 0.73–0.86 AUC — część przewagi volume nad
  adaptacyjnym insiderem to struktura czasu wstrzyknięcia. Lekcja: gęstość tła to wybór
  pierwszorzędny.
- **Granice operacyjne**: przy realnej częstości (1:10⁴) na punkt pracy COMPA (r=0.26) przypada
  ~390 fałszywych alarmów; detektory odbiorcze pracują niżej (r=0.10–0.11, ~1000 FA); reżim
  skryty r≤0.15 → narzędzie triage, nie autonomiczna obrona. Szum etykiet najszybciej degraduje
  model nauczony (temporal 0.70→0.58 przy 20% szumu, COMPA tylko 0.59→0.57).
- **Fuzja detektorów (R15/R17, prerejestracja b11e7bf)**: regresja logistyczna na rangach
  percentylowych trzech detektorów, uczona na wynikach out-of-fold (GroupKFold-5 po ofiarach);
  fuzja rangowa (średnia rang, bez uczenia) jako punkt odniesienia. **H3 niepotwierdzona w
  brzmieniu ścisłym**: fuzja OOF najlepsza/równa najlepszemu w 23/26 reżimów, ale istotnie
  gorsza przy pojedynczym nośniku (K=1, Δ=+0.061) i na Enronie w reżimie skrytym (Δ≈+0.01,
  kontekst 0.99 dominuje). H4 (fuzja rangowa wystarcza) niepotwierdzona: 15/26. H5 (incydentowa)
  niepotwierdzona: 9/11 (fail: legal stealth i stealth K=5; przeliczone 19.12.2026). Kaskada domyślna: fuzja 0.892±0.008 AUC (więcej niż kontekst z wyrocznią
  0.887), czujność 0.32; fale legalne 0.89/0.87; w metrykach incydentowych wariant rangowy
  trzyma 94% kampanii przy budżecie 1/1000 (przeciwko COMPA 87%). Fuzja weszła do A (R17) jako
  decyzja autorska post-hoc — pełna tabela w suplemencie S9; wyniki: `r15_*_perseed.csv`,
  `r15_verdicts.csv`, `r15_real_verdicts.csv`, dumpy `scores/*_oof_*.parquet`.

### Artykuł B (IEEE) — multiplex grafu wiedzy i rhythm-leak pitfall

- **Multiplex + warstwy**: AUC 0.70→0.875 (warstwy strukturalne+OSINT) i likwidacja 100% fałszywych alarmów na legalnych nowych nadawcach.
  Uczciwa kontrola (tasowanie **tylko** warstw OSINT) pokazuje jednak, że zysk niosą kontakty+rytm, a OSINT
  dokłada ~0.08 AUC pod rytmem estymowanym z historii (~0.03 pod rytmem z generatora) — wartość metody leży po stronie fałszywych alarmów, nie wykrywania podszywek
  (zimna impersonacja: czujność 0.04 przy FPR 1%). Nowy tc-split lokalizuje ten margines: na plasterku
  "znany nadawca" multipleks nic nie zmienia (0.79=0.79), na plasterku "w rytmie" (atak mimicry)
  0.58→0.64, na "nowym nadawcy" 0.81→0.90 — tasowanie OSINT cofa oba plasterki, więc to przyczynowy
  wkład OSINT. Przy 100% fabrykacji OSINT multipleks spada do 0.71 przy kontroli shuffle 0.53
  (krzywa pełna: 0.88/0.81/0.74/0.69/0.69/0.71 przy 0–100%), a fałszywe alarmy na nowych nadawcach
  wracają (1.4%) — pełny fałszywy slad jest nierozróżnialny od prawdziwego.
- **Odkrycie metodyczne — rhythm-leak pitfall**: rytm nadawcy liczony na pełnej historii zawyża czujność
  detektora rytmu do 0.73 przy FPR 1%; uczciwy podział czasowy (rytm z wczesnych 60%) daje **0.00 nawet przy
  FPR 5%**, bo ponad 5% legalnej poczty wypada poza uczciwie policzonym rytmem. Pełny multiplex trzyma
  czujność **0.14 (AUC 0.82)** — warstwy strukturalne liczone z wczesnych 60%, jak rytm. Ostrzeżenie dla
  całej klasy detektorów behawioralnych.
- **Susceptibility (miara detektorowa, nie ludzka)**: ekspozycję ofiary napędza **kanał ataku, nie ranga** —
  zimna impersonacja zostawia strukturalną podłogę Susc=1.000 (czułość 0.00 przy FPR 1%); w kanale
  lateral podłoga ≥0.96 (compromised 0.956), a executive jest najbardziej narażony (0.985) —
  bogatsze osadzenie w grafie nie kupuje ochrony.
- **Fuzja graf+treść**: treść i graf zawodzą na różnych atakach (treść widzi atak z błędem treściowym 0.997,
  ale jest ślepa na mimikrię 0.50; graf odwrotnie 0.86), a fuzja trzyma się blisko lepszego z nich w każdym
  reżimie — argument za systemem hybrydowym.

## Uruchomienie eksperymentów

### Wymagania

- Python 3.12 (wystarczy CPU; GPU niewymagany)
- Pakiety: `numpy`, `pandas`, `scikit-learn`, `lightgbm`, `torch`, `torch-geometric`
  (wersje zbliżone do: lightgbm 4.6, scikit-learn 1.8, torch 2.x, torch-geometric 2.x)
- Korpus Enron (maildir) — publiczny, wypakowany poza repozytorium;
  domyślna ścieżka w skryptach: `../projects/personalized-phishing-defense/code/data/enron/maildir`
  (do zmiany w nagłówkach plików `code/experiments/exp_enron_*.py` oraz `code/experiments/exp_cascade_enron.py`)
- Grafy SNAP (`email-Eu-core`, `CollegeMsg`) — **dołączone** w `code/data/realgraphs/`

### Mapa: tabela w artykule → skrypt → wynikowy CSV

| Tabela / figura | Skrypt (`code/experiments/`) | CSV (`code/results/`) |
|---|---|---|
| A: hierarchia detektorów (Tab. 1) | `exp_cascade.py` | `exp_cascade.csv` |
| A: library TGN (wiersz Tab. 1) | `exp_cascade_tgn.py` | `exp_cascade_tgn.csv` |
| A: stealthy attacker (Tab. 2) + audyt rytmu | `exp_cascade_stealth.py` | `exp_cascade_stealth.csv`, `exp_cascade_stealth_tc.csv` |
| A: baselines (a)/(b) (Tab. 3) | `exp_cb_stealth.py [surgical]` | `cb_hopper_stealth.csv`, `cb_surgical_fanout.csv` |
| A: label noise (Tab. S4) | `exp_cb_stealth.py labelnoise` | `cb_labelnoise.csv` |
| A: sweep p_inf (Tab. S2) | `exp_cascade_sweep.py` | `exp_cascade_sweep.csv` |
| A: walidacja indukcyjna (Tab. S3) | `exp_cascade.py org [scaleN=…]` | `exp_cascade_org*.csv` |
| A: Enron pełna gęstość (Tab. 6a) | `exp_cascade_realtime_enron_full.py` | `exp_cascade_realtime_enron_full.csv` |
| A: SNAP z prawdziwym zegarem (Tab. 6b) | `exp_cascade_realgraphs_temporal.py` | `exp_cascade_realgraphs_temporal.csv` |
| A: protokół sampled (suplement S4) | `exp_cascade_realtime_enron.py`, `exp_cascade_realgraphs.py` | `exp_cascade_realtime_enron.csv`, `exp_cascade_realgraphs.csv` |
| A: kontrasty statystyczne | `cascadebench.experiments.headline_ci` | `cb_headline_ci.csv`, `cb_headline_contrasts.csv` |
| B: multiplex vs contacts (Tab. inv1) | `exp_multiplex.py` | `exp_multiplex.csv` |
| B: ablacja warstw | `exp_extended.py` | `exp_ablation.csv` |
| B: **kontrola shuffle tylko OSINT** | `exp_osint_shuffle.py` | `exp_osint_shuffle.csv` |
| B: rhythm-leak @FPR 1/2/5% (Tab. enronsplit) | `exp_enron_temporal_split.py` | `exp_enron_temporal_split.csv` |
| B: spójność jawna vs konkatenacja | `exp_consistency.py` | `exp_consistency.csv` |
| B: susceptibility (Tab. susc) | `exp_susceptibility.py` | `exp_susceptibility.csv` |
| B: fusion graf+treść | `exp_content_fusion.py` | `exp_content_fusion.csv` |

Pełna mapa: `code/README.md`. Figury: `code/analysis/plot_cascade.py` i `plot_figures.py`
(czytają `code/results/*.csv`, piszą PDF-y figur).

### A3 (recenzja wewnetrzna r2 / R11): dwa harnessy i dlaczego liczby „volume" roznia sie miedzy tabelami

W paczce sa DWA harnessy o roznych protokolach benign (oba z jedna regula przyczynowosci
zdarzeniowej po A1 — liczniki i cechy widza wylacznie zdarzenia o scisle wczesniejszym
znaczniku czasu t(e) = kubelek + pozycja na liscie). **R11: ocena w OBU harnessach na
tygodniu ataku** (przy WEEKS>1; tygodnie historii zasilaja tylko estymatory).

1. **harness domyslnej kaskady** (`exp_cascade._simulate`): atak = naiwna kaskada
   (P_INFECT=0.6, H=4), benign = punktowy ruch kontaktow W RYTMIE nadawcy (60/kubełek,
   85/15, rytm per-seed). Uzywaja go: Tab. S2 (sweep p_inf), Fig. S5 (krzywa FPR),
   Tab. 1 (hierarchia). Po R11: COMPA 0.78 z czuloscia 0.26 (rankuje nizej niz przed
   R11 — ocena attack-week zabiera jej separujacy sygnal numeru kubełka).
2. **harness stealth** (`exp_cascade_stealth._simulate_stealth`): atak skryty/blast,
   benign matched 3:1 PO RYTMEM NADAWCY (R11-A3: slot losowany raz, bucket = week*T+slot;
   bylo kubełek niezalezny od slotu → benign 28-30% w rytmie). Po R11 COMPA 0.49-0.59
   na calym gridzie. **harness cb** (`cascadebench.build_scenario`): po R11-A5 (wariant 2)
   BEZ bitu rytmu (kolumna 0.5) i bez kontrol oracle — w uprzęży jedno-okresowej est
   zwraca same NaN, a bit z wyroczni byl odwracany przez mimikre (45-48% atakow w rytmie
   vs 18-20% legalnych). Uzywaja go: Tab. 2 (stealth sweep), Tab. 3 (baselines),
   kontrasty Wilcoxona (headline-CI) — w tym statyczny GCN (+0.126 nad temporalnym).

Tozsamosc modeli (A3): **„Temporal GNN" w Tab. 1 to klasa `TemporalGNN` z
`exp_cascade.py`** (TGN-lite z GRU-pamiecia, 120 epok, 5 ziaren) → po R11 0.818/0.103.
Wiersz „Library TGN" to oficjalny TGN z PyG (`exp_cascade_tgn.py`) → 0.827, a „TGN-lite /
TGAT-lite" z Tab. S1 to ta sama architektura trenowana w `exp_cascade_arch.py`
(100 epok; po R11: GRU 0.818, attn 0.817) — roznice rzędu 0.01 AUC to epoch-count +
niedeterminizm watkow, nie rozne modele.

### Komendy

```bash
cd code

# pojedynczy eksperyment (np. stealth, 20 seedów, ~2 h CPU):
python experiments/exp_cascade_stealth.py

# wszystkie eksperymenty po fixach (5 równoległych ścieżek, OMP=4):
bash experiments/run_reruns2.sh lane1  # panel cb (COMPA/hopper/hopper-no-precursor/reczny/TGN)
bash experiments/run_reruns2.sh lane2  # exp_cascade + org/scale + sweep + arch + tgn
bash experiments/run_reruns2.sh lane3  # Enron (split + kaskady blast/stealthy) + stealth sweep
bash experiments/run_reruns2.sh lane4  # headline-CI + mechanism + fpr + realgraphs + compromised
bash experiments/run_reruns2.sh lane5  # NOWE: legal_cascade + tc_split + osint_shuffle + multiplex

# figury z nowych CSV:
python analysis/plot_cascade.py
```

Odtwarzalność: eksperymenty są deterministyczne (nasılıwańe `seed`), z dwoma zastrzeżeniami:
liczba wątków torch może dawać różnice rzędu ±0.01 AUC między maszynami, a LightGBM
zaleca się `n_jobs=1` (przy wielu wątkach na Windows trening bywa o rzędy wielkości wolniejszy).

## Kompilacja artykułów

Kompilacja przez tectonic w Docker (bez instalowania LaTeX-a):

```bash
docker run --rm -v "$PWD/A-Journal://work" -w //work fabianhauser/tectonic main.tex
docker run --rm -v "$PWD/A-Journal://work" -w //work fabianhauser/tectonic supplementary.tex
docker run --rm -v "$PWD/B-Conference://work" -w //work fabianhauser/tectonic main.tex
```

## Naprawione wycieki danych (leak-aware)

Wcześniejsza wersja pakietu miała trzy usterki, usunięte przed przeliczeniem WSZYSTKICH wyników:

1. **momentum** (baseline path-based) liczył wysyłki z przyszłych kubełków `[b, b+W]` → okno przeszłe `[b−W, b−1]`
2. **liczniki volume/COMPA** liczone na całym strumieniu (w tym zbiór testowy) → tylko kubełki `< b`
3. **cechy węzłów GNN** ze stopni liczonych na całym strumieniu → tylko ze splitu treningowego

Zasada po fixie: każda cecha strumieniowa liczona wyłącznie z przeszłych kubełków (≤ b−1),
zgodnie z pamięcią modelu temporalnego. Szczegóły: komentarze `% ZMIANA` w plikach `.tex`.

Korpus Enron jest publiczny (Klimt & Yang, 2004); nie jest dołączony do repozytorium
ze względu na rozmiar — wystarczy wypakować oryginalny maildir i wskazać ścieżkę.

### Artykuł C (IEEE, roboczy) — graf wiedzy jako narzędzie i cel ataku

Trzecia publikacja kompletu: knowledge graphs jako narzędzie operacyjne (CTI KG,
note-grafy, GraphRAG) i jako powierzchnia ataku (fabrykacja OSINT, trucie korpusu,
fabrykacja trójek). Dwa tory ewaluacji: kontrolowany (multipleks 150 person z flagami
fabrykacji) i publiczny (FB15k-237). Wyniki:

- **Detekcja sfabrykowanych krawędzi (RQ1) — negatywny**: przy fabrykacji i.i.d. z
  rozkładu łącznego cechy istnienia są bez mocy (AUC ~0.50), kontrola permutacji 0.50;
  pozorny sygnał spójności (0.56–0.65) to artefakt definicji genuineness (ujawniony).
- **Trucie GraphRAG-lite (RQ2)**: atak zoptymalizowany pod zapytanie (recepta PoisonedRAG)
  korumpuje 100% top-5 ofiar; bramka spójności (wsparcie wewn. LUB ≥2 niezależne ślady
  OSINT) zeruje go przy k=0 — atakujący musi posadzić ≥2 niezależne sfałszowane publiczne
  ślady na ofiarę. Cena na czystym korpusie: 92.5% ofiar traci z top-5 legalny
  międzyorganizacyjny jedno-faktowy ślad (lekcja FP z artykułu B).
- **FB15k-237 (RQ3)**: spójność relacyjna (wspólni sąsiedzi) ranguje sfabrykowane trójki
  AUC 0.71–0.72 przy cechach istnienia 0.52 (kontrast Wilcoxon p=0.005, δ=1.0, 10 ziaren);
  ale sens@FPR1% ≈ 0 (podłoga izolowanych trójek prawdziwych) — narzędzie triażu, nie filtr
  progowy.
- **Wyścig zbrojeń feature-by-feature**: fabrykator path-preserving (tail z 2-hop sąsiedztwa
  h — przeciwnik ZNA cechę wspólnych sąsiadów) neutralizuje ją: cn AUC 0.71→0.56, combined
  0.72→0.59, a najlepszą cechą staje się suma stopni (0.71) — czyli dokładnie ta, którą
  fabrykatory marginalne uczyniły bezużyteczną. Sygnał nie znika, tylko się przemieszcza.
- **Bramka w dwóch trybach**: hard (skip) i soft (demote ×0.25) — oba zerują atak
  zoptymalizowany przy k=0; tryb demote to ranking-prior dla analityka (nic nie jest ukrywane).

| Tabela w C | Skrypt (`code/experiments/`) | CSV (`code/results/`) |
|---|---|---|
| C: fabrykacja OSINT (Tab. I) + kontrasty | `exp_fab_detection.py` | `exp_fab_edge_detection.csv`, `exp_fab_contrasts.csv` |
| C: kontrola warstwowana artefaktu etykiety (RQ1) | `exp_fab_stratified.py` | `exp_fab_stratified.csv` |
| C: trucie GraphRAG-lite (Tab. II) | `exp_rag_poison.py` | `exp_rag_poison.csv` |
| C: FB15k-237 (Tab. III) + kontrasty | `exp_kg_poison_fb15k.py` | `exp_kg_poisoning.csv`, `exp_kg_contrasts.csv` |

FB15k-237 pobierany do `code/data/fb15k237/` (publiczny, ConvE repo). Trzy skrypty są
czystym stdlib (bez sklearn) i deterministyczne (C1/C3: 10 ziaren; C2: 5 ziaren).
