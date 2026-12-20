# Krytyczna recenzja rozprawy doktorskiej

**Tytuł:** Warunki przyczynowości i wycieki danych w strumieniowej ewaluacji detektorów na grafach komunikacji
**Autor:** Kamil Warpechowski · **Promotor:** dr hab. Bogdan Księżopolski, prof. ALK
**Podstawa recenzji:** PDF z gałęzi main (158 stron, stan 20.12.2026), kod w `code/` i `E-Journal/`.

Recenzja jest napisana tak, jak napisałby ją wymagający recenzent zewnętrzny. Ma pomóc przygotować
rozprawę do złożenia i obrony, nie zastępuje opinii promotora ani recenzentów.

---

## 1. Charakterystyka pracy

Rozprawa bada phishing ukierunkowany (lateral phishing z przejętego konta i impersonację zewnętrzną
typu BEC) jako naruszenie grafów organizacji, a następnie te same grafy jako cel ataku w systemach
GraphRAG i pętlach agentowych z pamięcią. Ma trójczłonową tezę (T1 sygnał, T2 ewaluacja, T3 obrona
i jej granice), sześć pytań badawczych, rozdział formalny z twierdzeniami o wyciekach i trzy rozdziały
empiryczne oparte na artykułach A, B i C, rozszerzone o prace towarzyszące D, E i F. Wszystkie liczby
są powiązane z plikami wynikowymi paczki reprodukcyjnej.

## 2. Mocne strony

1. **Rzetelność raportowania** jest wyjątkowa jak na rozprawę z bezpieczeństwa ML. Wyniki negatywne
   są nazwane po imieniu (RQ1: „hipoteza nie potwierdziła się”, H3–H5 niepotwierdzone, H7d
   niespełniona). Korekty protokołu są udokumentowane (dodatek A), a cyrkularność wyniku
   multipleksu autor sam zgłasza (sekcja 6.6).
2. **Kontrole niszczące**, czyli takie, które powinny zniszczyć sygnał, jeśli jest artefaktem:
   tasowanie czasu, permutacja OSINT, detektor samego numeru kubełka, kontrola warstwowana definicji
   prawdziwości. Takich kontroli w literaturze tej dziedziny zwykle brakuje.
3. **Wynik o zależności rankingu detektorów od gęstości tła** (rozdz. 5, sekcja 8.4) jest
   wartościowy metodologicznie: ten sam detektor przegrywa na tle rzadkim i wygrywa na pełnym.
4. **Wynik negatywny dla bramki korroboracji w realnym GraphRAG** (rozdz. 7) jest dobrze postawiony:
   walidowany sędzia, replikacja na drugim potoku, płaskość wobec progu na dwóch korpusach.
5. **Reprodukowalność:** opublikowane archiwa z DOI, manifesty, testy przyczynowości w kodzie.

## 3. Uwagi zasadnicze (merytoryczne)

### 3.1. Teza T1(a) nie potwierdza się na danych realistycznych
Główny pozytywny wynik T1(a), czyli że fala odbiorcza utrzymuje się pod atakiem skrytym, zachodzi
tylko na **tle rzadkim** (graf syntetyczny, protokół matched-core). Na realnych grafach przy pełnej
gęstości detektor wolumetryczny jest na suficie (Enron 0,98–0,99), a sygnał odbiorczy wygrywa
w jednym z kilkunastu bloków (blast CollegeMsg). Rozprawa to uczciwie opisuje, ale teza i streszczenie
nadal eksponują sygnał odbiorczy jako pierwszy wynik.

Recenzent zapyta: **jaka jest praktyczna wartość dodana sygnału odbiorczego, skoro w warunkach
realistycznych dominuje prosty detektor wolumetryczny?** Odpowiedź mogłaby dać fuzja, ale jej
hipotezy w brzmieniu ścisłym nie przeszły.

*Zalecenie:* przeformułować T1(a) jako wynik warunkowy z wyraźnie wskazaną granicą, bez
przedstawiania go jako głównego wkładu. Ciężar tezy przenieść na zależność od gęstości tła (to jest
wynik, który się utrzymuje).

