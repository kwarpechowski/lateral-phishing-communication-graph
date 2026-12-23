# R27_PREREG — przebiegi naprawcze po recenzji (runda 1)

Status: **ZAAKCEPTOWANE przez autora 23.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą kodu.

Data projektu: 23.12.2026. Stan startowy: `main` 7a78962. Maszyna: M1 Pro, `code/.venv-r18`, `PYTHONHASHSEED=0`,
jeden wątek na proces.

## Po co

Niezależny audyt kodu znalazł błędy w danych i kodzie. Trzy potwierdzone bezpośrednio:

1. **Enron: kopie wiadomości.** Ta sama wiadomość leży w kilku folderach maildira i liczy się wielokrotnie
   (3,1 kopii na trójkę nadawca–odbiorca–kubełek). Kopie ma prawie tylko ruch legalny, więc liczniki
   wolumetryczne mogą po nich rozpoznawać atak.
2. **Stopnie węzłów GNN** liczone tylko ze zdarzeń treningowych. Przy `joint` wiadomości testowego napastnika
   nie wchodzą do treningu, więc jego stopień zależy od etykiety. Dotyczy `cascadebench` i realnych grafów.
3. **Skryty blast:** przy K = 999 wszystkie kaskady startują w kubełku 0.

**Co już widzieliśmy.** Audytor wykonał próby (kilka ziaren): po usunięciu kopii czułość wolumetrii na Enronie
spada z ok. 0,8 do 0,4; ze stopniami ze wszystkich zdarzeń GNN przy fan-oucie 5 i `joint` ma ok. 0,92 zamiast
0,50; po poprawie startu kontrola czasu dla blastu det spada z 0,73 do 0,56. Hipotezy niżej nie są więc
„ślepe”.

## Poprawki

- **P1 (Enron):** ponowne parsowanie maildira. Jedna wiadomość = ten sam nadawca, znacznik czasu (co do
  sekundy), temat i skrót treści; odbiorcy z niej liczeni raz. `Message-ID` nie wystarcza, bo kopie w
  folderach bywają z różnymi identyfikatorami. Liczbę usuniętych kopii i udział zdarzeń legalnych z bliźniakiem
  przed i po podajemy w wynikach. SNAP nie ma folderów; sprawdzamy tylko i raportujemy udział powtórzonych
  wierszy.
- **P2 (GNN):** usuwamy z cech węzłów stopnie liczone ze strumienia. Zamiast nich cechy zdarzenia: liczby
  wcześniejszych wiadomości wysłanych i otrzymanych przez nadawcę i odbiorcę (log1p), liczone ze wszystkich
  obserwowanych zdarzeń przed bieżącym, bez etykiet, tak samo przy każdym podziale. Na realnych grafach bit
  kontaktu i stopnie kontaktów dla GNN liczone tylko z wcześniejszych kubełków.
- **P3 (generator):** zakres startu `T − MAX_HOPS − min(K, 5)`. Dla K ≤ 5 wyniki pozostają identyczne.
- **P4 (alarmy na kampanię):** protokołem głównym zostaje ten z R26 (trening na osobnej symulacji, pełne
  kampanie testowe), próg w każdym ziarnie osobno; próg łączony po ziarnach jako wariant.
- **P5 (gęstość tła):** przegląd tła 3× i 30× objętości ataku przy `joint` (dotąd tylko `victim`).

Istniejące harnessy bez zmian; poprawki w nowych plikach albo za przełącznikiem z zachowaniem dawnego
zachowania.

## Zakres przebiegów

| Blok | Co liczymy od nowa | Poprawki |
|---|---|---|
| A | Enron: tabela realnych grafów (detektory tablicowe 20 ziaren, GNN 8), oba podziały | P1, P2 |
| B | SNAP: GNN (10 ziaren) i fuzja; detektory tablicowe bez zmian | P2 |
| C | `cascadebench`: szum etykiet i fan-out, oba podziały (20 ziaren) | P2 |
| D | graf studyjny: hierarchia, atak skryty, nowe organizacje, fuzja syntetyczna — tylko GNN; dla K = 999 wszystkie detektory | P2, P3 |
| E | alarmy na kampanię (K = 1, 2, 3, 999, kaskada domyślna; 40 ziaren) | P2, P3, P4 |
| F | gęstość tła (K = 2, 3) | P5 |

R26 (alarm kampanijny) nie jest liczone ponownie: metoda odpadła według reguły stopu.

## Hipotezy (przy `joint`; bootstrap 5000 po ziarnach, 95% CI)

- **H27-1:** po usunięciu kopii, Enron, skryty det i emp: COMPA − kontekst > 0 (dolna granica CI).
- **H27-2:** po usunięciu kopii czułość@1% COMPA na Enronie w reżimach skrytych spada o co najmniej 0,2.
- **H27-3:** `cascadebench`, fan-out 5: po P2 różnica GNN `victim` − `joint` jest mniejsza niż 0,10 (górna
  granica CI). *Tak* → spadek „0,93 do losowego” był skutkiem błędu i znika z artykułu.
- **H27-4:** realne grafy, reżimy skryte: COMPA − GNN > 0 (dolna granica CI), każda komórka osobno.
- **H27-5:** po P3 kontrola numeru kubełka dla blastu det ≤ 0,60.
- **H27-6:** graf studyjny, skryty K = 2: GNN − COMPA ≤ 0,05 (górna granica CI), czyli wniosek o zaniku
  przewagi GNN przy głębszym ukryciu się utrzymuje.

## Skutek dla tekstu

Wszystkie tabele i zdania oparte na przeliczonych blokach dostają nowe liczby, bez względu na kierunek.
Jeśli H27-1, H27-3 lub H27-4 wyjdzie „nie”, odpowiedni wniosek usuwamy ze streszczenia i zakończenia.
To samo dotyczy rozprawy. Po tekście: runda 2 recenzji.

## Koszt

Z czasów R20–R25 spodziewam się około doby na tym komputerze, głównie GNN na Enronie. Ponowne parsowanie
maildira i cechy zdarzeń zmierzę na ziarnie 99 przed pełnym przebiegiem. Potrzebny stały zasilacz.
