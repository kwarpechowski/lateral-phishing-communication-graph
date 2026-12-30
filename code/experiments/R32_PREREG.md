# R32 — prerejestracja (przed kodem): powtórzenie głównego zalecenia

Data: 30.12.2026. Status: **zaakceptowane przez autora** (30.12.2026, przed kodem).

## Zmiana reguły zakończenia

R31_PREREG.md zapisał, że R31 jest ostatnią rundą. **Autor zmienia tę regułę** dla jednego celu: sprawdzenia, czy
wniosek, który artykuł już stawia, powtarza się na nowych losowaniach. R32 nie szuka nowych wyników, nie dodaje
detektorów, ataków ani cech. Wynik trafia do artykułu niezależnie od kierunku.

## Po co

Zalecenie artykułu (wolumetria okienkowa z progiem kroczącym trzyma budżet i przy regularnym tempie wykrywa więcej
kampanii skrytych niż inne) stoi na **jednym losowaniu** (R31, blok A). Kontekst przeszedł bramkę 3 w R30 i nie
przeszedł w R31 na Enronie, więc jedno losowanie nie wystarcza.

## Co liczymy

- Protokół bloku A z R31 na grafach realnych, bez żadnych zmian: Enron (bez kopii) i Eu-core; reżimy blast, skryty det,
  skryty emp, adaptacyjny do 7 dni; 40 przebiegów na komórkę.
- **5 nowych losowań** d = 1…5. W losowaniu d ziarna okna, ataków i kolejności to 100000 + 10000·d + {0, 1000, 2000,
  3000, 4000} + numer przebiegu. Żadne z nich nie było wcześniej użyte.
- Detektory: wolumetria okienkowa, wolumetria, cechy 1-hop, kontekst. Próg kroczący (główny) i stały (opisowo).

Łącznie 2 grafy × 4 reżimy × 5 losowań × 40 przebiegów.

**Czego to nie mierzy.** Okna tygodni pochodzą z tej samej puli co w R30 i R31 (27–31 różnych okien na graf), więc
losowania są niezależne co do doboru okien, ataków i kolejności, ale nie co do ruchu w korpusie.

## Hipotezy

Losowanie „trzyma budżet” na danym grafie, gdy średni odsetek fałszywych alarmów we wszystkich czterech reżimach mieści
się w 0,5–2 na 1000 (próg kroczący; kryterium bez zmian).

- **H32-1:** wolumetria okienkowa trzyma budżet we wszystkich 5 losowaniach na obu grafach (10 z 10).
- **H32-2:** w każdym losowaniu i na obu grafach udział kampanii skrytych det wykrytych przez wolumetrię okienkową jest
  o co najmniej 0,10 wyższy niż u najlepszego z pozostałych trzech detektorów.

Obok, bez hipotez: w ilu losowaniach z 10 budżet trzymają pozostałe detektory; średnie i przedziały z 200 przebiegów
łącznie; odsetek pojedynczych przebiegów w paśmie.

## Skutek dla tekstu, ustalony z góry

Wynik H32-1, liczba losowań trzymających budżet z 10:

- **10:** artykuł pisze „we wszystkich losowaniach” i podaje zakres.
- **8 lub 9:** pisze „w większości losowań”, podaje liczbę i reżimy, które wypadły; zalecenie zostaje z tym
  zastrzeżeniem.
- **7 lub mniej:** zalecenie wolumetrii okienkowej jako detektora trzymającego budżet zostaje **wycofane** ze
  streszczenia, tabeli zaleceń i wniosków.

Jeśli H32-2 niespełniona, liczby o wykrywaniu kampanii skrytych zastępują zakresy z wszystkich losowań, a słowa „wykrywa
więcej” zostają tylko tam, gdzie zachodzi to w każdym losowaniu.

## Zasady

Kod commitowany przed przebiegami, `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`, hiperparametry bez
zmian, bootstrap 5000 po przebiegach. Przed startem test zgodności: funkcja użyta w R32 z ziarnami R31 daje wiersze
R31. Przebiegi bez ataku w treningu nie wchodzą do średnich; komórka z mniej niż 30 z 40 przebiegów jest
nierozstrzygnięta, a losowanie z taką komórką nie liczy się jako trzymające budżet.

## Koszt

Niezmierzony. Nowy kod to tylko wywołanie istniejącej funkcji z innymi ziarnami i podsumowanie.