### 3.2. Rozprawa nie spełnia w całości własnych warunków T2
T2 stwierdza, że wynik ewaluacji coś znaczy „tylko wtedy”, gdy spełnione są cztery warunki. Tymczasem:
- warunek (ii) (rozłączność po ofiarach) nie jest mierzony, tylko założony;
- warunek (iii) (usunięcie sygnatury iniekcji) nie jest spełniony w protokole końcowym: sam numer
  kubełka daje AUC 0,67 na grafie studyjnym (tab. 5.2), a sam czas wstrzyknięcia 0,73–0,86
  w reżimie adaptacyjnym (tab. 5.8).

Z własnego kryterium rozprawy wynika więc, że część jej wyników nie spełnia warunku ważności. Jest to
napisane w ograniczeniach, ale nie wyciągnięto z tego konsekwencji dla tezy.

*Zalecenie:* albo osłabić T2 („warunki, których naruszenie zawyża wynik w mierzalny sposób”), albo
w każdej tabeli rozdz. 5 raportować wyniki względem poziomu kontroli 0,67 (np. jako różnicę).

### 3.3. Wynik T1(b) jest w dużej części definicyjny i tylko syntetyczny
Rozprawa sama przyznaje (sekcja 6.6), że likwidacja fałszywych alarmów (1,00 → 0,00) i część
przyrostu AUC wynikają z definicji generatora: legalny nowy nadawca z definicji siedzi na warstwie
OSINT, atak z definicji poza nią. Do tego:
- zimna impersonacja nie jest wykrywana (0,06@1% przy poziomie losowym 0,01);
- większość zysku AUC pochodzi z rytmu w kanale przejętych kont, nie z warstw;
- korpus realny (Enron) nie ma warstw OSINT, więc mechanizmu na danych realnych nie sprawdzono.

Mimo to streszczenie podaje „AUC 0,70 → 0,88, likwidacja fałszywych alarmów” jako wynik.

*Zalecenie:* w streszczeniu i tezie podać wynik nietautologiczny (margines OSINT pod kontrolą
permutacji: 0,79 → 0,74) zamiast definicyjnego.

### 3.4. „Odkrycie metodyczne” pułapki wycieku rytmu jest przeszacowane
Rozprawa nazywa pułapkę wycieku rytmu „najważniejszym odkryciem metodycznym”, ale sama klasyfikuje ją
jako realizację znanego mechanizmu *temporal snooping* (Arp i in.). Do tego punkt 0,03 jest częściowo
artefaktem konwencji progu przy bloku remisów, co rozprawa również przyznaje. Wkładem jest **pomiar
skali** zawyżenia na realnym korpusie, nie odkrycie mechanizmu.

*Zalecenie:* zmienić sformułowania („odkrycie” → „pomiar”) w rozdz. 1, 6 i 9.

### 3.5. Rama formalna jest elementarna, a nazwy wyników ją zawyżają
Twierdzenie 4.6 to konstrukcja, w której cecha czyta przyszłą odpowiedź równą etykiecie.
Stwierdzenie 4.10 mówi, że cecha równa etykiecie ma AUC = 1. Stwierdzenie 4.13 to zliczenie.
Punkt (iii) stw. 4.22 jest jakościowy i ma tylko szkic dowodu. Lemat 4.15 jest poprawny, ale
standardowy (tożsamość Manna–Whitneya, KS ≤ TV).

Wartość rozdziału 4 leży w **operacjonalizacji**: definicji testowalnych w kodzie i mapowaniu na
pomiary (tab. 4.1), nie w głębi matematycznej. Recenzent z informatyki teoretycznej zwróci na to
uwagę.

*Zalecenie:* nazywać konstrukcje „przykładami konstrukcyjnymi” albo „stwierdzeniami”, a wkład
rozdziału opisywać jako operacjonalizację; usunąć sformułowania o „twierdzeniowym rygorze” jako
nowości.

### 3.6. Wynik T3 opiera się na jednym modelu w trzech rolach
GLM-5.2 jest jednocześnie autorem tekstów ataku, modelem ekstrakcji i sędzią. Na HotpotQA kappa
wynosi 0,68 (próg umiarkowanej zgodności), a przedział ASR netto jest szeroki ([0,08; 0,50]).
Replikacja z drugą ofiarą nie jest ukończona (czerwone bloki). Rozprawa to opisuje, ale wniosek
„najbardziej praktyczny wynik rozprawy” jest mocniejszy niż materiał.

