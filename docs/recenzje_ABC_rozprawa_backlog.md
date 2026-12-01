# Recenzje wewnętrzne A/B/C + rozprawa — backlog zmian (2026-11-17)

## Fala końcowa (2026-11-18) — wykonane

**Bib (weryfikacja sieciowa zakończona):**
- `priebe2005scan`: DOI był ZŁY (10.1007/s10588-005-4094-7 → 404) → poprawiony na **10.1007/s10588-005-5378-z** (Crossref: CMOT 11(3):229-247 ✓) w A-Journal i B-Conference bib.
- `wang2021certified` (rozprawa): dodany brakujący 4. autor **Neil Zhenqiang Gong** + DOI 10.1145/3447548.3467295 (Crossref ✓).
- `arp2022dos` ✓ (DataCite: arXiv DOI aktywny, USENIX Sec'22), `egele2013compa` ✓ (NDSS'13, brak DOI — normalne), `cidon2019high` ✓ (rzeczywisty USENIX Sec'19, sec19-cidon.pdf — zarzut z iter.1 że to "S&P Magazine" był fałszywy).
**Front matter rozprawy (wg odpowiedzi użytkownika):** Instytut Informatyki / Katedra Cyberbezpieczeństwa; promotor: dr hab. Bogdan Księżopolski, prof. ALK; udział autorów 90/10 (dodany akapit + TODO na oficjalne druki); artykuł A: status "w przygotowaniu" (niezłożony); tytuły A/B/C wypełnione z manuskryptów; konferencja B: TODO pozostaje (venue nie wybrane). UWAGA formalna: większość polskich procedur wymaga, by artykuły-podstawa były przynajmniej złożone przed złożeniem rozprawy — do monitorowania.
**I3-7 (rq2_detection_f100.csv):** nie ruszane ręcznie — na maszynie działa eksperyment R8 (LightRAG, stan "esc4ms" — multi-seed, uruchomiony 2026-11-18, procesy python aktywne, exp_gate_r8.py pisze m.in. rq2_detection_r8_*.csv). Po zakończeniu przebiegu: zweryfikować nowe pliki, zastąpić/usunąć skorumpowany rq2_detection_f100.csv, nagrać md5.
Kompilacja rozprawy po zmianach: OK (0 błędów/undefined).

**Pozostałe otwarte:** wyniki biegnącego eksperymentu R8 (multi-seed) → aktualizacja Limitations/numerów w C po zakończeniu; decyzja o venue artykułu B; rq2_detection_hotpot.csv z compute node; drugi pipeline MS GraphRAG + drugi victim model (prerejestracja R8-C2, uruchomione); depozyt Zenodo + DOI (A/B) — przed submisją; oficjalne druki oświadczeń ALK.

---

## (Archiwum) Naprawy iteracji 3 — WYKONANE (w tym nowe wymagania użytkownika)

**Niezależność A/B/C (wymóg użytkownika):** usunięte WSZYSTKIE widoczne odwołania między pracami — C: 14 przeredagowań (definicja multipleksu samodzielna w C; "companion papers/paper B/A" → neutralne sformułowania; grep=0 w tekście widocznym wszystkich trzech prac); A: 2 ("companion study"→neutralne, "companion study's persona generator"). Komentarze % zostawione. Weryfikacja końcowa: grep w A/B/C widoczny tekst = 0 trafień. Bib: brak autoscytowań.
**Rysunki do C (wymóg użytkownika):** dodane 2 figury — Fig.1 (TikZ, schemat pipeline RQ2b: atakujący recipe-5/esc → korpus → retriever → bramka → LLM, czarno-biała), Fig.2 (pgfplots, ASR vs próg m∈{1,2,3}: recipe-5 0.96/0.93/0.91 NQ + 0.81 flat HotpotQA, meaningful 0.38/0.32/0.28, escalation 0.90/0.91 — wszystkie wartości z CSV). Artykuł C: 8 stron, 4 tabele + 2 figury.
**I3-1..6:** wykonane — A: "SS4"×2 w supp naprawione, Sec. S6→S7, stary komentarz 830/3300 usunięty; B: tab:layers → table* + p{} (overfull 636pt→0), tab_fabrication footnotesize (20.7pt→0), 0.57/0.58 doprecyzowane "of that run" (weryfikacja CSV: 0.58=baseline, 0.57=osint-shuffle run — obie poprawne, z różnych wierszy), komentarz 0.50→0.51-0.53; C: akapit EM zawężony do recipe-5 (obniża Hotpot: 0.54-0.55) vs meaningful (podnosi oba korpusy), zakres hard-only; rozprawa: fabrykacja 0,68 dopreczytowana (poprawna — kontakty degradują do 0,68 przy 50%; recenzja iter.3 częściowo fałszywy alarm), +0,08 estymowany/+0,03 generator (rozdz.5:570), off-hours "0,01@1% (do 0,15 przy FPR 5%)", 0,56–0,64 (rozdz.7), "≈0,50" (rozdz.4:281), "pełny protokół 100 pytań: n=490/247" (rozdz.6:272), komentarz rozdz.3.
**Kompilacja końcowa:** A main+supp (z xr-hyper) OK, B OK (overfull tab:layers zniknął), C OK (pgfplots renderuje), rozprawa OK — 0 błędów, 0 undefined refs.

Pozostałe (poza edycją tekstu): I3-7 regeneracja rq2_detection_f100.csv (uszkodzone wiersze, brak genuine) + md5; rq2_detection_hotpot.csv z compute node; multi-seed RQ2b, walidacja LLM judge, drugi pipeline MS GraphRAG, drugi victim model (C); DOI Zenodo + TODO Funding (A/B); % TODO(user) front matter rozprawy (wydział, stopień promotora, tytuły/statusy publikacji, udziały); weryfikacja bib sieciowa (arp2022dos, priebe2005scan); rozważenie usunięcia pilotowego gate_results.csv z paczki C.

---

## (Archiwum) Iteracja 3 — ustalenia


**Cross-check: 24/24 pozycji iteracji 2 naprawionych i zgodnych; zero nowych rozjazdów.** Pozostałe drobne usterki:

| # | Praca | Zadanie | Lokalizacja |
|---|---|---|---|
| I3-1 | A | REGRESJA iter.2: `Tab.~S\ref{stab:...}` (podwójne S → "SS4" w PDF) zostało w 2 captionach figur suplementu (naprawiono w main, zapomniano w supp) | supplementary.tex:157,166 |
| I3-2 | A | "Supplementary Sec.~S6" (opis drugiego harnessu) — po przenumeracji S6=seeds, harness jest w S7 | results.tex:249 |
| I3-3 | B | tab:layers overfull hbox 636pt — tabela wystaje poza kolumnę (uszkodzenie składu): `table*` lub skrót opisów | B main.tex:370-395 |
| I3-4 | B | tc-split: "contacts+rhythm level 0.58" vs 3 linie dalej "0.57" (baseline z innego uruchomienia?) — ujednolicić/doprecyzować | B main.tex:435-439 |
| I3-5 | C | Akapit EM: "they raise/lower" przypisuje zbiorczo — w CSV meaningful PODNIOSŁ EM na Hotpot (0.73-0.76), obniża tylko recipe-5; zawęzić podmiot do recipe-5 + odnotować meaningful | C main.tex:526-536 |
| I3-6 | Rozpr. | rozdz.5:352 "kontakty 0,68" vs tab:m-inv1 0,70 (0,697) — rozstrzygnąć; rozdz.5:570 margines OSINT "+0,03" vs rozdz.7:55 "+0,08" (+0,03 = rytm generatora, plasterki z R8 → +0,08); rozdz.5:408 "0,01–0,15" bez źródła; rozdz.7:81 "0,56–0,65" vs rozdz.6 "0,56–0,64"; rozdz.4:281 "0,50 na każdym K" → "≈0,50"; rozdz.6:272 "pełny protokół, n=100" vs ASR z 30-pytaniowego slice — doprecyzować | rozdz.5:352,570,408; rozdz.7:81; rozdz.4:281; rozdz.6:272 |
| I3-7 | Dane | rq2_detection_f100.csv: ~150 uszkodzonych/zinterłowanych wierszy (równoczesny zapis bez blokady), grupa genuine nadpisana (brak w pliku; suma ~730 ≈ 490+247) — liczby w paperze prawdopodobnie poprawne (separacja 0.020 zgodna z planem), ale **nieweryfikowalne z paczki** — regeneracja + md5 przed wydaniem | stage2/results/ |

Oceny gotowości: A — „blisko gotowy" (I3-1/2 + DOI Zenodo); B — „blisko camera-ready" (I3-3 krytyczne dla składu); C — „blisko submission-ready" (I3-5 tekstu + I3-7 danych); rozprawa — ~93% (I3-6 + % TODO(user) front matter).

Kosmetyka (opcjonalna): A — overfull 117pt na \maketitle, hardcoded "Tab. 6 of the main text" w supp (kruche przy renumeracji), stary komentarz z 830/3300 w results:523; B — komentarz "PŁASKA 0.50" vs tabela 0.51-0.53, tab_fabrication overfull 20pt; C — hardcoded "Sec. IV" w abstract (kruche), gate_results.csv (pilot 30q) w paczce może mylić; rozprawa — komentarz "% Ramka" w rozdz.3:2, overfull hboxe (rozdz.5:341 = 111pt!).

Pozycje eksperymentalne/decyzyjne bez zmian: multi-seed RQ2b, walidacja LLM judge, drugi pipeline MS GraphRAG (uruchomiony 2026-11-17, wyniki poza paperem), drugi victim model, rq2_detection_hotpot.csv z compute node, depozyt Zenodo + DOI (A/B), % TODO(user) front matter rozprawy, weryfikacja bib sieciowa (arp2022dos, priebe2005scan).

---

## (Archiwum) Iteracja 2 — STATUS: wykonane (5 agentów + weryfikacja; sprostowanie: rq2_detection_f100.csv był wówczas błędnie uznany za czytelny w całości — patrz I3-7)


**STATUS PO NAPRAWACH (iteracja 2, wykonane):** I2-P0-1..3, I2-P1-1..16, I2-P2-1..8 — WYKONANE (5 agentów + weryfikacja).
Sprostowanie: zarzut „skorumpowany rq2_detection_f100.csv" był FAŁSZYWY — plik czytelny (19 wierszy), dane potwierdziły poprawki (meaningful m=1 hard 0.38 vs soft 0.37).
Dodatkowo zsynchronizowane po zakończeniu agentów: rozdz.6 soft-mode (+13/0,30→0,43 → +11/0,28→0,39 wg CSV), tabela tab:k-stealth rozdz.4 (cz@1% i AUC z tab_stealth A: 0,026/0,028/0,040/0,043/0,076, COMPA 0,57/0,58/0,61, blast 0,031), tekst „czułość 0,049"→0,026.
Pozostałe otwarte (decyzje użytkownika/eksperymenty): I2-P0-4 skreślone (CSV OK) — ale rq2_detection_hotpot.csv nadal nie istnieje w paczce (dane na compute node, odnotowane w Data Availability); I2-P0-5 % TODO(user) front matter; multi-seed RQ2b, walidacja LLM judge, drugi victim model, uzasadnienie 500-doc korpusu (C); depozyt Zenodo + DOI (A/B); weryfikacja bib sieciowa (arp2022dos, priebe2005scan).

**Wynik:** poprawki iteracji 1 utrzymane w ~95% (B: 100%, rozprawa: cała regresja OK), ale znaleziono nowe problemy, głównie: (a) świeże błędy edycyjne w A (zepsuty `\ref` do supplementu → „S??" w PDF ×3), (b) liczby sprzed fal R7/R8, które przetrwały w README i fragmentach rozdziałów 4/5, (c) uszkodzony plik danych w C.

### Backlog iteracji 2 — P0 (blokery)

| # | Praca | Zadanie | Lokalizacja |
|---|---|---|---|
| I2-P0-1 | A | `\ref{stab:realgraphs-sampled}` nie rozwiązuje się w main (label w supplementary, brak xr) — w PDF „S??" ×3. Dodać `\usepackage{xr}`+`\externaldocument{supplementary}` albo hardcode „Tab. S4" | results.tex:459,508,631 |
| I2-P0-2 | A | Przenumerować cytowania suplementu: po wstawieniu tab. sampled jako S4, label-noise cytowany jako „Tab. S4" powinien być S5; sekcja „S7" drukuje tab. „S6" | results.tex:99,638; supplementary.tex:284,299,313 |
| I2-P0-3 | A | highlights.txt nieaktualny: item 4 ma 90 znaków i starą tezę sprzed R8 — zsynchronizować z main.tex | A-Journal/highlights.txt |
| I2-P0-4 | C | `rq2_detection_f100.csv` skorumpowany (zlepki kolumn od ~wiersza 490, tylko grupa planted, brak genuine n=247) — regeneracja; bez tego twierdzenie (iv) 0.90 vs 0.88 nieweryfikowalne z paczki | stage2/results/ |
| I2-P0-5 | Rozprawa | Wykaz publikacji: 3× `[TODO(user): tytuł artykułu]`, brak konferencji B, statusów, udziałów %; strona tytułowa: wydział, kierunek/dyscyplina, nr albumu, stopień promotora | doktorat/main.tex:57-76,159-178 |

### Backlog iteracji 2 — P1 (niespójności liczbowe, źródło prawdy = tabele .tex/CSV)

| # | Praca | Zadanie | Poprawne źródło |
|---|---|---|---|
| I2-P1-1 | A | results.tex:252-253: temporal K=1 podany 0.63, tabela 0.61±0.04; results.tex:267+317: zakres ablacji „0.06–0.12" i „0.82→0.79" niezgodne z tab_baselines (spadki 0.01–0.11, blast 0.03) | tab_baselines.tex |
| I2-P1-2 | A | results.tex:59: „AUC 0.83 SNAP blast" — full-density tabela daje 0.87/0.92 (0.83 to stara sampled) | tab_realgraphs.tex |
| I2-P1-3 | A | results.tex:422: „temporal 0.79–0.84 throughout" — blok adaptive: 0.75±0.08 (sprzeczne z linią 435) | tab_realgraphs |
| I2-P1-4 | A | introduction.tex:49-50 + results.tex:96 (roadmap): „transfers in direction to real graphs" — po R8 hierarchię odwraca pełna gęstość; przeformułować „bounded by background density" | results.tex Sec. realgraphs |
| I2-P1-5 | A | supplementary Fig. S4 caption: stealth-emp 0.77/0.67/0.71 vs tab_realgraphs_sampled 0.79/0.69/0.73 — dwa „reprodukujące się" przebiegi różnią się o 0.02; ujednolicić do jednego CSV | tab_realgraphs_sampled vs tab_injection |
| I2-P1-6 | A/B/README | Base rate: A mówi r≈0.04/~2500 (results:647) — rozdz.4:624 i README:44 mają r≈0.03/~3300; README:42 „~830" zupełnie stare (poprawnie ~1010 wg tab:baserate) | results.tex:647-648, tab:baserate |
| I2-P1-7 | Rozdz.4 | TGN-lite 0,85/cz 0,078 (rozdz.4:236-238) — stare; poprawne 0.87/0.099 (main), 0.868/0.108 (arch) | A: results.tex:129-133, supp:48 |
| I2-P1-8 | Rozdz.4 | Sweep p_inf: rozdz.4:414-415 ma zakres [0,05;0,5] i 0,87–0,97; artykuł [0.05;0.9] i 0.84–0.97 | results.tex:332-333 |
| I2-P1-9 | Rozdz.4 | eu-core stealth GNN vs perm: rozdz.4:524 „0,67/0,70 i 0,67/0,72" — poprawnie 0.67 vs 0.72; 0.64 vs 0.68 | results.tex:453 |
| I2-P1-10 | Rozdz.5 | Krzywa fabrykacji rozdz.5:351-369 to stara fala (0,88/0,84/0,79/0,70/0,73/0,81, shuffle 0,50) — poprawnie 0.88/0.81/0.74/0.69/0.69/0.71, shuffle 0.51–0.53; synteza:48 „0,88→0,70" → 0,88→0,69 | tab_fabrication.tex + CSV |
| I2-P1-11 | Rozdz.3 | rozdzial_3:133: „czułość 0,51→0,14→0,01" — poprawnie 0,88→0,14→0,01 (tab:m-enronsplit) | tab:m-enronsplit |
| I2-P1-12 | Rozdz.6 | rozdzial_6:193: single-passage „40%→30%" → 38%→28–32% | C main.tex:454-456 |
| I2-P1-13 | C | Contribution 4 (main.tex:171): „paraphrase escalation restores 90–93%" → 89–91% (zgodnie z RQ2b i CSV); intro:126 „We ask three questions" → four | C main.tex:171,126 |
| I2-P1-14 | C | RQ2b(iii) soft mode: „equal or higher in every cell (up to +11)" — CSV: meaningful m=1 hard 0.38 vs soft 0.37 (soft NIŻSZE); osłabić „never lower by more than a point, and up to +11 higher" | gate_results_f100.csv |
| I2-P1-15 | B | Method:310-311 „inject up to 50% false OSINT edges" — stary design R4-B2; zgodnie z threat model: „lets up to 100% of attack senders plant the complete profile..." | B main.tex:233-243 |
| I2-P1-16 | README | Sekcje „Odkrycia" A i B nadal zawierają liczby sprzed R7/R8: 0.72→0.73, 0.50→0.54 (vol K=1), 830→1010, hopper 0.72→0.61→0.74→0.63, p_inf=0 0.70-0.83/0.71-0.93→0.68-0.83/0.75-0.94, cały blok Enron-matched (temporal 0.82 itd. → wartości z tab_realgraphs_sampled), multiplex 0.87→0.88, OSINT 0.03→0.08/0.03, fabrykacja 0.86/0.855→0.71/0.53 FP1.4, Susc 0.96/0.924→1.000/0.956/0.985 | tabele .tex |

### Backlog iteracji 2 — P2 (jakość)

| # | Praca | Zadanie |
|---|---|---|
| I2-P2-1 | Rozprawa | Literówki/garble: „suficu" ×3 (rozdz.4:511,547,587), „Wyścigu zbrojeń jest cecha po cechy" (rozdz.6:242) / „cecha po cesze" (rozdz.7:88), „dokładka" (rozdz.5:256,283), „z rytem/pod rytem" (rozdz.5:259,462), „koniugacją lematu" (rozdz.4:288), tytuł rozdz.3 „Ramka:" → „Rama formalna:" (rozdz.3:5), „odwołanie do szczegółu implementacyjne" (rozdz.3:188), „byle jaka" (rozdz.4:272), „ofiaromi/ofiarami" (rozdz.5:68), „Nie enumerujemy" (rozdz.5:132), „tracł" (rozdz.7:33), „graniczy to twierdzenie"→„ogranicza" (rozdz.7:19), „robuste" (rozdz.4:547) |
| I2-P2-2 | Rozprawa | Streszczenie: „niż detekcji wolumetrycznej"→„niż degradacja detekcji wolumetrycznej" (main:88); kropki vs przecinki dziesiętne PL (main:87-104 → 0{,}87); dodać EM, SOC, TF-IDF (+FP, GRU) do listy skrótów |
| I2-P2-3 | C | Abstract: przełamać 55-słowne zdanie (2b) na dwa; usunąć `\ref{sec:res-gate}` z abstractu; „never loses more than five points" → „at most five points"; wyjaśnić anomalię EM (atak podnosi EM na NQ 0.64→0.79, obniża na HotpotQA) — zdanie w RQ2b/Limitations |
| I2-P2-4 | C | Kolizja nazw: CSV „naive" = recipe-5 (96/93/91) vs papier „naive" w RQ2 = pełnozdaniowy — mapowanie w Data Availability albo rename w CSV; `rq2_detection_hotpot.csv` cytowany (linia 510), nie istnieje w paczce |
| I2-P2-5 | B | Stary komentarz roboczy main.tex:229 („Nowa krzywa: 0.88/0.84/0.79/0.70/0.73/0.81...") przeczy własnej tabeli — zweryfikować z CSV i usunąć/zaktualizować; skrócić abstract ~270 słów; rozbić run-on w contribution 2; doprecyzować podwójną rolę „0.75" (main:590) |
| I2-P2-6 | A | Minor: „hundreds of false alarms"→„on the order of a thousand" (main:112, discussion:52); tab_realgraphs blok (b) caption nie wspomina reżimu adaptive; supp nagłówek „S1-S4" nieaktualny; usunąć tabele Paper B z katalogu tables/ A (tab_content, tab_susc, tab_topo, tab_inv1, tab_fabrication, tab_enronsplit); rozdz.4:272 COMPA K=1 0,52 vs README 0.50 — zweryfikować z exp_cascade_stealth.csv |
| I2-P2-7 | C | Threat model instantiation 3: doprecyzować „three attack families, evaluated as separate states"; conclusion: dodać „cf. Sec. V" przy 0.90 vs 0.88 (single run) |
| I2-P2-8 | Rozprawa | formal_chapter.tex na dysku dubluje etykiety (nie kompilowany) — usunąć/zarchiwizować; rozdział 3 zaczyna się definicją — dodać zdanie prowadzące |

### Decyzje eksperymentalne pozostające poza edycją tekstu (jak w iteracji 1)
Multi-seed RQ2b + walidacja LLM judge + drugi victim model (C); uzasadnienie 500-doc korpusu; regeneracja CSV rq2_detection_*; depozyt Zenodo; % TODO(user) front matter rozprawy.

---

# (Archiwum) Iteracja 1 — backlog wyjściowy

**STATUS (2026-11-17, po naprawach):** P0-1..7 wykonane; P1-1..16 wykonane; P2-1..7, P2-10..16 wykonane.
Pozostały otwarte (decyzje użytkownika): P0-8 (depozyt Zenodo + DOI A/B, TODO Funding A), P2-4 częściowo
(prevalence 1:10⁴ bez źródła — złagodzone do "assumed"), P2-8..9 (multi-seed RQ2b + walidacja LLM judge —
wymagają uruchomienia eksperymentów), P2-11 (decyzja scope: pipeline-2 / provenance gate — future work),
front matter rozprawy ma pola % TODO(user) (wydział, stopień promotora, statusy publikacji, udział autora),
B: usunięty też nieużywany tables/tab_enronsplit.tex? — NIE (zostawiony, nieużywany, do decyzji).
Wszystkie 5 dokumentów kompiluje się (tectonic, 0 błędów, 0 undefined refs).

Werdykty skrócone:
- **A (JNCA): przygotowany do submisji po naprawach liczbowych.** Najsłabsze ogniwo: punktowe rozbieżności tekst↔tabele (wartości ze starszych iteracji eksperymentów) + overclaim w abstrakcie/T1.
- **B (IEEE): dobry rdzeń (rhythm-leak pitfall), ale warstwa narracyjna sprzed rekalkulacji R8.** Abstract/conclusion podają liczby niezgodne z tabelami (0.04 vs 0.000; 0.87 vs 0.88; Susc 0.96 vs 1.000).
- **C (IEEE): Major Revision — tekst fizycznie uszkodzony w 4 miejscach** (abstract, RQ2b, Limitations, Conclusion — przerwany edit-pass/failed merge). Nauka dobra, manuskrypt nie.
- **Rozprawa: ~75–80% gotowości.** Rdzeń merytoryczny dobry; blokery strukturalne: rozdz. 3 kompiluje się jako 9 rozdziałów, brak front matter (strona tytułowa, streszczenia PL/EN, wykaz publikacji, oświadczenia), sprzeczności liczb abstrakt↔rozdziały↔README.

---

## Backlog — P0 (blokery)

| # | Praca | Zadanie | Lokalizacja |
|---|---|---|---|
| P0-1 | C | Przepisać uszkodzony abstract (zduplikowane fragmenty, 3 strzępy zdań, "Three results" a są 4) | C-Conference/main.tex:62-73 |
| P0-2 | C | Zrekonstruować sekcję RQ2b (sklejone zdania 470-472, 492-494 — failed merge dwóch wersji akapitu) | main.tex:470-509 |
| P0-3 | C | Rozplątać Limitations (sklejone akapity, niedomknięty nawias, sprzeczność "pełny protokół vs first slice") | main.tex:628-634 |
| P0-4 | C | Naprawić Conclusion (uszkodzone zdania: "the attack recipe as holds", "are textually (0.90 vs 0.88)") | main.tex:653-657 |
| P0-5 | Rozprawa | Rozdział 3: zamienić 8 nadmiarowych `\chapter` na `\section` (kompiluje się jako 9 rozdziałów!); sprawdzić `\ref` po zmianie numeracji | rozdzial_3_formalny.tex (lin. 77,137,159,193,259,290,338,360) |
| P0-6 | Rozprawa | Front matter: strona tytułowa wg wzoru, streszczenie PL + EN + słowa kluczowe, wykaz publikacji (A/B/C + udział %), oświadczenia, lista skrótów | doktorat/main.tex |
| P0-7 | B | Abstract: czułość zimnej impersonacji 0.04 → 0.000 (tabela podaje 0.000); conclusion Susc≈0.96 → 1.000 (0.96 to kanał compromised) | main.tex:62, 814 |
| P0-8 | Wszystkie | Wstawić DOI Zenodo (A: main.tex:159, B: 825) — depozyt PRZED submisją; zamknąć TODO Funding (A:152) | — |

## Backlog — P1 (niespójności liczbowe, obowiązkowe przed submisją)

| # | Praca | Zadanie |
|---|---|---|
| P1-1 | A | Ujednolicić liczby stealth z Tab. 2: results.tex:174 (0.59±0.04→0.59±0.07; sens 0.049→0.026); zakres volume 0.50–0.63 → 0.54–0.63 (tab) w results:171, discussion:36, conclusion:59; no-precursor 0.62→0.61; "0.70" w results:452 nie istnieje w tabeli |
| P1-2 | A | Naprawić caption Tab. 7: wiersze "emp" to protokoł sampled (matched-core), nie "stealthy block of Tab. 6" — kłamliwość podpisu |
| P1-3 | A | Zaktualizować suplement S7 (seeds): 3→10/8 niezgodne z main text po fali R8 |
| P1-4 | A | Abstrakt: "sensitivity $0$" tylko przy K=1 — dodać kwalifikator; "0.86–0.99 plain-attacker" — 0.86 pochodzi z reżimu adaptive (→ 0.87–0.99) |
| P1-5 | A | T1 w introduction ("beats volume at low FPR") falsyfikuje własna Tab. 1 (volume 0.23 vs temporal 0.10 sens@1%) — przeformułować na "beats on AUC; stays above in sensitivity under a stealthy attacker" |
| P1-6 | B | Ujednolicić 0.87 vs 0.88 (abstract, contrib. 2, caption, conclusion vs tab_inv1 i tekst: 0.88) |
| P1-7 | B | Dodać zdanie do abstract/conclusion: pod uczciwym rytmem multipleks = contacts-only w AUC (0.70); zysk wyłącznie po stronie FP + plasterki tc-split — inaczej recenzent policzy overselling |
| P1-8 | B | Ujednolicić "OSINT small margin ~0.03" vs "≈0.08 under estimated rhythm" (main.tex:421 vs 769) — 0.08 to CAŁY uczciwy zysk |
| P1-9 | B | Oznaczyć/przeliczyć wyniki oracle vs estimated: consistency-measures, GNN sanity, cała fuzja graf+treść są w protokole oracle, tekst tego nie mówi (C6) |
| P1-10 | C | Contribution 4: "ASR 93%" → "≥90%"; "40→30%" → "38→28-32%"; "0.89 vs 0.87" → "0.900 vs 0.880" |
| P1-11 | C | Zmienić nazwę "naive" w RQ2b na "optimized-5"/"recipe-5" (ten sam label, przeciwne znaczenia niż w RQ2) |
| P1-12 | Rozprawa | Ujednolicić liczby abstrakt↔rozdziały: AUC temporal 0.90→0.87; multiplex 0.87→0.88; Susc 0.96 vs 1.00 (jedna tabela źródłowa protokołu R8, wszędzie ta sama); ASR "93% przy każdym m" → "96–91% NQ, płaskie 81% HotpotQA"; parafrazy 90–93% vs 89–91% |
| P1-13 | Rozprawa | Zgodność liczności: teza "dwojaka"→trójczłonowa; "cztery elementy wkładu"→pięć; "cztery RQ"→sześć; "dwóch artykułów"→trzech |
| P1-14 | Rozprawa | Zakończenie: dodać brakujący wkład art. C (KG jako cel ataku + bramka) do listy wkładów |
| P1-15 | Rozprawa | Kolizje etykiet `\label` rozdz. 4 vs 6 (`sec:k-teza`, `sec:k-model`, `sec:k-podsumowanie`) → prefiks `sec:kg-*`; naprawić `\ref{rozd:kg}` (rozdział_5:537 brakuje `\r`); dodać aneks matched-core (obietnica rozdz. 4:534) |
| P1-16 | Wszystkie | Usunąć "% ZMIANA" komentarze PL ze źródeł przed depozytem/camera-ready |

## Backlog — P2 (jakość/odporność na recenzenta)

| # | Praca | Zadanie |
|---|---|---|
| P2-1 | A | Dodać tabelę (lub do suplementu) dla legal broadcast waves — 9 liczb tylko w tekście (results:290-293) |
| P2-2 | A | Skrócić highlights >85 znaków (main.tex:118,120); rozważyć skrócenie abstraktu ~450 słów |
| P2-3 | A | Wygładzić retorykę "honest" (≥8 wystąpień); kalki: "receivership detectors", "the tie window"; ujednolicić nazwę cechy wave-density/propagation |
| P2-4 | A | Poprawić atrybucję COMPA (discussion:12 — brak egele2013compa); uzasadnić brak testów istotności na real graphs (8/10 seedów); source dla prevalence 1:10⁴ |
| P2-5 | B | Zamknąć TODO R4-B4: generator korpusów treści do paczki albo provenance statement; usunąć wiszące odwołanie do "sensitivity sweep" (main.tex:556) |
| P2-6 | B | Poprawić `\cite` jako podmiot zdania (IEEEtran numeryczny: "[14] found" → "Dewan et al. [14] found"); przenieść nazwy CSV do Data Availability |
| P2-7 | B | Wyczyścić tables/tab_susc.tex (stale, koliduje z wersją inline); uzupełnić DOI kivela2014multilayer |
| P2-8 | C | Uzasadnić 500-dokumentowy korpus ofiary RQ2b (vs miliony w oryg. PoisonedRAG) — jawny paragraf + ograniczenie; inaczej recenzent podważy wszystkie ASR |
| P2-9 | C | Dokończyć multi-seed RQ2b (R8-C2 wymaga ≥5 seeds) albo osłabić "exactly threshold-flat"; walidacja LLM judge (≥50 ręcznie sprawdzonych — plan R8-C3, niewykonane) |
| P2-10 | C | Dodać ≥1 figurę (schemat bramki / ASR vs m) — obecnie 0 figur; dodać wyniki stage-1 reproduction (ASR 0.95/0.98) do sekcji Setup — tani boost wiarygodności |
| P2-11 | C | Decyzja scope R8: pipeline-2 (MS GraphRAG) + provenance gate R8-C1 — włączyć wyniki albo jawnie odciąć jako future work (provenance to jedyna odpowiedź na wniosek RQ2b); naprawić Data Availability (stare nazwy plików, nieistniejący rq2_detection_hotpot.csv) |
| P2-12 | C | "Three questions/three instantiations" → cztery (main.tex:122, 264) |
| P2-13 | Rozprawa | Zamienić odwołania "artykuł A/B" w treści na `\ref{rozd:...}` (rozprawa samodzielna); rozstrzygnąć TODO(checkpoint) w rozdz. formalnym; deduplikować opis organizacji studyjnej (rozdz. 4 i 5) do jednej sekcji; rozdz. 5 sec:m-kg ~120 linii streszcza art. C → skrócić do odsyłacza |
| P2-14 | Rozprawa | Redakcja językowa PL (literówki: "abelacja"→ablacja, "wrażliwowość", "deplomentowy", "główównie", "korporusie", "obronca/kawędź", "progmem…odległym"); rozważyć rozszerzenie tytułu o KG/GraphRAG |
| P2-15 | Wszystkie | Bibliografia: wyczyścić nieużywane wpisy (A:63, B:90, C:123, rozprawa:82); naprawić wang2021certified (brak autorów); zweryfikować arp2022dos, priebe2005scan; uzupełnić DOI (cidon, egele, kivela…); dokończyć verify_bib (raport C nie istnieje) |
| P2-16 | README | Zaktualizować sekcję "Odkrycia" README do liczb post-fix (rozdz. 4: 0.87/0.099 vs README 0.88/0.120; +0.115/δ=0.98 vs +0.104/δ=0.96) i dodać tor LightRAG artykułu C |

### Kolejność realizacji
1. C: P0-1..4 (redakcja uszkodzeń, ~1 dzień) → P1-10..12, P2-8..12.
2. Rozprawa: P0-5, P0-6 (blokery strukturalne) → P1-12..15 → P2-13..14.
3. B: P0-7, P1-6..9 (30 min mechaniczne + przeliczenie/oznaczenie oracle) → P2-5..7.
4. A: P1-1..5 (harmonizacja liczb po R8 — jedna tabela źródłowa) → P2-1..4.
5. Wspólne: DOI Zenodo, czystka `% ZMIANA`, bibliografia, README (P0-8, P1-16, P2-15, P2-16).

Zasada przekrojowa: **jedno źródło prawdy na liczbę** — każda wartość cytowana w abstract/intro/conclusion musi być copy-paste z tabeli, która jest generowana z CSV. Rozbieżności znalezione w recenzji to niemal w 100% wartości ze starszych iteracji (pre-R8), które przeżyły w warstwie narracyjnej.

## Fala recenzji 2026-11-26 (pełna recenzja A/B/C/rozprawy) — wykonane / w toku

### Wykonane (2026-11-26)
- [x] Repo: usunięte workflow CI (billing Actions; weryfikacja lokalnie scripts/verify.sh), usunięte gałęzie reproducibility-package i doktorat-rozprawa, usunięte wszystkie komentarze % ZMIANA (39 A, 21 B), PDF-y przegenerowane.
- [x] **FIX blocker A (rhythm_est.py)**: estymator przepisany na semantykę slotu tygodnia liczzonego WYŁĄCZNIE z poprzednich tygodni (week_length=28); poprzednia definicja kodowała burst nadawcy (recenzja: bit=1 dla 78-81% ataków, 20-23% legalnych — odwrotnie niż wyrocznia). Degradacja jedno-okresowa = uczciwe NaN (nie ma z czego uczyć rytmu). Testy: semantyka prior-weeks OK, single-period OK, permutation invariance OK.
- [x] Rozprawa: usunięty formal_chapter.tex (nieużywany duplikat rozdz. 3), pliki rozdziałów przemianowane wg numerów (rozdzial_6_synteza → rozdzial_7_synteza, rozdzial_7_zakonczenie → rozdzial_8_zakonczenie), main.tex zaktualizowany, kompilacja 0 błędów.
- [x] C: ASR netto w tab:prov + findings; intro RQ2c wokół pytania o koszt bramki; sędzia zwalidowany 51/51 (Wilson 0.93-1.00); domeny umowne w Limitations.
- [x] Dane R9 Etap 1 (kolejka A-E2) zacommitowane: adaptive bounded/unbounded seeds 0-9 (CollegeMsg/eu-core/Enron), stealth K=1..5+blast.


### Decyzje autora (przekazane agensowi 2026-11-26: "sam zdecyduj")
- [x] Rama A: EWALUACYJNA (rekomendacja recenzji). Tekst A przepisywany wg Tab. 6 po rozszerzeniu harnessu na >=2 tygodnie i przeliczeniu Tab. 3-5.
- [x] Los B: SAMODZIELNA WARSZTATOWA — rdzeń "spójność warstw + pułapka ewaluacyjna rytmu"; tytuł przesunięty z rytmu na spójność warstw (do przegenerowania przy finalnym passie B); liczby w nagłówku poprawione na 0.70->0.875 (warstwy) + est 0.02.
- [x] Deklaracja AI: PEŁNA (Elsevier), zaimplementowana w A i B (agent: tłumaczenie+redakcja, kod eksperymentów, wykonywanie prerejestracji, agregacja wyników; autorzy: pytania badawcze, design, interpretacja, tekst finalny).
- [x] Rozprawa: REKOMENDACJA robocza — cykl publikacji (trilogia A/B/C); do potwierdzenia przez promotora (forma nie może być ustalona bezpromotorsko).

Wykonane w tej turze (B): abstrakt 213 słów (byl 337) z poprawną atrybucją 0.70->0.875 (warstwy strukturalne+OSINT, nie rytm), est +0.02, oracle 0.954 jako kontrola; usunięte wszystkie 3x "rhythm carries most of the signal" (contributions, conclusion); caption Tab. inv1 poprawiony; fałszerz wprost w abstrakcie (0.69 vs 0.68); deklaracja AI pełna w A i B.

### Wymaga decyzji autora — ZAMKNIĘTE (patrz decyzje powyżej)
- [x] Rama A: ewaluacyjna (rekomendacja recenzji) — zaimplementowana w abstrakcie/T1/wnioskach.
- [x] Los B: samodzielna warsztatowa (lekcja rytmu zostaje w B).
- [x] Zakres deklaracji użycia AI: pełna (Elsevier), wdrożona w A i B.
- [x] Rozprawa: rekomendacja robocza — cykl publikacji; do potwierdzenia promotorem.


### PREREJESTRACJA (2026-11-26): harness-1 multi-week — warunek sensownosci "est" po fixie rhythm_est
Przed uruchomieniem wielotygodniowych przebiegow (wg rekomendacji recenzji 26.11, blocker A):
- WEEKS=3 tyg. absolutnych kubełkow (28/tydz.; R9_WEEKS=1 zachowuje stare zachowanie).
  Ataki (kaskady i stealth) rozpoczynaja sie w OSTATNIM tygodniu -> detektory
  maja >=2 tygodnie historii nadawcow do estymacji rytmu (slot tygodnia
  liczony wylacznie z poprzednich tygodni — patrz fix rhythm_est.py).
- Benign: 85% wysylek w kubełkach rytmu nadawcy (oracle active_buckets
  zmapowane na 28 kubełkow tygodnia), 15% off-rhythm — to dopiero TERAZ
  implementuje to, co praca A deklaruje (15% off-hours), bo dotychczas
  benign byl jednostajny (recenzja: drugi blad generatora).
- Oracle (kontrola): is_consistent wg slotu tygodnia (bucket % 28).
- Zmienione pliki: exp_cascade.py (_simulate + WEEKS), exp_cascade_stealth.py,
  build_temporal_overlay.py (is_consistent_abs, bez zmiany N_BUCKETS=20 dla B).
- Wyjscia: results/exp_cascade_weeks3{,_perseed}.csv (+ stealth_weeks3) —
  osobne pliki, NIE nadpisuja wynikow 1-tygodniowych (przejrzystosc historii).
- Przeliczeniu po implementacji podlegaja Tab. 3 (detektory: est/oracle/shuffle)
  oraz bloki stealth (Tab. 4); liczby w tresci A po przegenerowaniu tabel.

### Po decyzjach / po zakończeniu kolejki
- [x] A: harness 1 rozszerzyć na >=2 tygodnie symulacji — WYKONANE (R9_WEEKS=3, benign 85/15 wg rytmu nadawcy, ataki w ostatnim tygodniu); Tab. 3 przeliczone (weeks3, est≈oracle dla GNN temporal), Tab. 4 przeliczone (weeks3, 10 bloków, est≈oracle — inwersja z recenzji znikła). **Tab. 5 NIE wymagała recompute**: SNAP real-graphs nie mają cech rytmu, a panel cb_hopper/legal używa wyroczni (is_consistent / use_est_rhythm=False) — flaga 'recompute cb_hopper/adaptive' była false positive (audyt w commit 8fcceb9). B-exp_multiplex: semantyka R8-B1 lokalnie, reprodukcja bit-exact (0.895 bez zmian). POZOSTAJE: przepisać tytuł/abstrakt/T1/highlights/wnioski wg Tab. 6; zdanie o dominacji volume (CollegeMsg blast GNN 0.90 vs 0.87); makra liczbowe; przegenerowanie tabel A (po decisions autorские) + regeneracja PDF.
- [x] B: wszystkie pozycje wykonane (abstrakt 213 sł.; atrybucja warstw; 3x usunięte; audyt late; fałszerz 0.69=0.68 wprost; 10 stron; liczby mux_est reprodukowalne bit-exact po uniezależnieniu od fixu rhythm_est — commit 8fcceb9).
- [ ] C: pełne przebiegi (NQ s3-4 + HotpotQA w toku; pipeline-2 GraphRAG po pipeline-1), potem nowy tekst wokół pytania o koszt bramki.
- [ ] Rozprawa: abstrakt i rozdziały 1/4/5 z makr po ustabilizowaniu A-C.

### Wykonane w turze 27.11 (południe): A rewrite weeks3 + domknięcia B/README
- [x] A: Tab. 3-4 + sweep/fpr/arch/org-scale/TGN przeliczone weeks3; gen_tables/plot_cascade na pliki weeks3; wszystkie tabele A zregenerowane; figury odświeżone.
- [x] A: abstrakt/highlights/T1/detectors/stealth/rigor/baserate/stability/S1-S3 przepisane pod weeks3 (remis K=1 emp, est≈oracle, rhythm-only oracle 0.50, indukcyjnie ctx najlepszy transfer, ~400/~1700 FP).
- [x] Audyt recompute: Tab. 5 (SNAP) bez cech rytmu; cb_hopper/legal wyrocznia — flaga false positive; exp_multiplex zależny od fixu — semantyka R8-B1 lokalnie, reprodukcja bit-exact.
- [x] B: finalny pass (P1-7 w conclusion, tytuł już coherence-led, OSINT margines 0.08 est/0.03 oracle zgodny).
- [x] README: "Odkrycia A" na weeks3, nagłówek B 0.70→0.875 (I2-P1-16).
- [ ] C: NQ s3-4 + HotpotQA s1-4 w toku; po 5 seedach analysis_r8 → % TODO(final); pipeline-2 GraphRAG po pipeline-1.

### Decyzja autora 1.12 (04:15): opcja B — czekamy na pelne 5/5 HotpotQA
- NQ 5/5 ~2.12 (s4 w toku); HotpotQA komplet ~4-5.12 (degradowane tempo API ~1,3 dok./min/tor).
- Finalize-czekacz uzbrojony: sam policzy analysis_r8 (nq+hotpot) przy 5/5 obu zbiorow.
- W miedzyczasie: brak zadan blokujacych — A/B/rozprawa/README dopracowane, czerwone markery w C czekaja na liczby.

## Runda 12 (recenzja 1.12.2026) — tekstowo-spójnościowa, wykonana
- [x] P0: naprawa zepsutych `\noindent`/`\textbf` (A methodology, B l.774; przyczyna: jednorazowy heredoc R11 bez raw-string — `\n`/`\t` stały się znakami sterującymi); skan wszystkich .tex czysty; pypdf: 0 trafień `oindent|extbf` w A/A-supp/B.
- [x] A-P1: liczby z CSV (fale legalne 0.804/0.790/0.860–0.864–0.879 + stealth+legal-hard 0.78/0.53/0.64 + wyjaśnienie rozjazdu z Tab. 3 — uprząż ocenia attack-week, STOP-warunek NIE zadziałał; adaptive Enron 0.22/0.75/0.71, SNAP ±z CI; kubełek 0.89–0.90 all-weeks vs 0.66 attack-week; usunięte zdanie o "paradygmacie").
- [x] A: abstrakt ≤250 (187 słów; długi R11 w abstract_long_r11.txt; **autor przepisze sam — szkic**); GNN jak w tabelach (prowadzi K=5, 0.77 vs 0.73; fale 0.88/0.78); ctx 0.61–0.79 (Tab. 4); highlights 5×≤85 znaków; "honest"→label-blind/strict/attack-week-only.
- [x] A-P2: tab_stealth_rhythm 2 miejsca; Tab. 4 bold AUC + remis K=3 (fix w generatorze: max po wartościach + remis 2dp); Zenodo future-tense; scripts/make_submission.sh + strip_comments.py (A/B submission/ — tekst PDF identyczny z oryginałem); rozprawa/README zsynchronizowane (adaptive 0,22/prawie 4×, tab k-enron 6 ziaren).
- [x] B-P1: akapit inv1 przepisany (0.88=mux bez rytmu / 0.90=est / 0.95=oracle z exp_multiplex; 0.70 = audit-mix exp_osint_shuffle, nazwany); 2 miejsca po przecinku w całej pracy (przyrosty z surowych; wyjątki ≤0.002 i 0.006 — decyzja autora); 36 myślników→0.
- [x] B-P2: submission/ ( komentarze usunięte, PDF identyczny); limit stron eCrime 2027 — **CFP nieopublikowany (1.12.2026), pytanie otwarte**; tekstu nie skracano.
- [ ] **Autor**: grant (main.tex l.~172), depozyt Zenodo (l.~177 + DOI), ostateczny abstrakt A, decyzja przyrostu oracle +0.08 vs display 0.07, SCAN_PATTERNS_FILE dla verify.sh, limit stron eCrime po CFP.
- Pełna tabela było→jest→źródło: `code/results/R12_CHANGES.md`. verify.sh: 5 buildów OK + testy anty-wyciek PASS (pattern-scan wymaga pliku wzorców poza repo).

## Runda 13 (recenzja 1.12.2026) — wykonana
- [x] A1 (przeliczenie, wariant główny): exp_legal_cascade na protokół WEEKS=3 (offset ataku/fal, tło z rytmu nadawcy, time_only); test_weeks_protocol.py (3 uprzęże, 4 passed); 20 seedów × 5 warunków przeliczone na Runpod; akapit fal przepisany (GNN 0.81→0.81→0.79 — **stary claim "more accurate with negatives" upadł**; wiersz bazowy zbieżny z Tab. 3); klauzula fal usunięta z abstraktu (GNN nie prowadzi przy falach).
- [x] A2: wc_abstract.py naprawiony (regex (?<!\)% + licznik PDF); abstrakt **245/242 słów** (było 318/316); Tab. 4 ref usunięty; liczby rytmu z tej samej uprzęży (oracle 0.77–0.79, est 0.53–0.69); stara wersja w abstract_r12_long.tex.
- [x] A3: sync_highlights.py (jedno źródło highlights.txt → main.tex; check w verify.sh); stary 6-punktowy blok usunięty.
- [x] A4: Zenodo 10.5281/zenodo.24708875 opublikowany/open ✓ (bez zmian w tekście); ORCID-y autorów w szablonie (\orcidauthor, z rekordu Zenodo); Tab. 4 remisy czułości bold (K=3/5, blast).
- [x] B: 0.875→0.88 w Conclusion; "with the rhythm" usunięte z akapitu mechanism (0.88 = mux bez rytmu).
- [x] Kontrole: pypdf 0×oindent/extbf (A/A-supp/B); verify.sh: 5 buildów + testy + highlights-sync OK (pattern-scan wymaga SCAN_PATTERNS_FILE — autor); strony A 25 / supp 10 / B 10.
- [ ] **Autor**: potwierdzenie procedury A1 (Runpod: ~$2.5; perseed md5 3ad4479…), przy nowych wersjach pakietu Zenodo użyć concept-doi 10.5281/zenodo.24708874.
- Szczegóły i tabela przed/po: `code/results/R13_CHANGES.md`.
