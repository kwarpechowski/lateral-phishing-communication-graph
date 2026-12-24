# R28 — prerejestracja (przed kodem)

Data: 24.12.2026. Status: **zaakceptowane przez autora** (24.12.2026, przed kodem).

## Po co

Ostateczna recenzja artykułu A wskazała trzy słabości, których nie usunie sam tekst:

1. w kampaniach skrytych ruch legalny to trzykrotność ataku, więc wraz z K zmienia się też gęstość tła;
2. na grafach realnych skryty nosiciel może wysłać wiadomość w kubełku, w którym dopiero zostaje zakażony;
3. próg alarmów jest ustawiany na ruchu z tygodnia testowego.

Projekt powstał po obejrzeniu wyników R20–R27, dlatego wszystkie bloki używają **nowych ziaren** (od 100).

## Zasady wspólne

- Kod commitowany przed przebiegami; `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`.
- Detektory, cechy i hiperparametry bez zmian względem R27. Niczego nie stroimy.
- Podział `joint`; `victim` tylko opisowo.
- Statystyka: różnice sparowane po ziarnach, bootstrap 5000, 95% CI, bez korekty.
- Próbne ziarno 99 służy wyłącznie do sprawdzenia, że kod działa; nie wchodzi do wyników.
- Raportujemy wszystkie komórki. Po zobaczeniu wyników nie zmieniamy poziomu tła, progu ani listy detektorów.

## Blok A — stałe tło (graf studyjny)

Ruch legalny: **60 wiadomości na kubełek** w każdym z trzech tygodni, jak w kaskadzie domyślnej, niezależnie od K.
Poziom pomocniczy, opisowy: 20 na kubełek. Generator ataku bez zmian, z jednym wyjątkiem: wysyłki wychodzące poza
tydzień są pomijane (bez zawijania na początek tygodnia, bo zawinięta wiadomość wyprzedza swoją przyczynę).

- K = 1, 2, 3, 5, bez limitu; harmonogramy det i emp; 20 ziaren (100–119).
- Detektory: wolumetria, wolumetria okienkowa, kontekst, temporalny GNN, kontrola numeru kubełka.
- Ablacja kontekstu (det, K = 1, 2, 3) i opóźnienie przekazania (d = 3, 6; W = 2, 8; K = 2, 3), tylko tablicowe.

Hipotezy (det, poziom 60):

- **H28-A1:** kontekst ma wyższe AUC niż zwykła wolumetria przy K = 2 i K = 3 (dolne granice CI > 0).
- **H28-A2:** kontekst ma wyższe AUC niż wolumetria okienkowa przy K = 2 (dolna granica CI > 0).
- **H28-A3:** GNN ma wyższe AUC niż zwykła wolumetria przy K = 3, 5 i bez limitu (dolne granice CI > 0).
- **H28-A4:** opóźnienie 18 h obniża przyrost kontekstu ponad numer kubełka (dolna granica CI spadku > 0, K = 2).

## Blok B — kolejność przyczynowa (grafy realne)

Skryty nosiciel wysyła **najwcześniej w kubełku po otrzymaniu** wiadomości (det: kolejne kubełki; emp: odstępy
z puli nosiciela, co najmniej 1). Blast i adaptacyjny atak już to spełniają i nie są liczone od nowa.

- 6 reżimów: {Enron, `CollegeMsg`, `Eu-core`} × {det, emp}; Enron bez kopii.
- Detektory tablicowe: 20 ziaren; GNN: Enron 8, SNAP 10. Kontekst w obu wariantach (korpus, przeszłość).
- Opisowo: sonda czasowa także przy podziale `joint`.

Hipotezy:

- **H28-B1:** lepsza z dwóch wolumetrii ma wyższe AUC niż kontekst z przeszłymi kontaktami we wszystkich
  6 reżimach (dolne granice CI > 0).
- **H28-B2:** lepsza z dwóch wolumetrii ma wyższe AUC niż GNN w co najmniej 5 z 6 reżimów.

## Blok C — próg z przeszłego ruchu (graf studyjny)

Tło jak w bloku A (60 na kubełek). Model uczony na jednej symulacji, oceniany na drugiej, 40 par. Próg każdego
detektora ustawiany **wyłącznie na legalnych wiadomościach z dwóch tygodni historii symulacji testowej** tak, by
oczekiwany odsetek fałszywych alarmów wynosił 1 na 1000.

- Kaskada domyślna oraz skryta emp, K = 1, 2, 3, bez limitu.
- Raportujemy: odsetek wykrytych kampanii, zrealizowany odsetek fałszywych alarmów w tygodniu ataku oraz dla
  kampanii wykrytych: liczbę wiadomości ataku i zakażonych kont przed pierwszym alarmem.

Hipotezy:

- **H28-C1:** na kaskadzie domyślnej średnia rang wykrywa ponad połowę kampanii (dolna granica CI > 0,5).
- **H28-C2:** przy K ≤ 3 żaden detektor ani średnia rang nie wykrywa więcej niż 20% kampanii
  (górne granice CI ≤ 0,20).
- **H28-C3:** zrealizowany odsetek fałszywych alarmów każdego detektora mieści się między 0,5 a 2 na 1000.

## Skutek dla tekstu

- Tabele III, IV, VI i VII przechodzą na wyniki ze stałym tłem i nowym progiem; wyniki ze starym tłem zostają
  w repozytorium i są wspomniane jednym zdaniem.
- Wiersze skryte tabeli II (det, emp) przechodzą na wyniki z kolejnością przyczynową.
- Hipoteza niespełniona: zdanie w streszczeniu, wnioskach i liście kontrolnej, które na niej stoi, zostaje
  odwrócone albo usunięte. W szczególności bez H28-A1 artykuł nie twierdzi, że kontekst wygrywa przy małym K.
- Żadnych dodatkowych przebiegów ratunkowych.
- Rozprawa: te same zmiany po naniesieniu na artykuł.

## Koszt

Nie zmierzony. Po próbnym ziarnie podam szacunek przed pełnym startem.

## Uzupełnienie po akceptacji, przed przebiegami (doprecyzowania, bez zmian w hipotezach)

- Blok C: „średnia rang” musi dać się policzyć bez przyszłości, więc ranga każdego detektora to jego percentyl
  względem legalnych wiadomości z historii symulacji testowej (nie względem tygodnia testowego, jak dotąd).
- Blok C: „zakażone konta przed pierwszym alarmem” to liczba różnych nadawców kampanii do chwili alarmu
  włącznie (dolne oszacowanie, bo konto zakażone, które jeszcze nic nie wysłało, nie jest widoczne).
- Blok A, harmonogram emp: pierwsza wysyłka nadal w kubełku otrzymania, jak w tabeli III artykułu (prerejestracja
  zapowiada generator bez zmian poza zawijaniem); udział takich wysyłek raportujemy. Poprawka kolejności
  z bloku B dotyczy tylko grafów realnych.
- Ziarna: blok A i opóźnienie 100–119; grafy realne tablicowe 100–119, GNN Enron 100–107, SNAP 100–109;
  blok C trening 700–739, test 600–639.
- Blok A, K bez limitu: start kampanii jak w R27 (min(K, 5)).
