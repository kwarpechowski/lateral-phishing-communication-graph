# R30 — prerejestracja (przed kodem)

Data: 29.12.2026. Status: **zaakceptowane przez autora** (29.12.2026, przed kodem). Uściślenia na końcu dopisane po
akceptacji, przed napisaniem kodu i przed jakimkolwiek przebiegiem.

## Po co

Dwie recenzje wersji TDSC artykułu A (29.12.2026) wskazały braki, których nie da się usunąć tekstem:

1. bramka 3 nie była liczona dla cech lokalnych (1-hop), czyli dla zwycięzcy bramki 2 na grafie studyjnym;
2. bramka 3 kodem artykułu nie była liczona na grafach realnych;
3. werdykty bramki 3 zapadają przy mniej niż dwóch oczekiwanych alarmach na przebieg;
4. atakujący nie przypomina zmierzonych zachowań, a przewagi obu linii bazowych wynikają z iniekcji.

## Co już widzieliśmy przed tym projektem

Projekt nie jest ślepy. Przed spisaniem znaliśmy R29 oraz przebiegi `code/tool` na `CollegeMsg` i `Eu-core`
(`results/tool/`), w których na obu logach warunek bramki 3 spełnia tylko wolumetria z progiem kroczącym. Hipotezy
B dotyczą tego samego zjawiska innym kodem i na Enronie, ale na Eu-core nie są niezależne od tamtej obserwacji.

## Zasady wspólne

Jak w R29: kod commitowany przed przebiegami, `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`,
hiperparametry bez zmian, bootstrap 5000 po przebiegach, 95% CI, ziarno 99 tylko do próby kodu. Wyłącznie detektory
tablicowe (LightGBM). **GNN nie liczymy**: tezy artykułu o sieci grafowej zostają ograniczone do R27–R29.
Po zobaczeniu wyników nie zmieniamy cech, okna, progu, poziomów ani listy detektorów.

„Trzyma budżet” = średni zrealizowany odsetek fałszywych alarmów między 0,5 a 2 na 1000 we wszystkich reżimach
danego bloku (kryterium z R29, bez zmian). Obok werdyktu raportujemy przedział i odsetek pojedynczych przebiegów
w paśmie.

## Blok A — bramka 3 na grafie studyjnym z cechami lokalnymi

- Detektory: 1-hop, pełny kontekst, wolumetria (wejścia okienkowe jak w R29, blok C). Progi: stały i kroczący.
- Reżimy: kaskada domyślna oraz skryta emp2, K = 1, 2, 3, bez limitu. 40 nowych par (trening 1100+i, test 1000+i).
- Poziomy tła: 60 (jak w R29) i 600 wiadomości legalnych na kubełek. Przy 600 tydzień testowy ma ok. 17
  oczekiwanych alarmów zamiast ok. 1,7. Poziom 600 zmienia także gęstość tła, więc nie jest czystym powtórzeniem.

Hipotezy (wejścia okienkowe, próg kroczący):

- **H30-A1:** przy tle 60 cechy 1-hop trzymają budżet.
- **H30-A2:** przy tle 600 kontekst trzyma budżet.
- **H30-A3:** przy tle 600 wolumetria trzyma budżet (w R29 przekraczała granicę o mniej niż błąd próby).

## Blok B — bramka 3 na grafach realnych

- Grafy: Enron (bez kopii) i Eu-core (hipotezy); `CollegeMsg` tylko opisowo, bo mediana tygodnia to ok. 630
  wiadomości i mniej niż jeden oczekiwany alarm.
- Okno: trzy kolejne tygodnie — trening, kalibracja, praca — losowane spośród okien, w których każdy z trzech tygodni
  ma co najmniej 2000 wiadomości legalnych. Wcześniejsza część korpusu zasila historię. 40 przebiegów na graf; okna
  mogą się powtarzać między przebiegami, liczbę różnych okien raportujemy.
- Atak: generator z R24 z jedyną zmianą: początki kampanii losowane w tygodniu treningowym albo tygodniu pracy.
  Reżimy: blast, skryty det, skryty emp, adaptacyjny.
- Detektory: 1-hop, kontekst (kontakty z przeszłości), wolumetria (liczniki z ostatnich 28 kubełków). Ocena na
  **wszystkich** wiadomościach tygodnia kalibracji i pracy, bez próbkowania legalnych.
- Progi: stały (z tygodnia kalibracji) i kroczący (co 4 kubełki z poprzednich 28, łącznie z atakiem).

Hipotezy (próg kroczący; osobno dla Enronu i Eu-core, spełniona = oba grafy):

- **H30-B1:** wolumetria trzyma budżet.
- **H30-B2:** kontekst trzyma budżet.
- **H30-B3:** żadna konfiguracja trzymająca budżet nie wykrywa więcej niż połowy kampanii skrytych (górna granica
  CI ≤ 0,50).

## Blok C — atakujący bliższy rzeczywistości (bramki 1 i 2, podział łączny)

20 nowych ziaren (300–319), detektory: 1-hop, kontekst, wolumetria, wolumetria okienkowa, kontrola numeru kubełka.

- **C1, masowa wysyłka i rzadkie przekazywanie** (Enron, Eu-core, `CollegeMsg`): przejęte konto pisze w jednym kubełku
  do min(100, wszyscy dotychczasowi adresaci); p_inf = 0,01 i 0,1.
- **C2, naśladowanie odbiorców i tempa** (te same grafy): reżim adaptacyjny, odbiorcy losowani proporcjonalnie do
  wcześniejszych liczb wiadomości, liczba wysyłek w kubełku losowana z rozkładu nosiciela.
