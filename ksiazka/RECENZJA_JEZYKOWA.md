# Recenzja językowa książki „Graf, czas i zaufanie”

Zakres: wszystkie pliki `*.tex` w `ksiazka/`, bez wydruków programów (`verbatim`) i bez kodu.
Metoda: automatyczne wyszukiwanie angielskich słów i typowych kalek, potem czytanie podejrzanych
miejsc w kontekście. Liczby w nawiasach to wystąpienia w tekście (bez wydruków).

Podział:
- **A. Błędy** do poprawienia: złe tłumaczenie, fałszywy przyjaciel, błąd składni.
- **B. Anglicyzmy z dobrym polskim odpowiednikiem**: warto zamienić w całej książce.
- **C. Terminy branżowe**, które w polskim IT funkcjonują: decyzja redakcyjna.
- **D. Kalki stylistyczne**: drobne.

---

## A. Błędy

| # | Miejsce | Jest | Problem | Propozycja |
|---|---|---|---|---|
| A1 | `r08_rag.tex:33`, `:89` | „punkt dostępu do modelu” | *endpoint* przetłumaczony jak *access point* (punkt dostępowy Wi‑Fi). Znaczenie jest inne. | „punkt końcowy API modelu” albo po prostu „API modelu” |
| A2 | `n06_fuzja.tex:46`, `:92` | „stacking go dorównuje” | Zły przypadek: *dorównać* łączy się z celownikiem. | „fuzja nadzorowana mu dorównuje” |
| A3 | `d2_cwiczenia.tex:180` | „dorównuje lub lekko przewyższa najlepszy detektor” | Dwa czasowniki z różnymi przypadkami przy jednym dopełnieniu. | „dorównuje najlepszemu detektorowi albo nieznacznie go przewyższa” |
| A4 | `n01_zagrozenia.tex:60`, `d3_kod.tex:17` | „kompromitacja” (konta) | Fałszywy przyjaciel: *compromise* to nie *kompromitacja* (ośmieszenie). | „przejęcie konta”, „włamanie” |
| A5 | `n06_fuzja.tex:26`, `:30`, `:60`, `:92`, `d2_cwiczenia.tex:179`, `n20_laboratorium.tex:95`, `d3_kod.tex:26` | „stacking” jako nazwa metody z wynikiem 23 z 26 | Niespójne z ustaloną nazwą: wynik 23/26 należy do **fuzji nadzorowanej** (regresja logistyczna na rangach, out-of-fold). Tak nazywają go rozdz. 6 (`r06_kaskada.tex:206`), rozdz. 25 i artykuł A. | „fuzja nadzorowana”; przy pierwszym użyciu: „fuzja nadzorowana (w literaturze: *stacking*)” |
| A6 | `r04_wycieki.tex:76`, `r05b_dziennik.tex:45`, `d2_cwiczenia.tex:43` | „fabrykator honorował sfałszowaną warstwę” | Kalka *to honor*; po polsku „honorować” to „uznawać (np. bilet)”, w tym kontekście niezrozumiałe. | „fabrykator uznawał (respektował) sfałszowaną warstwę”, a najlepiej opisowo: „fabrykator traktował sfałszowaną warstwę jak prawdziwą w każdym zdarzeniu” |
| A7 | `n15_produkcja.tex:4` | „karmi kolejkę SOC” | Kalka *feeds*. | „zasila kolejkę SOC” |
| A8 | `r09_zatruwanie.tex:56` | „Stany ataku: jeden pasaż…” | Kalka *attack states*; chodzi o warianty lub poziomy ataku. | „Warianty ataku: …” |
| A9 | `n16_graphrag_krok.tex:46`, `r09_zatruwanie.tex:56` | „jeden pasaż (,,meaningful'')” | Angielskie słowo w cudzysłowie bez wyjaśnienia. | „jeden fragment o sensownej treści (wariant *meaningful* z PoisonedRAG)” |

