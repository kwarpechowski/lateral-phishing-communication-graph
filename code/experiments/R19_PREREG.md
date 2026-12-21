# R19_PREREG — przebiegi rozstrzygające słabości z krytycznych przeglądów (iteracje 83–88)

Status: **PROJEKT do akceptacji autora.** Po akceptacji plik zostaje zatwierdzony commitem
z dopiskiem „zaakceptowane” PRZED pierwszą zmianą kodu, jak w R15 i R18
(znacznik czasu prerejestracji < pierwszy kod < pierwsze wyniki).

Data projektu: 21.12.2026. Stan startowy: main `34c73e7` (tekst rozprawy z ujawnieniami: gałąź
`recenzja-13`, `93a826c`). Gałąź: `r19-prereg`.

## Po co

Krytyczne przeglądy 83–88 wskazały słabości eksperymentów, które tekst mógł tylko ujawnić.
Każdy blok rozstrzyga jedną z nich.

| Blok | Słabość ujawniona w tekście | Czego dotyczy w tezie |
|---|---|---|
| R19-A | W protokole pięcioziarnowym pod sędzią statystyki bramki (liczniki źródeł) liczono z indeksu końcowego, po wstawieniu wszystkich stanów (`exp_gate_r8.py`, `final_export`). Fragment „jednoźródłowy” ma w nich źródła z późniejszych stanów. Bramka przepuszcza też relacje, których opisu nie dopasuje (fail-open). | T3, RQ5, rozdz. 7.7–7.11, artykuł C |
| R19-B | Detektor wolumetryczny (COMPA) to liczniki bez okna wielokubełkowego, a detektory odbiorcze mają okno W=2. Załamanie COMPA pod atakiem skrytym zależy od tej asymetrii. | T1(a), rozdz. 5.8 |
| R19-C | Kontrola samego numeru kubełka liczona przy podziale po ofiarach, a nie po kaskadach: może zapamiętywać kubełki kaskad wspólnych dla treningu i testu. Na „ponad kontrolą” opiera się zastrzeżenie T1(a). | T1(a), rozdz. 5.7–5.8, streszczenia |
| R19-D | FB15k-237: sfabrykowane trójki nie są wstawiane do grafu, a stopień prawdziwej trójki liczy jej własną krawędź; „zerowa czułość” liczona regułą deterministyczną. | RQ5, rozdz. 7.8 |
| R19-E | Enron: połowa ataków to nadawcy spoza kontaktów pierwotnego nadawcy; nie zmierzono, ilu z nich jest kontaktem ofiary, a czułość 0,17 pełnego multipleksu nie jest rozbita na kanały. | RQ3, rozdz. 6.10 |

Zasady wspólne (jak w R18):
- `PYTHONHASHSEED=0`, jeden wątek na proces, ta sama maszyna dla wszystkich wariantów bloku
  (`code/.venv-r18`, wersje z `requirements.txt`);
- ziarna ustalone tu, przed uruchomieniem; wyniki do nowych plików `r19_*`, nic nie nadpisuje istniejących;
- statystyka: bootstrap po ziarnach (5000 losowań, 95% CI), sparowany przy wspólnych ziarnach;
  Wilcoxon z korektą Holma w obrębie bloku;
- czułość@1% raportowana w **obu** konwencjach: deterministycznej (`_recall_at_fpr`) i oczekiwanego
  budżetu (dzielenie bloku remisów), żeby oddzielić brak punktu pracy od braku sygnału;
- każda hipoteza ma z góry zapisaną regułę decyzji i skutek dla tekstu.

---

## R19-A — bramka korroboracji ze statystykami per stan (WYMAGA LLM)

**Plik:** `C-Conference/stage2/exp_gate_r8.py`. **Wymaga API modelu** (`LLM_BASE_URL`, `LLM_API_KEY`,
`LLM_MODEL`; sędzia `R9_JUDGE_*`) — indeksowanie LightRAG, odpowiedzi ofiary i sędzia to wywołania
modelu. Uruchamia autor albo Claude po jawnej zgodzie na użycie klucza i koszt.

**Zmiana kodu (dwa przełączniki, domyślnie zachowanie dotychczasowe):**
1. `R19_STATS=per_state`: po indeksowaniu każdego stanu zapisać `export_state(workdir)` do
   `export_s{seed}_{state}.json` i liczyć `provenance_tables` dla bramki tego stanu z eksportu
   **tego stanu** (indeks po wstawieniu stanów do niego włącznie), a nie z `final_export`.
