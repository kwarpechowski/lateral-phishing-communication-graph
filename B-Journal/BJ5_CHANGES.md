# BJ5_CHANGES — spójny próg, analiza błędów i powrót modelu zagrożeń (po 652c357)

Data: 2026-12-07. Commity: `BJ5` (jeden, na końcu rundy). Licznik: `scripts/wc_cose.py`
(od BJ5: deterministycznie z .tex/.bbl, suplement raportowany i NIEWLICZONY).

## 1. Jedna konwencja progu w całej pracy

**Konwencja:** próg kalibrowany na wynikach legalnych przy zadanym budżecie,
remisy odpalane ulamkowo — E[#alarmów] = budżet dokładnie; identyczna funkcja
co w Sec. 5.4 / `code/analysis/a_incident.py` (`calibrate`). Wprowadzona do
WSZYSTKICH czułości w pracy (nie tylko Tab. 2/3/6): przeliczone
`exp_baselines` (Tab. 2, 3, 6, 7 + bazowe), `exp_multiplex` (Tab. 4:
fabrykacja), `exp_late_fusion` (Tab. 6: fuzja), `exp_enron_temporal_split`
+ `exp_enron_rhythm_audit` (Tab. Enron + audyt) i `exp_sensitivity`
(suplement: sweep noise/N). `exp_susceptibility_cf` (Tab. 5) i `a_incident`
już jej używały.

- **Kolumna „alarms/1k” usunięta** z Tab. 2 i Tab. 3 — przy tej konwencji to
  zawsze dokładnie FPR × 1000.
- **Główny detektor (multiplex+rytm est., mix default): sens@1% 0.012 → 0.059**
  (remisy liczone ułamkowo; [CI w Tab. 2]); sens@0.5/5%: 0.032/0.262;
  oracle: 0.141/0.279/0.772. Ablation full: 0.024/0.040/0.171.
- **Abstrakt, wkład nr 2 i Dyskusja poszły za nowymi liczbami** (abstrakt:
  „overall sensitivity stays at $0.06$”; Dyskusja/Enron — niżej).
- **Diagnostyka remisów w suplemencie (S5, `exp_ties.csv` +
  `gen_tables/ties()` → `tables/tab_ties.tex`):** per detektor liczba legalnych
  w bloku remisowym na progu 1%, prawdopodobieństwo p, udział bloku i
  NAJWYŻSZEGO bloku remisowego w legalnych. Kluczowe: contacts-bit — blok
  na szczycie = **0.60–0.61 legalnych** (próg deterministyczny niemożliwy),
  mux_est — blok na progu **0.11** legalnych (p = 0.19), oracle 0.04;
  CN/Jaccard (contacts) 0.60.
- **Sec. 5.2.7 przepisana wokół tej diagnostyki:** konwencja zdefiniowana
  raz (odsyłanie do Sec. 5.4), liczby triage wg budżetu, wyjaśnienie remisów
  (bloki, odpalanie ulamkowe, czemu pełny multipleks prawie nie remisuje).
- **Enron (nowe liczby, expected-value):** leaky temporal **0.73/0.73/0.74**
  przy FPR 1/2/5% (bez zmian co do istoty), split temporal **0.00 → 0.03**
  (0.03/0.06/0.15 przy 1/2/5%), split full **0.14 → 0.17**, both: temporal
  0.00 → 0.02, full **0.01 → 0.10**. Narracja „step function → exactly zero”
  zastąpiona narracją bloków remisowych (próg odpala ułamkowo w bloku
  off-rhythm legalnych; uczciwy detektor rytmu 5× poniżej leaky przy 5%).
  Abstrakt/wkład 3/Dyskusja/highlights zaktualizowane (0.73→0.03, 0.14→0.17;
  highlight: „a temporal split gives 0.03”).

## 2. Analiza błędów (Tab. `tab:errors`) — prawdziwy FPR 1%

Próg według konwencji oczekiwanej (NIE top-k ze wszystkich zdarzeń);
oczekiwane chybienia i fałszywe alarmy na kategorię; **zrealizowany FPR
raportowany: dokładnie 1.0% [0.010, 0.010] w obu mieszankach** (wiersz
nagłówkowy tabeli).

Zmiany względem BJ4 (top-k z remisami pełnymi):

| Miara | BJ4 (top-k) | BJ5 (expected) |
|---|---|---|
| Cold BEC miss (ablation) | 1.00 | **1.00** [1.00, 1.00] |
| Cold BEC miss (default) | 0.99 [0.99, 0.99] | **0.94** [0.93, 0.95] |
| Compromised miss (ablation) | 0.98 [0.98, 0.99] | **0.93** [0.91, 0.94] |
| On-rhythm wśród chybionych przejęć (abl.) | 0.31 [0.30, 0.32] | **0.33** [0.32, 0.34] |
| On-rhythm wśród chybionych BEC (abl.) | 0.30 [0.29, 0.31] | **0.30** [0.29, 0.31] |
| On-rhythm wśród chybionych BEC (default) | 0.26 [0.25, 0.27] | **0.28** [0.26, 0.29] |
| FP known (ablation) | 0.01 [0.00, 0.01] | **0.03** [0.02, 0.03] |
| FP cold (default) | 0.01 [0.00, 0.01] | **0.04** [0.04, 0.04] |
| FP OSINT (obie mieszanki) | 0.00 | **0.00** |

**H3.1 potwierdzona** (jak w BJ4): zimny BEC chybiony niemal w całości
(1.00 / 0.94). **H3.2**: w default budżet FP spada na zimnych (0.04,
OSINT 0.00) — potwierdzona; w ablation na znanych kontaktach off-rhythm
(0.03) — bez zmiany wniosku. **H3.3 ODRZUCONA** (jak w BJ4): udział zgodnych
z rytmem wśród chybionych (0.28–0.33) ≈ bazowy udział mimikry 25% — straty
proporcjonalne, bierze je próg, nie ślepota na mimikrę.

## 3. Sec. 5.2.6 i Tab. 7 — per kanał i mieszanka, etykiety bez duplikatów

- Udział zgodnych z rytmem raportowany **osobno dla każdego kanału i mieszanki**
  (przejęcia istnieją tylko w ablation; w default tylko BEC) — tabela i tekst
  mówią to wprost; zdanie o mimikrze dotyczy przejęć w ablacji.
- **Etykiety raz, bez zdublowanych wersji małymi literami** (generator
  `errors()` przepisany: nagłówek bloku z realized FPR + „Expected missed
  attacks / share on-rhythm among missed / Expected false alarms” + pełna
  nazwa kategorii).
- Podpis tabeli podaje protokół (próg na wynikach legalnych testu, remisy
  ulamkowo) i realized FPR.

## 4. Wstęp

- Wkład nr 2: rytm w mieszance ablacji = **największy pojedynczy przyrost**
  (0.65→0.79; leave-one-out 0.14) — usunięte „small margin”.
- Zdanie o pracy towarzyszącej cytuje **warpechowski2026a** (klucz bib
  przemianowany z `warpechowski2026cascade`; obie pozycje w main.tex
  zaktualizowane; rendering bibliografii bez zmian merytorycznych).

## 5. Licznik słów (`scripts/wc_cose.py`)

- **Deterministycznie z .tex/.bbl** (bez pdftotext): abstrakt + tekst główny
  (nagłówki, podpisy, tabele wstawiane z `tables/`) + bibliografia z .bbl;
  **suplement raportowany osobno i NIEWLICZONY** (zmiana semantyki względem
  BJ4); deklaracje/Vitae/highlights raportowane poza sumą. Sufit 11 500
  bez zmian (verify.sh).
- Każdy blok matematyczny = 1 słowo; ucieknięte `\$` nie parują się z
  delimiterami (bug naprawiony — jeden `\$` w źródle zjadał cały akapit).
- Stan przed BJ5 (konwencja BJ4, pdftotext): 11 101 z suplementem.
  Stan po BJ5 (nowy licznik): **11 456** (abstrakt 249 / tekst 9 684 /
  bib 1 523; [poza sumą:] suplement 835, deklaracje 382, Vitae 23,
  highlights 55).

## 6. Powrót B6/B7/B8

- **B6 przywrócone** (Sec. 3, `tab:threats`): tabela możliwości atakującego
  (harvest OSINT, look-alike accounts, cold impersonation, mimikra rytmu,
  przejęcie konta) × eksperyment × wynik. **ATT&CK zweryfikowany na
  attack.mitre.org:** T1566 (Phishing), T1534 (Internal Spearphishing),
  T1078 (Valid Accounts), T1589 (Gather Victim Identity Information), T1593
  (Search Open Websites/Domains), T1585.002 (Establish Accounts: Email
  Accounts — konta pocztowe ATAKUJĄCEGO; T1136 świadomie NIE użyte — to
  tworzenie konta w środowisku ofiary), T1583.001 (Acquire Infrastructure:
  Domains). **Podszywanie się: T1656 nie istnieje na żywej stronie —
  przekierowuje do T1684.001 (Social Engineering: Impersonation)**; użyto
  T1684.001.
- **B7 przywrócone w wersji skompresowanej** (~190 słów, Dyskusja): źródła
  warstw (logi poczty / katalog / zbierany OSINT), polityka re-estymacji
  rytmu (podział czasowy Enron + dryf S3: 0.79→0.71 przy połowie nadawców),
  koszt obliczeniowy **zmierzony** (`exp_compute_cost.txt`: ~0.1 s rytm +
  ~0.4 s cechy+trening dla 3600 zdarzeń, ~0.5 ms/zdarzenie z treningiem,
  1 rdzeń klasy laptopa, scoring O(|L|)), miejsce w łańcuchu (po bramce,
  sygnał triage, nie auto-block). Bez szczegółów instytucji.
- **B8 NIE przywrócone** — sufit: 11 456 + ~150 (B8) > 11 500; pozycje
  `gdpr2016` i `brown2025web` zweryfikowane i dostępne w bib; materiał
  przywrócony w najbliższej rundzie, gdy limit słów pozwoli.

## 7. Build, kontrole, paczka

- pdflatex+bibtex: **0 błędów bibtex, 0 niezdefiniowanych odwołań/cytowań**
  (main 20 stron fizycznych: 1 strona highlights bez numeru + 19 stron
  artykułu, stopka „Page X of 19” poprawna; suplement 4 strony z S5).
- pdftotext main+supp: **0** trafień „TODO”, „??”, „extbf”, „extit”,
  „oindent”, „ewline”, „exp_”, „R8”, „sSRN”; S5 (Tie diagnostics) obecna.
- verify.sh **rc=0** (buildy ×7, pdflatex+bibtex B, guard M1, testy
  anty-wyciek 7/7, abstrakt **250** ≤ 250, highlights ≤ 85, sync highlights
  A/B, no-TODO in PDF, wc_cose **11 456** ≤ 11 500, pattern scan SKIP bez
  pliku wzorców).
- Paczka `B-Journal/submission/` przebudowana (make_submission: OK; 4 figury,
  suplement, list przewodni bez zmian BJ5 — nowe elementy z BJ4 już wymienione).

## TODO-AUTOR (bez zmian względem BJ4 + nowe)

1. Sec. 5.1: potwierdzenie modelu LLM z konfiguracji czasu generowania
   (default kodu: gemma-4-31b) i zakresu ręcznego spot-checku.
2. Vitae: biogramy 50–100 słów + zdjęcia + wymóg w aktualnym przewodniku C&S.
3. Zenodo DOI paczki B (`warpechowski2026zenodoB`).
4. Decyzja o wersji warsztatowej w liście przewodnim (dual submission).
5. (Rezerwacja) B8 — prywatność/GDPR (~150 słów, pozycje gotowe w bib)
   do przywrócenia, gdy licznik zrobi miejsce.