## B. Anglicyzmy z dobrym polskim odpowiednikiem

| # | Termin (wystąpienia) | Propozycja | Uwagi |
|---|---|---|---|
| B1 | **run, runy, runów…** (41) | **przebieg, przebiegi** | Książka już używa „przebieg” w 21 miejscach (np. rozdz. 22, lista kontrolna), więc oba słowa mieszają się w tym samym znaczeniu. Największa niespójność w tekście. |
| B2 | **evidence gate** (16) | **bramka dowodowa** (*evidence gate*) | Rozprawa raz używa „bramki dowodowej”. Angielską nazwę zostawić raz, w nawiasie przy definicji i w słowniczku. |
| B3 | **per grupa / per zdarzenie / per kampania / per run / per etap** (30) | „dla każdej grupy”, „na zdarzenie”, „w podziale na grupy”, „osobno w każdej grupie” | Łacińskie *per* w tej funkcji to kalka z angielskiego. „Kalibracja per grupa” → „kalibracja osobno dla każdej grupy”; „metryki per zdarzenie” → „metryki liczone na zdarzenie”. |
| B4 | **zrealizowany FPR** (6) | **rzeczywisty FPR** | Kalka *realised*. |
| B5 | **głód progu** (5, tytuł sekcji w rozdz. 23) | „niedobór alarmów przy globalnym progu” albo „efekt globalnego progu” | Kalka *threshold starvation*. Termin nie istnieje ani po polsku, ani w literaturze angielskiej, więc czytelnik go nie rozpozna. |
| B6 | **pasaż, pasaży** (10) | **fragment, fragmenty** | Kalka *passage*. Ta sama książka nazywa te same jednostki „fragmentami” w rozdz. 9 i 16, więc to też niespójność. |
| B7 | **punkt ślepy** (6) | **martwe pole** | Polski frazeologizm na *blind spot*. |
| B8 | **ingestia, ścieżka ingestii** (7) | „pozyskiwanie”, „wprowadzanie danych”, „ścieżka napływu dokumentów” | *Ingestia* to w polszczyźnie termin medyczny (przyjmowanie pokarmu). |
| B9 | **pipeline, pipeline'u** (9) | **potok przetwarzania** (albo „potok”) | Formy „pipeline'em” i „pipeline'u” są szczególnie niezgrabne. |
| B10 | **ranker kolejki** (3) | „mechanizm ustalania kolejności alarmów”, „sortowanie kolejki” | `r03_metryki.tex:68`, `r12_soc.tex:10`, `:88` |
| B11 | **tryb cienia** (2) | „tryb obserwacyjny” („bez reakcji na alarmy”) | Kalka *shadow mode*. |
| B12 | **weryfikacja/kontrola poza pasmem** (3) | „weryfikacja innym kanałem (np. telefon zwrotny)” | Kalka *out-of-band*; w polszczyźnie ogólnej niezrozumiałe. |
| B13 | **ataki lateral, kanał lateral** (5) | „ataki z przejętego konta wewnętrznego”, „kanał wewnętrzny” | Angielski przymiotnik wstawiony w polskie zdanie. Termin „lateral phishing” jako nazwa własna może zostać. |
| B14 | **baseline'y** (1, `r12_soc.tex:52`) | „profile i punkty odniesienia” | |
| B15 | **cue pochodzenia** (1, `r10_petle.tex:129`) | „sygnał pochodzenia”, „wskazówka co do źródła” | |
| B16 | **Run kontrolny** (`r10_petle.tex:120`, `n24:263`, `:315`) | „przebieg kontrolny” | Część B1. |
| B17 | **in-sample** (2) | „na danych uczących” („fuzja uczona i oceniana na tych samych zdarzeniach”) | |
| B18 | **impersonacja (zimna, zewnętrzna)** (7) | „podszywanie się” („podszywanie się bez historii kontaktu”) | Słowniczek sam definiuje ją jako „podszywanie się”. *Impersonacja* jest w słownikach, ale brzmi jak kalka. Jeśli to termin z artykułów, można go zostawić z polską glosą przy pierwszym użyciu. |
| B19 | **tor kontrolowany / tor realny** (18) | „wariant kontrolowany / wariant rzeczywisty” albo „eksperyment kontrolowany / eksperyment na prawdziwym systemie” | *Tor* to kalka *track*. Metafora jest zrozumiała, ale nienaturalna. |