*Zalecenie:* przed złożeniem uzupełnić replikację z drugą ofiarą i dodać ponowną ocenę próby
walidacyjnej sędzią z innej rodziny modeli.

### 3.7. Spójność tematyczna i tytuł
Tytuł obejmuje tylko T2 (wycieki w ewaluacji). Detekcja lateral phishingu, multipleks BEC, zatruwanie
GraphRAG i pętle agentowe to cztery tematy połączone *a posteriori* zasadą kanału zapisu, którą
rozprawa sama nazywa zasadą projektową, nie twierdzeniem. Recenzent zapyta, **co jest jednym
problemem naukowym rozprawy**.

*Zalecenie:* rozważyć tytuł obejmujący oba człony, np. „Grafy organizacji w detekcji phishingu
ukierunkowanego: sygnał, warunki ewaluacji i granice obrony”, albo wyraźnie zawęzić rozprawę do T1–T2
i przenieść rozdział 7 z pętlą do „rozszerzeń”.

### 3.8. Swoboda badacza i prerejestracja
Prerejestracja obejmuje fuzję (R15), pracę E i eksperymenty bramki, ale nie podstawowe eksperymenty
rozdziałów 5 i 6. Te przeliczano wielokrotnie po poprawkach protokołu: ocena na tygodniu ataku,
naprawa generatora, fabrykator legacy, rytm generatora. Poprawki są uzasadnione, ale ich liczba
tworzy ryzyko wyboru ścieżek analizy (*garden of forking paths*).

Przy fuzji wzór w prerejestracji jest niezgodny z jej słownym brzmieniem. Fuzję włączono do pracy
mimo niepotwierdzonych hipotez, a rekomendacja nr 4 w zakończeniu opiera się na wyniku
eksploracyjnym.

*Zalecenie:* w rozdz. 1 lub 4 dodać akapit o historii protokołu i o tym, które wyniki są
konfirmacyjne, a które eksploracyjne. W rekomendacji 4 dopisać, że wynik jest eksploracyjny.

### 3.9. Wkład własny a prace współautorskie
Sekcja 7.9 opiera się na twierdzeniu i protokole P. Kurasia. Propozycja 1 ma „szkic dowodu do
przeglądu przez autora twierdzenia bazowego”. Znacznik [DO SPRAWDZENIA] o zakresie własnego wkładu
jest nierozstrzygnięty. Punkt (vi) wkładu zalicza pracę D, w której autor jest współautorem.

*Zalecenie:* rozstrzygnąć znacznik, doprowadzić dowód do wersji końcowej albo opisać propozycję jako
hipotezę. Pracę D przenieść z „wkładu rozprawy” do „prac towarzyszących”.

## 4. Błędy faktyczne i niespójności (do poprawy)

