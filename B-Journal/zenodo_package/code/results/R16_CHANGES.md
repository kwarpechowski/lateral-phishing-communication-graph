# R16_CHANGES — domknięcie A przed wysyłką do JNCA (stan 0a23be4 → R16)

Data: 2.12.2026. Zasada: każda zmieniona liczba „było → jest → źródło"; tabele generowane
skryptem z CSV w repo.

## Część I — tab:incident

### I1/I3 — jedna kanoniczna ścieżka liczenia
- Nowy `code/analysis/a_incident.py` **zastępuje** `r14_incident.py` (usunięty;
  `r14_incident.csv` → `r14_incident_replaced_by_a_incident.csv`). Tabela
  `tab:incident` jest generowana przez `gen_tables.incident()` z
  `code/results/a_incident.csv` (wstawiona przez `\csname @@input` zamiast wpisanych
  wartości).
- Rozbieżność bylo/jest wyjaśniona: stary `r14_incident.py` liczył `sc >= thr`
  (remisy odpalaają → COMPA K=1 @1/1000 = 0.57 przy 314 FP/1000), wartości wpisane
  do tabeli w R15 liczyły `sc > thr` (remisy nie odpalają → 0.00). Obie semantyki
  błędne przy ~2% odrębnych wyników COMPA (I3).

### I2 — próg i budżet
- Próg kalibrowany na ruchu legalnym **połączonym z 20 seedów** reżimu (dumpy są
  tylko z tygodnia ataku; opisane w podpisie jako kalibracja na porównywalnych
  organizacjach). Faktyczny FP/1000 zapisany w `a_incident.csv` dla każdej komórki.
- Remisy: **wartość oczekiwana** — `p_tie = (budżet_liczba − #legalnych_powyżej) /
  #legalnych_na_progu` na puli; kampania z maksimum równym progowi liczona jako
  `p_tie`. Bez RNG, deterministycznie (opisane w podpisie).
- Komórki „n/a" przy faktycznym FP > 1,5 × budżet: **1 komórka** — stealth K=1,
  kontekst @1/1000 (faktyczny FP 1,51/1000).

### Było → jest (tab:incident, budget 1/1000; źródło: a_incident.csv)

| komórka | było (R15, ręcznie) | jest | źródło |
|---|---|---|---|
| kaskada COMPA @1/@5/@10 | 0.96/1.00/1.00 | **0.87/1.00/1.00** | a_incident.csv |
| kaskada kontekst | 0.65/0.96/0.99 | **0.53/0.96/0.97** | a_incident.csv |
| kaskada temporal GNN | 0.25/0.47/0.64 | **0.12/0.24/0.40** | a_incident.csv |
| mediana czasu (COMPA/kontekst/GNN) | 0/1.8/1.5 kubełka | **0/2/1** | a_incident.csv |
| K=1 COMPA/kontekst/GNN | 0.00/0.16/0.15 | **0.00/n/a/0.01** | a_incident.csv |
| K=2 | 0.04/0.26/0.28 | **0.03/0.06/0.03** | a_incident.csv |
| K=3 | 0.18/0.41/0.28 | **0.07/0.29/0.13** | a_incident.csv |
| K=5 | 0.38/0.57/0.25 | **0.21/0.38/0.12** | a_incident.csv |
| K=999 | 0.45/0.62/0.36 | **0.34/0.54/0.14** | a_incident.csv |

Akapit dla analityka i podpis przepisane z nowych liczb (87% kaskad natychmiast;
stealth: ≤1% przy K=1, ≤6% przy K=2, 54% vs 34% przy K=999); potrójny myślnik
usunięty z podpisu; „K=1" nazwane wprost.

## Część N — nieaktualne liczby po Tab. 3 na 20 seedach

| miejsce | było | jest | źródło |
|---|---|---|---|
| results.tex (static GNN) | 0.85 / czułość 0.10 | 0.84 / 0.12 | exp_cascade_weeks3.csv (20 seedów) |
| results.tex (kontrola numeru kubełka) | 0.66 | 0.67 | jw. |
| results.tex (wiersz bazowy fal) | „matches the ordering… (0.78/0.86/0.82, 5 seeds)" | „identical… (0.77/0.85/0.81, 20 seeds)" | jw. + exp_legal_cascade |
| podpis Tab. 3 | „20 seeds" | dodane „library TGN row: 3 seeds" (już było po R15) | — |