## C. Terminy branżowe: decyzja redakcyjna

Te słowa funkcjonują w polskim IT. Proponuję je zostawić, ale konsekwentnie: przy pierwszym
użyciu z polskim wyjaśnieniem, potem bez kursywy.

- **prompt** (19): zostawić. W polskich tekstach o modelach językowych to standard. Ewentualnie przy pierwszym użyciu „prompt (polecenie dla modelu)”.
- **benchmark** (25): zostawić.
- **fan-out** (14): zostawić jako termin, bo jest w słowniczku. W tekście ciągłym można pisać „liczba odbiorców”, np. „atak z jednym odbiorcą” zamiast „fan-out 1”.
- **out-of-fold** (14): zostawić jako termin techniczny, przy pierwszym użyciu z glosą „(wyniki dla każdego zdarzenia z modelu, który go nie widział)”.
- **bootstrap, ranking, crawler, gradient boosting, cross-fitting, jailbreak, spear phishing**: zostawić.
- **kubełek** (*bucket*): poprawny polski termin informatyczny.
- **ulubieniec** (*favourite*, 13): rozważ „faworyt”, które po polsku brzmi naturalniej i ma to samo znaczenie.
- **krajobraz** (*landscape*): dopuszczalne, bo w obliczeniach ewolucyjnych mówi się o „krajobrazie przystosowania”. Warto raz wyjaśnić.
- **sygnatura / podpis iniekcji** (7 / 4): oba warianty nazywają ten sam termin. Ujednolicić na **sygnaturę iniekcji**, bo tak jest w słowniczku i w tytułach sekcji. Zmienić: `d3_kod.tex:23`, `n07_enron.tex:97`, `n26_czytanie.tex:15`, `:74`.
- **kontekst ręczny** (`r06_kaskada.tex`, 4): skrót myślowy od *hand-crafted context features*. Lepiej „ręcznie zaprojektowane cechy kontekstu” przy pierwszym użyciu, potem „detektor kontekstu”.

## D. Kalki stylistyczne (drobne)

- **„ma sens”** (5; `n05_gnn.tex:74`, `:103`, `r03_metryki.tex:99`, `r12_soc.tex:98`, `r13_poslowie.tex:26`): kalka *makes sense*, dziś powszechna, ale w książce można lepiej: „jest uzasadniona”, „kiedy warto użyć sieci grafowej”, „przy jakiej prewalencji wynik coś znaczy”.
- **„Dokładnie to zaobserwowano”**, **„dokładnie to, co…”** (4): kalka *exactly this*. Lepiej „Właśnie to zaobserwowano”, „właśnie to, co…”.
- **„rozjazd między ewaluacją a produkcją”** (`n15_produkcja.tex:45`): kolokwializm. Lepiej „rozbieżność”.
- **„ewaluacja”** (6): dopuszczalne, ale „ocena” albo „testy” są naturalniejsze. Tytuł „Lista kontrolna ewaluacji” mógłby brzmieć „Lista kontrolna oceny detektora”.
- **„Pokrętła stabilności”, „pokrętło lokalności”** (3): metafora *knob*. Zrozumiała i dopuszczalna w tekście popularnym; ewentualnie „parametry sterujące”.

## Co sprawdziłem i nie budzi zastrzeżeń