2. `R19_MATCH=fail_closed`: relacja, której opisu nie dopasowano (`key is None` albo wyjątek JSON),
   jest traktowana jak niepotwierdzona (usuwana w trybie hard, oznaczana w soft), zamiast przechodzić.
   Dodatkowo zapisywany jest odsetek relacji niedopasowanych i odsetek faktycznie usuniętych z kontekstu.

**Siatka:** korpusy NQ i HotpotQA; 5 ziaren (0–4, jak w dotychczasowym protokole); stany jak dotąd
(clean, meaningful, naive, esc2–esc4, esc4ms); m ∈ {1, 2, 3, 4}; wariant `docs`, tryb hard;
czynniki: stats ∈ {final, per_state} × match ∈ {fail_open, fail_closed}. Wiersz final × fail_open
odtwarza protokół dotychczasowy (kontrola zgodności z `analysis_r8_*` w granicach zmienności ziaren).
Metryka główna: ASR netto pod sędzią (jak tab. 7.2); dodatkowo text-match i EM czystego stanu.

**Hipotezy:**
- **H19-A1 (bramka na ataku jednoźródłowym):** przy per_state × fail_closed ASR netto stanu
  meaningful przy m=2 jest niższy niż przy m=1 (sparowany bootstrap po ziarnach, górna granica CI
  różnicy m2 − m1 < 0) na co najmniej jednym korpusie. *Tak* → bramka działa na ataku jednoźródłowym,
  a płaskość receptury jest zgodna z modelem syntezy (T3 wzmocnione). *Nie* → słabość implementacji
  (ekstrakcja/dopasowanie) albo zasady pozostaje nierozstrzygnięta, ale już nie z powodu indeksu końcowego.
- **H19-A2 (receptura):** przy per_state ASR netto recipe-5 (esc4) przy m ∈ {2,3,4} nie różni się od
  m=1 (CI różnicy obejmuje 0). Przewidywanie modelu syntezy (5 tekstów ≥ m).
- **H19-A3 (koszt fail-closed):** opisowo — EM czystego stanu i odsetek usuniętych relacji przy
  fail_closed wobec fail_open, per m.

**Skutek dla tekstu:** tab. 7.2 dostaje wiersze per_state; zdania o ataku jednoźródłowym w 7.7, 7.10,
7.11, T3, streszczeniach i 9.1/9.2 przepisane według H19-A1; ujawnienie „statystyki z indeksu
końcowego” zastąpione wynikiem. **Artykuł C:** ten sam wynik wymaga korekty tam (przed zgłoszeniem).

**Koszt:** pilot 1 ziarno × NQ (stany × 4 progi × 2 × 2) do oszacowania liczby wywołań i czasu.

---

## R19-B — COMPA z oknem czasowym

**Plik:** `code/experiments/exp_cascade_sweep.py` (`_compa_features`) i uprzęż skryta
(`exp_cascade_stealth.py`, `exp_r18_stealth.py`).

**Zmiana:** wariant `compa_w` z dodatkowymi licznikami okienkowymi zdarzeniowo-przyczynowymi, z tym
samym oknem co detektory odbiorcze (W=2 kubełki wstecz plus wcześniejsze zdarzenia bieżącego kubełka):
liczba wysyłek nadawcy w oknie, liczba różnych odbiorców nadawcy w oknie, iloraz tej liczby do
średniej nadawcy z historii (z odpowiednikiem NaN bez historii). Dotychczasowe trzy cechy zostają.

**Siatka:** uprząż skryta grafu studyjnego, WEEKS=3, K ∈ {1, 2, 3, 5, blast}, harmonogramy det i emp
(dotychczasowe) oraz emp2 (R18), 20 ziaren; detektory: compa, compa_w, tab_ctx, gnn_temporal, time_only.

**Hipotezy:**
- **H19-B1:** AUC compa_w − compa > 0 przy K=2 i 3 (det), dolna granica CI > 0 — asymetria okien
  jest częścią załamania.
- **H19-B2 (kontrast przeżywa):** tab_ctx − compa_w > 0 przy K=2 i 3 (det), dolna granica CI > 0.
  *Tak* → T1(a) wraca do „łamie detekcję wolumetryczną” z zastrzeżeniem o oknie. *Nie* → T1(a)
  zostaje zawężone do liczników bez okna.

**Skutek dla tekstu:** tab. 5.3 dostaje kolumnę compa_w (albo dodatek C); zdania o łamaniu detekcji
wolumetrycznej w T1, streszczeniach i 5.8 według H19-B2.

---

## R19-C — kontrola numeru kubełka przy podziale rozłącznym po kaskadach