| # | Miejsce | Problem | Poprawka |
|---|---|---|---|
| F1 | sekcja 7.9 (Wynik 2), sekcja 8.5.1 | spadek progu pod bramką dowodową przy ρ=4 podany jako 0,31Δ (runda 4); ta sama sekcja 7.9 wyżej podaje 0,37Δ z rundy 5 | ujednolicić na wynik rundy 5 (0,26/0,37Δ) albo jawnie oznaczyć, że 0,31 to runda 4 |
| F2 | sekcja 5.3 | „liczba epok (200) … wspólne dla wszystkich detektorów i reżimów”, a w kodzie liczba epok zależy od eksperymentu (80–200: `exp_cascade.py` 200, `exp_cascade_stealth.py` 100, `exp_cascade_enron.py` 80, `exp_cascade_tgn.py` 50); dodatek C podaje „100 epok” / „100–120” | podać faktyczne wartości per eksperyment (tabela w dodatku C) |
| F3 | równania (5.2)–(5.3) a dodatek C.2 | rozdz. 5 opisuje aktualizację pamięci „kubełek po kubełku”; kod i dodatek — porcjami po 64 zdarzenia wewnątrz kubełka | poprawić opis w rozdz. 5 (porcje jednoczesne wewnątrz kubełka) |
| F4 | Abstract (EN) | „Chapter 7 gives measurable counterexamples” — po dodaniu rozdz. 2 to rozdział 8 | zmienić na „Chapter 8” |
| F5 | rozdz. 6.7 i 6.11, tab. 6.6 | nagłówek kolumny „zr.-FPR” (relikt „zrealizowany”) | „rz. FPR” |
| F6 | tab. 6.3 | „Multiplex (tasowany)” | „multipleks (tasowany)” |
| F7 | sekcje 7.7, 8.5.1, 8.7, 9.5 | pozostałe anglicyzmy: *multiplicity*, *provenance*, *exposure*, *out-of-band*, *triage*, „Stress-testy”, „werdykt wrappera”, *patient zero*, *graph-first*, *single-query*, *tell-tale* | ujednolicić z resztą tekstu (krotność, proweniencja, ekspozycja, innym kanałem, triaż, nakładka) |
| F8 | rozdz. 1 (RQ6), rozdz. 5.1 | „evidence gate” i „poza pasmem kanału komunikacji” — przeoczone w rundach językowych | „bramka dowodowa”, „innym kanałem” |
| F9 | cały tekst (44 razy) | „Ho et al.”, „Kapoor and Narayanan” w polskim tekście (natbib) | skonfigurować natbib/bst na „i in.” oraz „i” |
| F10 | rozdz. 6 (CZEKA), rozdz. 9 (CZEKA), sekcja 7.9 (DO SPRAWDZENIA) | trzy znaczniki niedokończonej treści | uzupełnić przed złożeniem; rozprawa nie może iść do recenzji z placeholderami |
| F11 | front matter | dwie listy skrótów („Lista skrótów” i „Wykaz terminów i skrótów”) | połączyć w jeden wykaz |
| F12 | „Oświadczenie o samodzielności” | rozprawa była redagowana i częściowo pisana z pomocą asystenta AI (m.in. rozdział 2, sekcje „Dane” i „Dyskusja”, dodatki C i D, poprawki językowe) | sprawdzić zasady ALK dotyczące narzędzi generatywnych i dodać deklarację ich użycia; zakres pracy własnej opisać zgodnie z prawdą |

## 5. Uwagi redakcyjne

- **Gęstość tekstu:** średnie zdanie ma 32 słowa, a 312 zdań przekracza 40 słów. Liczne nawiasy
  w nawiasach i średniki utrudniają lekturę. Streszczenie jest jednym akapitem z kilkunastoma
  liczbami.
- **Powtórzenia:** te same liczby wracają wielokrotnie (np. 0,73 pojawia się 37 razy). Odpowiedzi na
  RQ są podane trzy razy: w podsumowaniach rozdziałów, w sekcji 8.2 i w sekcji 9.1. Rozdziały 8 i 9
  częściowo się dublują; skrócenie o 10–15 stron poprawiłoby odbiór bez straty treści.
- **Asekuracja:** słowo „uczciwy” w różnych formach pada 50 razy. Recenzent może odczytać to jako
  retorykę zamiast argumentu; lepiej pokazać kontrolę niż ją nazywać.
- **Rozdział 2 „Podstawy”** jest poprawny, ale ogólny i częściowo pokrywa się z rozdziałami 3 i 4
  (TGN, wycieki, metryki). Warto skrócić powtórzone fragmenty i dodać odesłania.
- **Nazewnictwo detektora „COMPA”:** to detektor inspirowany COMPA, nie COMPA. Etykieta w tabelach
  sugeruje porównanie z oryginalną metodą; lepiej „wolumetryczny (wg COMPA)”.
- **Tabele z kodami warunków** (`adaptive_bounded`, `recipe-5 (naive)`, `eu_temporal`) w tekście
  polskim — w tabelach głównych zastąpić polskimi nazwami, kody zostawić w dodatku.

## 6. Pytania, których należy się spodziewać na obronie

1. Skoro na realnym Enronie przy pełnej gęstości detektor wolumetryczny osiąga AUC 0,98–0,99, co
   praktycznie wnosi sygnał odbiorczy? W jakim wdrożeniu by go Pan zastosował?
2. Teza T2 podaje cztery warunki konieczne, a protokół końcowy nie spełnia warunku (iii). Które
   wyniki rozprawy uważa Pan za ważne w świetle własnego kryterium?
3. Na ile wynik multipleksu (0,70 → 0,88, FP 1,00 → 0,00) jest skutkiem definicji generatora? Jaki
   eksperyment na danych realnych mógłby go potwierdzić?