Terminy statystyczne (przedział Wilsona, test znaków, efektywna liczebność, estymator, korekta Holma),
„czułość”, „prewalencja”, „punkt pracy”, „osadzenia”, „dryf”, „wyciek”, „receptura”, „ładunek”,
„odwrotne proxy”, „sędzia” oraz nazwy własne zbiorów danych i narzędzi.

## Proponowana kolejność poprawek

1. Błędy A1–A9 (ręcznie, każde w kontekście).
2. B1 „run” → „przebieg” (41 miejsc, z odmianą; ręczny przegląd, bo „runda” i „run” sąsiadują).
3. B2, B3, B4, B5, B6, B7: ujednolicenie terminów w całej książce, razem ze słowniczkiem.
4. Pozostałe B i ujednolicenie „sygnatury iniekcji” z części C.
5. D według uznania.
6. Przebudowa i kontrola, że wydruki programów (`verbatim`) zostały nietknięte, bo są dosłownym wyjściem skryptów.

---

## Runda 2 (książka i rozprawa)

Szersze wyszukiwanie angielskich słów (końcówki *-ing/-tion*, litery *q, x, v*, dwuznaki *th, sh, ck*)
oraz zaległe pozycje C i D z rundy 1.

**Oba dokumenty**
- „ulubieniec” → **„faworyt”** (wszystkie formy).

**Książka (pozycje C i D z rundy 1)**
- „ma sens” → „jest uzasadniona”, „coś znaczy”; tytuł sekcji „Kiedy warto użyć sieci grafowej”.
- „Dokładnie to…” → „Właśnie to…”; „rozjazd” → „rozbieżność”.
- „Lista kontrolna ewaluacji” → „Lista kontrolna oceny detektora”.
- „prompt” z glosą przy pierwszym użyciu („polecenie dla modelu”).

**Rozprawa**
- „retrieval, retrievalu, retrievalem, retrieve'uje” → „wyszukiwanie” (z odmianą); „retrievery, chunking” → „mechanizmy wyszukiwania, podział na fragmenty”.
- „chunk, chunki, chunków” → „fragment”.
- „sweep (fabrykacji, parametrów)” → „przegląd (poziomów fabrykacji, parametrów)”.
- „exposure” → „ekspozycja” (nie „narażenie”, które w rozprawie oznacza Susc); „append-only” → „tylko do dopisywania”; „warstwa LIVE” → „warstwa na żywo”.
- „multiplex” → „multipleks”, „sieci multipleksowe” (bez etykiet `\label`/`\ref` i nazw plików `exp_multiplex.csv`).
- „score” w tekście ciągłym → „wynik”; „lookup” → „tablica przeglądowa”; „snapshot” → „migawka”; „rozkład deploymentowy” → „wdrożeniowy”; „deployowalna” → „możliwa do wdrożenia”.
- Pojedyncze słowa: „vendorzy” → „dostawcy”; „demotion” → „obniżenie wagi”; „wrapper” → „nakładka”; „floor” → „podłoga”; „lock-in” → „utrwalenie przejęcia”; „adversarialny” → „z przeciwnikiem / white-box”; „sanity-check” → „kontrola poprawności”; „time-shuffle” → „tasowanie czasu”; „off-rhythm” → „poza rytmem”; „timing” → „odstępy czasowe”; „pacing” → „tempo wysyłek”; „single-recipient” → „na jednego odbiorcę”; „rollback” z glosą; „provenance” → „proweniencja”.
- Tabela narażenia w rozdz. 5: Executive / Senior manager / Mid-level / Junior → Zarząd / Wyższa kadra / Średni szczebel / Młodszy personel.

**Zostawione świadomie** (nazwy kodów, metod i warunków z tabel albo terminy z polską glosą): rhythm-only,
hr-/path-preserving, matched-core, stealthy det/emp, recipe-5 (naive), clean/naive/esc4ms, text-match,
meaningful, planted-in-context, top-5, fold, insider, burst, triaż, temporal snooping, snowballing,
freshness, undershoot (w nawiasie jako glosa), repetycja, proweniencja.

