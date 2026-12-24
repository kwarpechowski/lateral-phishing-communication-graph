# R29 — prerejestracja (przed kodem)

Data: 24.12.2026. Status: **zaakceptowane przez autora** (24.12.2026, przed kodem).

## Po co

Recenzja artykułu A w wersji po R28 wskazała trzy braki, które wymagają obliczeń:

1. w harmonogramie emp na grafie studyjnym pierwsza wysyłka może wyprzedzić w kubełku wiadomość, która zakaziła
   nadawcę;
2. nie ma porównania z wariantem bez statystyk kaskadowych (sam 1-hop), więc nie widać, co kontekst wnosi;
3. niedotrzymanie budżetu alarmów może wynikać z liczników rosnących od początku strumienia.

Projekt powstał po obejrzeniu wyników R28, dlatego wszystkie bloki używają **nowych ziaren**.

## Zasady wspólne

Jak w R28: kod commitowany przed przebiegami, `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`,
hiperparametry bez zmian, bootstrap 5000 po ziarnach, 95% CI, ziarno 99 tylko do próby kodu. Tło grafu studyjnego:
60 legalnych wiadomości na kubełek. Po zobaczeniu wyników nie zmieniamy cech, okna, progu ani listy detektorów.

## Blok A — kolejność przyczynowa i wkład kontekstu (graf studyjny)

- Harmonogram det bez zmian. Harmonogram emp zastępuje **emp2** (istniejący generator): wszystkie odstępy, także
  pierwszy, z własnych odstępów nosiciela z dwóch tygodni historii, co najmniej 1; wysyłki poza tydzień pomijane.
- K = 1, 2, 3, 5, bez limitu; ziarna 200–219; podział `joint` (`victim` opisowo).
- Detektory: 1-hop, 1-hop + świeżość, pełny kontekst, wolumetria, wolumetria okienkowa, temporalny GNN, kontrola
  numeru kubełka.
- Opóźnienie (det, d = 1, 3; K = 2, 3; W = 2): te same trzy warianty kontekstu, przyrost ponad numer kubełka.

Hipotezy (poziom 60, `joint`):

- **H29-A1:** pełny kontekst ma wyższe AUC niż sam 1-hop przy K = 1, 2, 3, w obu harmonogramach (6 komórek,
  wszystkie dolne granice CI > 0).
- **H29-A2:** 1-hop + świeżość ma wyższe AUC niż sam 1-hop przy det, K = 2 i 3.
- **H29-A3:** 1-hop + świeżość ma wyższe AUC niż pełny kontekst przy det, K = 2.
- **H29-A4:** przy emp2 pełny kontekst ma wyższe AUC niż zwykła wolumetria przy K = 2 i 3.
- **H29-A5:** przy emp2 GNN ma wyższe AUC niż zwykła wolumetria przy każdym K.

## Blok C — który sposób ustawiania progu trzyma budżet (graf studyjny)

Cel: 1 fałszywy alarm na 1000 legalnych wiadomości. Model uczony na tygodniu ataku jednej symulacji, oceniany na
drugiej; 40 par (trening 900+i, test 800+i). Kaskada domyślna oraz skryta emp2, K = 1, 2, 3, bez limitu.

Układ 2 × 2:

- **Wejścia:** (kumulacyjne) jak w R28; (okienkowe) każdy licznik „od początku strumienia” zastąpiony licznikiem
  z ostatnich 28 kubełków: w wolumetrii liczba wcześniejszych wiadomości do tego odbiorcy i łączna liczba wysyłek;
  w GNN cztery liczniki wejściowe, standaryzowane średnią i odchyleniem **wyłącznie z tygodni historii**. Kontekst
  nie ma liczników kumulacyjnych i pozostaje bez zmian. Pamięć GNN pozostaje bez zmian (nie jest okienkowana).
- **Próg:** (stały) z legalnych wiadomości drugiego tygodnia historii; (kroczący) przeliczany co 4 kubełki z
  wyników wszystkich wiadomości z poprzednich 28 kubełków, **łącznie z atakiem**, bo operator nie ma etykiet.

Detektory: wolumetria, kontekst, GNN, średnia rang (percentyle względem okna kalibracji); kontrola numeru kubełka
tylko opisowo. Raportujemy odsetek wykrytych kampanii i zrealizowany odsetek fałszywych alarmów.

Hipotezy („trzyma budżet” = średni zrealizowany FPR między 0,5 a 2 na 1000 we wszystkich pięciu reżimach):

- **H29-C1:** przy wejściach okienkowych i progu stałym wolumetria trzyma budżet.
- **H29-C2:** przy wejściach okienkowych i progu stałym GNN trzyma budżet.
- **H29-C3:** przy wejściach okienkowych i progu kroczącym wszystkie cztery detektory trzymają budżet.
- **H29-C4:** wśród kombinacji trzymających budżet przynajmniej jedna wykrywa ponad połowę kampanii domyślnych
  (dolna granica CI > 0,5).
- **H29-C5:** wśród kombinacji trzymających budżet żadna nie wykrywa więcej niż 20% kampanii przy K ≤ 3
  (górne granice CI ≤ 0,20).

Jeśli żadna kombinacja nie trzyma budżetu, H29-C4 uznajemy za niespełnioną, a H29-C5 za nierozstrzygniętą.

## Skutek dla tekstu

- Tabele III i IV przechodzą na wyniki bloku A (z kolumnami 1-hop i 1-hop + świeżość), tabela VI na blok C.
- H29-A1 niespełniona: artykuł nie twierdzi, że statystyki kaskadowe coś wnoszą w komórkach, w których nie wnoszą;
  przy ogólnej porażce zalecenie brzmi „cechy 1-hop i liczniki”.
- H29-A4 lub A5 niespełniona: odpowiednie zdanie o przewadze na grafie studyjnym zostaje zawężone albo usunięte.
- Blok C: artykuł zaleca wyłącznie kombinację, która trzyma budżet; jeśli żadna, pisze to wprost.
- Rozprawa i paczka: te same zmiany po naniesieniu na artykuł.
- Na grafach realnych nic nie liczymy od nowa; kolumna 1-hop pochodzi z istniejących plików R28 (opisowo).

## Reguła zakończenia

Po R29 nie planujemy kolejnych przebiegów przed wysłaniem. Niezależnie od wyników artykuł zostaje przeformułowany
(procedura testu przed wdrożeniem), zrecenzowany raz i wysłany albo świadomie wstrzymany decyzją autora.
Rozdzielenie przyczyn różnicy rankingu między testbedami zostaje opisane jako ograniczenie.

## Koszt

R28 (kod, przebiegi i analiza) zajął około 2 godzin; R29 ma podobny rozmiar.