4. Czym różni się pułapka wycieku rytmu od znanego *temporal snooping*? Co jest tu nowe?
5. Twierdzenie 4.6 jest konstrukcją trywialną matematycznie. Na czym polega jego wartość?
6. Dlaczego ten sam model generuje ataki, ekstrahuje graf i ocenia odpowiedzi? Jak to wpływa na ASR?
   Jakie są wyniki z drugą ofiarą?
7. Ile razy zmieniano protokół eksperymentów rozdziałów 5 i 6 i jak Pan kontrolował ryzyko
   dopasowania analizy do wyniku?
8. Fuzja nie potwierdziła prerejestrowanych hipotez. Dlaczego jest w pracy i w rekomendacjach?
9. Co w rozdziale 7.9 jest Pana wkładem, a co wkładem P. Kurasia? Czy Propozycja 1 ma pełny dowód?
10. Jaki jest jeden problem naukowy rozprawy? Dlaczego tytuł mówi tylko o warunkach ewaluacji?
11. Punkt pracy (1% FPR) jest trzy rzędy wielkości od progu produkcyjnego. Czy którykolwiek wynik
    przenosi się na ten próg?
12. Zasada kanału zapisu ma kontrprzykłady w obie strony. Czym różni się od heurystyki i jak można by
    ją sfalsyfikować?

## 7. Konkluzja

Merytorycznie rozprawa zawiera oryginalny i rzetelnie udokumentowany materiał empiryczny.
Szczególnie wartościowe są: pomiar zależności rankingu detektorów od gęstości tła, pomiar skali
zawyżenia przez wyciek rytmu na realnym korpusie oraz wynik negatywny dla korroboracji w GraphRAG.
Ma przy tym wyraźne słabości: kluczowe pozytywne wyniki T1 są warunkowe albo syntetyczne, rama
formalna jest elementarna, a tytuł i teza nie oddają, co faktycznie zostało pokazane.

**W obecnym stanie rozprawy nie należy składać.** Blokują to trzy znaczniki niedokończonej treści
(F10) oraz kwestia oświadczenia i deklaracji użycia narzędzi AI (F12). Po ich usunięciu, poprawieniu
niespójności F1–F9 i przeformułowaniu tezy zgodnie z uwagami 3.1–3.5 rozprawa ma realne szanse na
pozytywne recenzje. Uwagi 3.1, 3.2 i 3.7 będą jednak najpewniej podnoszone na obronie.

## 8. Priorytety poprawek

**Blokujące (przed złożeniem):** F10 (placeholdery), F12 (oświadczenie i deklaracja AI),
3.6 (replikacja z drugą ofiarą), 3.9 (dowód Propozycji 1, zakres wkładu).

**Ważne (przed recenzją):** F1–F4 (niespójności faktów), 3.1–3.4 (przeformułowanie tezy i wkładu),
3.8 (konfirmacyjne a eksploracyjne), tytuł (3.7).

**Redakcyjne:** F5–F9, F11, uwagi z sekcji 5.

---

## 9. Stan poprawek (20.12.2026)

| Pozycja | Stan |
|---|---|
| F1 | poprawione: sekcje 7.9 i 8.5.1 podają wynik rundy 5 (−0,26Δ / −0,37Δ, projekt skrzyżowany) |
| F2 | poprawione: rozdz. 5 opisuje epoki zależne od eksperymentu; nowa tab. C.2 z liczbą epok dla każdego skryptu (z kodu, stała `EPOCHS`) |
| F3 | poprawione: rozdz. 5 opisuje aktualizację pamięci porcjami do 64 zdarzeń wewnątrz kubełka, zgodnie z kodem i dodatkiem C |
| F4 | poprawione: „Chapter 8” w streszczeniu angielskim |
| F5, F6 | poprawione: „rz. FPR”, „Multipleks (tasowany)” |
| F7, F8 | poprawione: krotność, proweniencja, ekspozycja, „innym kanałem”, triaż, test obciążeniowy, nakładka, „od grafu”, „ślad w treści”, bramka dowodowa (30 miejsc) |
| F9 | poprawione: styl `unsrtnat-pl.bst` (kopia `unsrtnat.bst`) daje „i in.” oraz „i” w odwołaniach i bibliografii |
| F11 | poprawione: jeden „Wykaz skrótów i terminów” za spisem treści, bez dublujących się haseł |
| F10, F12, uwagi 3.1–3.9 | do decyzji autora |