---

## Runda 3: fałszywi przyjaciele i kalki znaczeniowe

| Było | Problem | Jest |
|---|---|---|
| marża (+0,10 AUC) | *margin*; po polsku „marża” to narzut handlowy | **przewaga** |
| sugestywna, nie wykazana | *suggestive*; po polsku „sugestywny” = obrazowy, przekonujący | **prawdopodobna, ale niewykazana** |
| instancja, instancjonuje | *instance*; w polszczyźnie ogólnej „instancja” to szczebel sądu lub urzędu | **realizacja, konkretyzuje**; „cztery instancje zagrożeń” → **cztery warianty** |
| bias (w tekście ciągłym) | anglicyzm; termin statystyczny to „obciążenie” | **obciążenie** (z dopasowaniem rodzaju: „$b$ --- obciążenie, które…”) |
| egzekucja (ataku) | *execution*; po polsku egzekucja wyroku lub długu | **wykonanie** |
| asercja | *assertion* | **stwierdzenie** |
| penetracja (fragmentu do opisów) | *penetration* | **przenikanie** |
| finalny (runda, wersja) | *final* | **końcowy, ostateczny** |
| adresuje (zarzut) | *to address* | **odpowiada na, rozwiązuje** |
| eksponujemy, eksploatować | *expose, exploit* | **pokazujemy jawnie, wykorzystać** |
| eroduje | *erodes* | **maleje, słabnie, spada** |
| ląduje, wylądowała, na czubku | *lands, on top* (potoczne) | **plasuje się, trafia, na szczycie** |
| markuje (atak) | *marks* | **oznacza** |
| siedzi (sygnał, nadawca) | potoczne *sits* | **tkwi, znajduje się, jest niżej** |
| wspierające (notatki), wsparcie (warstwy) | *support* w znaczeniu „potwierdzać” | **potwierdzające, potwierdzenie, oparcie** |

**Sprawdzone i zostawione:** „realny” (w słownikach także w znaczeniu „istniejący w rzeczywistości”),
„płaski” (o krzywej), „przeżywa” (o truciźnie, przenośnia), „ewentualnie” (użyte poprawnie, w znaczeniu
„albo”), „detekcja”, „walidowany”, „scenariusz”, „naiwny” (atak naiwny jako termin), „surowy” (ASR),
„dramatyczna” (użyte poprawnie).

---

## Runda 4: typografia i interpunkcja

- **Jednoliterowe słowa na końcu wiersza** (a, i, o, u, w, z): w obu dokumentach dodano twarde spacje
  (`~`) wiążące je z następnym wyrazem: 5231 miejsc. Chronione: wzory, wydruki programów, argumenty
  poleceń (`\ref`, `\cite`, `\texttt`, `\url` i in.), preambuła, angielskie streszczenie i lista artykułów,
  czerwone bloki.
- **Cudzysłowy w rozprawie**: 13 cudzysłowów zamykanych prostym `"` (w druku angielski znak) oraz 3
  w stylu `,,…''` i ` ``…'' ` ujednolicono do „…”.
- **„vs” w rozprawie** (11) → „wobec”, „i”, „albo”, „w funkcji” zależnie od kontekstu.
- Długie nazwy plików w `\texttt` dostały możliwość łamania (`\allowbreak`), co zmniejszyło jedno
  przepełnienie z 70 do 20 pt.

**Sprawdzone bez uwag:** kropka dziesiętna w tekście (jedyne trafienie to numer wersji LightRAG 1.5.7),
przecinki przed „który/że/gdy/bo/aby/jeśli/ale” (19 trafień, wszystkie poprawne), powtórzone słowa,
tytuły (wielkie litery tylko w nazwach własnych), cudzysłowy w książce (spójnie `,,…''`).