- **C3, naśladowanie rytmu** (graf studyjny): skryty det i emp2, K = 1, 2, 3, bez limitu; każda wysyłka przesunięta na
  najbliższy następny kubełek należący do rytmu konta; wysyłki poza tydzień pomijane.

Hipotezy:

- **H30-C1:** przy p_inf = 0,01 lepsza z dwóch wolumetrii ma AUC wyższe od kontekstu na każdym grafie
  (dolna granica CI > 0).
- **H30-C2:** w C2 przewaga lepszej wolumetrii nad kontekstem spada poniżej 0,05 na każdym grafie (górna granica CI).
- **H30-C3:** w C3 przewaga cech 1-hop nad wolumetrią przy K = 1 i 2 jest mniejsza niż 0,05 w obu harmonogramach
  (górne granice CI).

## Skutek dla tekstu

- A: tabela alarmów dostaje wiersze 1-hop; jeśli H30-A2 albo A3 zmienia werdykt z R29, artykuł podaje werdykt przy
  tle 600 obok dotychczasowego i pisze, że wynik przy tle 60 był w granicach błędu.
- B: sekcja o bramce 3 przechodzi na oba rodzaje grafów; jeśli H30-B2 niespełniona, artykuł nie zaleca kontekstu
  w żadnym miejscu poza opisem grafu studyjnego.
- C: jeśli H30-C2 lub C3 spełniona, artykuł pisze, że przewaga odpowiedniej linii bazowej nie przetrwała naśladowania;
  jeśli niespełniona, pisze, że przetrwała. Streszczenie i tabela zaleceń zmieniają się zgodnie z wynikiem.
- Jeśli któraś hipoteza jest nierozstrzygalna (np. za mało okien w B), piszemy to i nie zastępujemy jej inną.
- Limit 12 stron: nowe wyniki wchodzą kosztem rysunku organizacji i tabeli przenoszenia na nowe firmy.
- Paczka Zenodo: nowa wersja po przebiegach (publikuje autor).

## Reguła zakończenia

Po R30 nie planujemy kolejnych przebiegów przed wysłaniem. Artykuł zostaje zrecenzowany raz i wysłany albo świadomie
wstrzymany decyzją autora.

## Koszt

Niezmierzony. Blok A i C3 rozszerzają istniejące harnessy. Blok B i ataki C1–C2 to nowy kod, największe ryzyko
błędu; przed przebiegami potrzebny jest test, że przy tych samych ziarnach i bez zmian generator odtwarza ataki R24,
oraz osobny przegląd kodu.

## Uściślenia przed kodem

Przy czytaniu harnessów wyszły miejsca, których projekt nie rozstrzygał:

1. **Blok B, kolejność przyczynowa.** „Generator z R24” oznacza generator R24 **z poprawką z R28** (nosiciel wysyła
   dopiero po otrzymaniu). Bez niej byłby to znany błąd; wszystkie obecne wiersze skryte artykułu mają tę poprawkę.
2. **Blok B, początki kampanii** ogranicza się maską rozkładu czasu przekazywaną do niezmienionego generatora.
   Wysyłki wychodzące poza tydzień są pomijane. Okno musi kończyć się co najmniej 43 kubełki przed końcem korpusu
   (warunek generatora).
3. **Blok B, „adaptacyjny”** to wariant ograniczony do 7 dni (`adaptive_bounded`), bo bez ograniczenia większość
   wysyłek wypada poza tydzień.
4. **Blok B, strumienie.** Trening i praca to osobne strumienie: wiadomości legalne plus ataki tylko z jednego tygodnia.
   Tydzień kalibracji nie zawiera ataku.
5. **C3:** przesunięcie zachowuje regułę jednej wysyłki nosiciela na kubełek.
6. **H30-C1 i C2:** „lepsza wolumetria” to ta z wyższym średnim AUC w danej komórce. **H30-C3** porównuje cechy 1-hop
   ze zwykłą wolumetrią, jak w tabeli artykułu.
7. **C2:** dwa losowe późniejsze kubełki aktywności nosiciela; w każdym liczba wysyłek losowana z jego wcześniejszych
   liczb na kubełek (najwyżej 10), odbiorcy bez zwracania, proporcjonalnie do wcześniejszych liczb wiadomości.

## Zmiany po przeglądzie kodu (przed przebiegami; widziane tylko próby na ziarnie 99)

8. **Blok B, trening bez ataku.** W części okien tydzień treningowy nie ma żadnego ataku (np. Enron, wariant
   adaptacyjny: 6 z 40). Taki przebieg nie ma wyniku i nie wchodzi do średnich; raportujemy liczbę przebiegów.
   Komórka z mniej niż 30 z 40 przebiegów jest nierozstrzygnięta.
9. **C3, ziarna 1300–1319** zamiast 300–319, bo te były użyte jako symulacje treningowe w R26 i R27.
10. **H30-B3** dotyczy progu kroczącego, jak pozostałe hipotezy bloku B.
11. **C1–C3:** hipoteza jest rozstrzygnięta tylko przy wyniku ze wszystkich 20 ziaren.
12. **C3, interpretacja.** Atakujący jest w rytmie zawsze, a ruch legalny w ok. 85%, więc bit rytmu nie znika, tylko
    zmienia kierunek. Zapisujemy udział w rytmie dla obu klas i liczbę porzuconych wysyłek; wniosek o C3 ma to mówić.
13. **Blok B:** okno zaczyna się najwcześniej w drugim tygodniu korpusu.