Naprawa kanoniczna: **repo `exp_cascade_weeks3.csv` było 5-seedowe → jest 20-seedowe**
(backup `exp_cascade_weeks3_5seed.csv`; CI przeliczone `boot_ci` → `ci/exp_cascade_weeks3_ci.csv`);
`tab_detectors.tex` regenerowany z generatora (zgodny z ręczną wersją z R15).
Pozostałe trafienia starych wartości (0.86/0.78/0.82/0.71/390) cytują Tab. 4/5/6/8 — bez zmian.

## Część J — wymogi JNCA

### J1 — twierdzenia o pomieszaniu czasu (wynik)
`code/analysis/j1_perm_ci.py` → `a_perm_ci.csv` (30 par; tabela w suplemencie **S7**,
`tab_permci.tex`, pełne CI; wiersz 1-seedowy Enron adaptive_bounded pominięty).

**Zostają (CI dolne > 0, nazwane wprost):** Enron full-density blast/stealthy (det,
oba detektory); CollegeMsg adaptive_bounded/adaptive_unbounded (temporal GNN);
matched core: blast/stealthy (det, oba detektory, oba grafy) + stealthy emp (kontekst,
oba grafy).
**Usunięte (CI obejmuje 0):** symulacja (Tab. 3: 0.81→0.81 — przepisane w 7 miejscach:
T1 w introduction, intro l.49, roadmapa RQ1, results l.397, discussion, kryterium
effectiveness w model.tex i results.tex — kryterium przeformułowane na „kontrole
ablacji z CI zamiast założeń"); Enron adaptive_unbounded/stealthy emp; Eu-core
adaptive. Abstrakt/highlights nie zawierały tych twierdzeń — bez zmian.

### J2 — Fig. 4
`plot_cascade.py: fig_stealth` rysowała `timing="det"` — **jest `timing="emp"`** (jak
Tab. 4). Kontrola `j2_fig_check.py`: **OK** (figura = dane Tab. 4 do 2 miejsc).
Podpis uzupełniony („Empirical send-gap timing, as in Tab. 4").

### J3 — deklaracja AI
Tytuł sekcji: „Declaration of generative AI and AI-assisted technologies in the
manuscript preparation process" ✓; pierwsze zdanie ze wzorca ✓; zakres (i)–(iv)
(dodane (iv): kod generujący rysunki i tabele z plików wyników) ✓; ostatnie zdanie
ze wzorca ✓; akapit „Role of the AI agent" w Methodology zgodny ✓.

### J4 — CRediT
Sekcja i `\credit{}` przy nazwiskach: bez „Experiments", sama taksonomia, zgodne
ze sobą. Propozycja roli = punkt J4 zadania (**TODO-AUTOR: potwierdzić**).

### J5 — strona tytułowa
Pełne adresy: Kozminski University (ul. Jagiellońska 57/59, 03-301 Warszawa),
NASK (ul. Kolska 12, 01-045 Warszawa) — **TODO-AUTOR: zweryfikować na stronach
instytucji** (wg zadania; nie weryfikowano w sieci).

### J6 — abstrakt
Skróty rozwinięte (GNN→graph neural network, GCN→graph convolutional network,
AUC→area under the receiver-operating curve, FPR→false-positive rate, K=5→„when a
carrier contacts five"); żargon opisany („independent message-path harness",
„sparse background", rytm prawdziwy vs estymowany ślepo). Liczniki:
**source/tex 250, pdf 243, abstract_plain.txt 245** — wszystkie ≤ 250.
`A-Journal/abstract_plain.txt` utworzony (bez LaTeX-a, do formularza).
Marker w `wc_abstract.py` zaktualizowany (nowy pierwszy wers abstraktu).

### J7 — bibliografia
- 27 wpisów `@misc` z eprint: dodane `doi=10.48550/arXiv.<id>` + `note={Preprint}`.
- Wersje recenzowane jako primary: `arp2022dos` (USENIX Security 2022), `zhang2018link`
  (NeurIPS 2018); arXiv jako „Preprint:" w note.
- `urldate` (dostęp 2.12.2026, URL-e **zweryfikowane w sieci**): leskovec2014snap,
  fbi2024ic3, enron2015dataset, paranape2017eucore, leskovec2017collegemsg.
- Dane jako `@dataset`: Enron (CMU, wersja May 7, 2015), SNAP email-Eu-core-temporal,
  SNAP CollegeMsg, Zenodo (10.5281/zenodo.24708875, v1) — cytowane w Data availability.
- Oprogramowanie: LightGBM (Ke i in., 2017), PyTorch (Paszke i in., 2019),
  scikit-learn (Pedregosa i in., 2011) + `code/requirements.txt` z wersjami.
- 4 pozycje z verify_bib_report.md rozstrzygnięte (leskovec2014snap: www+urldate;
  lin2021phishpedia: USENIX 2021, DOI nie istnieje; priebe2005scan: DOI
  10.1007/s10588-005-5378-z potwierdzony Crossref; zhang2018link: NeurIPS 2018).

### J8 — język
„favour"→„favor" ✓; zaimki „he/his"→„the attacker/they" (conclusion ×2, results ×3) ✓;
„Declaration of competing interests" zostaje ✓. (codespell/aspell niedostępne w
środowisku — kontrola pisowni przez grep kluczowych przypadków.)

### J9 — paczka
`make_submission.sh` rozszerzony: `Figure_3.pdf`/`Figure_4.pdf` (kopie pod nazwami
Elsevier), `supplementary.pdf` buildowany w paczce, `abstract_plain.txt`, bez
`abstract_*long*`, opcjonalna kontrola pdflatex+bibtex z czystego katalogu
(pdflatex **niedostępny lokalnie** — TODO-AUTOR: odpalić raz na maszynie z TeX Live
lub zdać się na tectonic-build paczki). Paczka zbudowana, tekst submission = oryginał ✓.

## Kontrole końcowe
- verify.sh: buildy A main/supp/B/C/doktorat **OK**, testy **OK**, tex-duplines **OK**,
  highlights **OK**; pattern-scan → **TODO-AUTOR** (SCAN_PATTERNS_FILE, jak R12–R15).
- pdftotext/pypdf: `oindent|extbf|extit|ewline` = 0; `??` = 0; literal `---`/`--` = 0
  (A main); strony: A main 27, supp 10.
- sync_highlights: OK.

## TODO-AUTOR (decyzje autora, niepodjęte przez agenta)
1. **J3/J4**: potwierdzić nazwę narzędzia w deklaracji AI („Claude Code, Anthropic";
   poprzednio „Claude-based") i proponowane role CRediT.
2. **J3**: wzmianka o AI w podpisach Rys. 3–4 — gotowe zdanie do wklejenia (jeśli
   wymagane przez redakcję): „This figure was generated by the AI-assisted analysis
   pipeline described in the declaration of generative AI; all plotted values come
   from the archived result files."
3. **J5**: zweryfikować adresy afiliacji na stronach instytucji.
4. **J8**: czy w narzędziu deklaracji JNCA wpisać zatrudnienie w NASK; czy wskazać
   NASK w Funding (obecnie „no specific grant").
5. **J9**: odpalić kontrolę pdflatex+bibtex na maszynie z TeX Live; opcjonalnie
   graphical_abstract.pdf (≥1328 px szerokości).
6. **Pattern scan**: SCAN_PATTERNS_FILE (jak w R12–R15).
7. **Część R/R15**: czy fuzja out-of-fold idzie do rozprawy, czy do osobnej pracy
   (patrz R15_CHANGES.md).

## Poprawki po przeglądzie (2.12.2026, wieczór)

### P1 — próg per-seed tam, gdzie legal ≥ 1000/seed (zanizanie GNN)
Wspólny próg zaniżał GNN (skala wyników różni się między modelami z seedów: przy puli
GNN w kaskadzie miał 0 FP w 15/20 seedach, w jednym 10/1000 — detekcja spadała
0.25→0.12). Zasada (a_incident.py): próg per-seed, gdy mediana legalnych ≥ 1000
(kaskada 1680, legal ×3, K=999: mediana 1269); pula tylko przy K≤5 (66–941 legalnych).
Kolumna `calibration` w a_incident.csv. Było → jest (budget 1/1000):

| komórka | było (pula) | jest (per-seed) |
|---|---|---|
| kaskada COMPA | 0.87 | **0.96** |
| kaskada kontekst | 0.53 | **0.64** |
| kaskada GNN | 0.12 | **0.25** (zgodnie z diagnozą recenzji) |
| K=999 COMPA/kontekst/GNN | 0.34/0.54/0.14 (pula) | **n/a/0.74/n/a** (per-seed; FP 1.55/1.45/1.58 — COMPA i GNN > 1,5× budżet → n/a) |
| K≤5 | bez zmian (pula nadal) | jw. |

Podpis tab:incident i akapit analityka przeliczone (96% kaskad; K=999: tylko kontekst
trzyma budżet, 74%).

### P2 — autorzy CollegeMsg
Było: „Plexus et al.; Leskovec, Jure" (2006) — **błędne**. Jest (zweryfikowane na stronie
SNAP): `@dataset{panzarasa2009collegemsg}` — **Panzarasa, Pietro and Opsahl, Tore and
Carley, Kathleen M.** (2009, JASIST 60(5):911–932), zbiór w wersji pochodzącej od
T. Opsahla; cite w Data availability zaktualizowane.

### P3 — abstrakt, zdanie o rytmie
Było: „Aligning attack timing with the sender's true rhythm flags it" (mylące).
Jest: „A detector feature built on the sender's true rhythm flags attacks".
Wyrównano liczbę słów (usunięto „nearly" przed „four-fold").

### P4 — podwójny identyfikator arXiv (weber2019antimoney i pozostałe preprinty)
Wpisy @misc z doi 10.48550/arXiv.* miały także `eprint`/`archivePrefix` → referencja
pokazywała arXiv:1908.02591 i doi 10.48550/arXiv.1908.02591 jednocześnie. Pole
`eprint`/`archivePrefix` usunięte z tych wpisów (doi + note Preprint zostają);
wpisy opublikowane (z własnym DOI wydania) bez zmian — to nie dublowanie.

## Poprawka 2 (frakcyjny budżet — koniec z n/a)

Recenzja: przy ~1270 legalnych/seed budżet 1/1000 = 1.27 alarmu; próg kwantylowy nie
trafia ułamka → faktyczny FP 1.45–1.58/1000, a reguła 1.5× tniała dokładnie między
detektorami (ctx 1.45 zostawał, COMPA 1.55 / GNN 1.58 → n/a), więc zdanie „tylko
kontekst mieści się w budżecie" było artefaktem rozdzielczości progu, nie różnicy
między detektorami; analogicznie n/a ctx przy K=1 (1.51).

**Naprawa** (`a_incident.py: calibrate`): budżet frakcyjny k = b/1000·N rozdzielany
W WARTOŚCI OCZEKIWANEJ po odrębnych wartościach malejąco — wartości odpalają całością
dopóki mieszczą się w k, pierwsza niemieszcząca się odpala z p = (k−zużycie)/n_v.
Każda komórka ma dokładnie budżet w oczekiwaniu (FP = 1.00/1000 per-seed wszędzie);
reguła 1.5×, kolumna `na` i „n/a" w tabeli USUNIĘTE.

Było → jest (budget 1/1000):

| komórka | było (próg kwantylowy + reguła 1.5×) | jest (frakcyjny) |
|---|---|---|
| kaskada COMPA/kontekst/GNN | 0.96/0.64/0.25 | **0.87/0.58/0.21** |
| K=1 kontekst | n/a (FP 1.51) | **0.00** (bez n/a) |
| K=999 COMPA/kontekst/GNN | n/a / 0.74 / n/a | **0.46/0.68/0.26** |
| K=2/3/5 (pula) | 0.03/0.06/0.03; 0.07/0.29/0.13; 0.21/0.38/0.12 | 0.03/0.06/0.03; 0.07/0.29/0.13; 0.20/0.38/0.12 (neliczne zmiany zaokrągleń) |

Zdanie „at K=999 only the context keeps the budget" USUNIĘTE (artefakt progu);
podpis i akapit analityka przeliczone (kaskada 87%; K=999: kontekst 68% vs wolumen
46% vs GNN 26%). Podpis opisuje teraz rozbiór frakcyjnego budżetu w wartości
oczekiwanej zamiast reguły n/a.

**Bibliografia**: „T. Opsahl" w tytule CollegeMsg wychodził małymi literami (bibtex
lowercase poza klamrami) — dodane {T.~Opsahl}.