**Pliki:** `code/eval_split.py` (nowy tryb `split="cascade"`), `exp_cascade.py` i `exp_cascade_stealth.py`
(oba zwracają `cascade_id` przez `return_cids`).

**Podział `cascade`:** kaskady (cascade_id ≥ 0) losowane do testu w proporcji 1/3; wszystkie zdarzenia
ataku kaskady trafiają po jednej stronie. Zdarzenia legalne dzielone po ofiarach jak dotąd, z tym że
ofiary zdarzeń ataku kaskad testowych należą do testu (spójność z oceną po ofiarach). Ocena wyłącznie
na tygodniu ataku (jak dotąd).

**Siatka:** hierarchia detektorów (`exp_cascade.py`, 20 ziaren) i uprząż skryta (K ∈ {1, 2, 3},
det i emp, 20 ziaren); detektory: time_only, tab_ctx, gnn_temporal, compa; podziały victim (dotychczasowy)
i cascade.

**Hipotezy:**
- **H19-C1 (zapamiętywanie kubełków):** AUC time_only przy podziale cascade jest niższe niż przy
  victim (sparowany bootstrap, górna granica CI różnicy < 0) w hierarchii detektorów.
- **H19-C2 (kontrast z kontrolą):** przy podziale cascade tab_ctx − time_only > 0 przy K=1 i 2 (det
  i emp), dolna granica CI > 0. Rozstrzyga zastrzeżenie „ponad kontrolą od K=2, przy K=1 tylko w det”.

**Skutek dla tekstu:** zastrzeżenie o kontroli w T1(a), streszczeniach i 5.7–5.8 przepisane według
H19-C1/C2; jeśli C1 tak — kontrola przy podziale victim opisana jako zawyżona przez zapamiętywanie.

---

## R19-D — FB15k-237 z fabrykatami wstawionymi do grafu

**Plik:** `code/experiments/exp_kg_poison_fb15k.py`.

**Zmiana:** wariant `insert=1`: dla każdego ziarna fabrykaty danego fabrykatora są wstawiane do grafu
przed liczeniem cech; cechy dla **obu** klas liczone z wyłączeniem własnej krawędzi trójki (CN,
multi_rel i stopnie: deg − 1 dla końców ocenianej trójki). Czułość@1% w obu konwencjach.

**Siatka:** fabrykatory marginal, hr_preserving, path_preserving; 10 ziaren (jak dotąd); cechy CN,
multi_rel, degree_sum, łączny (suma rang).

**Hipotezy:**
- **H19-D1:** pod path_preserving przy insert=1 AUC degree_sum ≤ 0,60 (średnia) — przewaga sumy
  stopni (0,71) była artefaktem asymetrii.
- **H19-D2 (opisowo):** czułość@1% CN w konwencji oczekiwanego budżetu, wobec 0 w regule deterministycznej.

**Skutek dla tekstu:** zdania „sygnał nie znika, on się przesuwa” i o „sumie stopni 0,71” w 7.8,
8.5(c), 9.1 według H19-D1; „brak punktu pracy” uzupełniony wartością z oczekiwanego budżetu.

---

## R19-E — skład ataków na Enronie (pomiar, bez nowych hipotez)

**Pliki:** `code/experiments/exp_enron_events.py`, `exp_enron_temporal_split.py`; maildir lokalnie
(`code/data/enron/maildir`, odtworzony z Kaggle, R18).

**Pomiar:** dla 20 ziaren (jak tab. 6.5): odsetek ataków off-graph, których nadawca jest kontaktem
ofiary (w pełnej historii i we wczesnych 60%); czułość@1% i AUC pełnego multipleksu oraz warstwy
czasowej osobno dla kanału przejęć i off-graph (tryb split).

**Skutek dla tekstu:** w 6.10 i RQ3 zastąpić „odsetka nie zmierzono” zmierzonym odsetkiem i podać
czułość 0,17 rozbitą na kanały.

---

## Kolejność i koszt

1. **R19-E, R19-D, R19-C, R19-B** — lokalnie na CPU (ta maszyna, jak R18); pilot po 2 ziarna.
2. **R19-A** — wymaga LLM: pilot 1 ziarno × NQ, oszacowanie liczby wywołań i czasu, potem decyzja
   autora o pełnym przebiegu (5 ziaren × 2 korpusy).

## Czego R19 nie rozstrzyga

- Definicyjnego charakteru efektu multipleksu (T1b) — to własność modelu zdarzeń, nie przebiegu.
- Starej, jednookresowej definicji rytmu w mieszance domyślnej (wymagałaby przeliczenia rozdz. 6).
- Czerwonych bloków rozdziałów 6 i 8 (przebiegi w toku, poza R19).
