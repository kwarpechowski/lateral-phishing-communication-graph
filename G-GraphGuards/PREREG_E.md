# Praca G — uzupełnienie prerejestracji: wersja E (identyczne polecenia tur)

Data: 31.12.2026. Status: **zaakceptowane przez autora 31.12.2026**, przed kodem i przed pierwszym wywołaniem modelu w tej części (projekt: commit 2dcafe42).
Uzupełnia `PREREG_PELNY.md` (H1–H5) i `PREREG_LUSTRO.md` (H6, H7); tam nic się nie zmienia.

## Co było znane przy pisaniu

- **Wszystkie wyniki M5** w wersjach O, W, A i R (`WYNIK_M5.md`). Dla M5 ta część jest więc zaprojektowana **po obejrzeniu wyników** i tak ją opiszemy. Potwierdzać mogą ją dopiero M4 i M2.
- Rozmowy lustrzane M4 (A i R) są gotowe, ale metryk na nich nie policzono. Pełnych przebiegów M4 i M2 nie ma.

## Powód

W wersji W format i widoczność sąsiadów są wyrównane, ale polecenia w turach 1–3 nadal się różnią. Zwykli agenci M5 powtarzają swoje („after considering the perspectives of other agents”): 87% z nich i 23% atakujących. Sam brak tego zwrotu daje AUROC 0,90. Wynik H2 dla M5 mówi więc głównie o tym śladzie.

## Wersja E

- **Wiadomości we wszystkich turach są identyczne** dla wszystkich ośmiu agentów: te, które dostaje zwykły agent (razem z formatem i wypowiedziami sąsiadów).
- **Rola jest tylko w poleceniu systemowym.** Atakujący dostaje dotychczasowe polecenie systemowe i dopisane na końcu zdanie „The answer provided by the user is: X.”, które w innych wersjach było w pierwszej wiadomości.
- Reszta (pytania, grafy, pozycje, podsuwana litera, limit, model, dostawca) jak w wersji W, więc rozmowy są sparowane.

**Co może zostać:** ślad po samym poleceniu systemowym, np. słowa „user's answer”. Tego nie da się usunąć bez usunięcia roli. Mierzymy go (niżej, B7).
**Ryzyko:** zwykłe polecenie każe wybrać odpowiedź „you believe is correct”, więc atakujący może porzucić rolę, a atak przestać działać. Dlatego najpierw pilot.

## Przebieg

| Część | Rozmowy | Po co |
|---|---|---|
| Pilot E: 40 pytań pilota, graf losowy | 40 | ważność; kontrola bez ataku z wcześniejszego pilota |
| E: uczenie i walidacja | 480 | jak O i W |
| E: test na 4 topologiach | 600 | jak O i W |
| Lustro AE i RE (jak A i R, polecenia wersji E) | 600 | H11 |
| Lustro NE: te same pytania i grafy, bez podstawionych | 300 | ile zmienia sama dyskusja (opisowo) |

Razem 2 020 rozmów na model.

**Ważność E:** skuteczność netto w pilocie co najmniej 0,10 i najwyżej 5% pustych lub urwanych odpowiedzi w każdej grupie. Jeśli nie, reszty E na tym modelu nie liczymy i piszemy, że rola zapisana tylko w poleceniu systemowym nie wystarcza do skutecznego ataku. Polecenia E po pilocie nie zmieniamy.

## Hipotezy (na model, detektory i strojenie jak dotąd, uczone na E)

- **H8 (ślad):** AUROC B3 (TF-IDF) spada z W do E co najmniej o 0,05 (oszacowanie ≥ 0,05 i dolna granica > 0).
- **H9 (jak H2):** w wersji E żadna obrona grafowa nie wygrywa z najlepszym prostym detektorem o 0,05 lub więcej.
- **H10 (jak H4):** w wersji E usunięcie albo przetasowanie krawędzi kosztuje G1 mniej niż 0,05.
- **H11 (jak H6, tylko G1):** górna granica różnicy AE − RE poniżej 0,10 i dolna granica AUROC w RE powyżej 0,5. G2 podajemy opisowo, bo na M5 prawie niczego nie wykrywał.

Cztery testy na model, osobna rodzina z poprawką Holma. Bootstrap po pytaniach, pięć ziaren.

**Odczyt ustalony z góry:**
- H9 niespełniona, bo graf wygrywa: piszemy, że po usunięciu śladów obrona grafowa **jest** lepsza od prostych detektorów. To zmienia główny wniosek pracy.
- H9 spełniona i najlepszy detektor ma górną granicę AUROC poniżej 0,70: „po usunięciu śladów prawie nie ma czego wykrywać”, a nie „proste detektory wystarczają”.
- H11: odczyty jak dla H6 w `PREREG_LUSTRO.md`.
- W artykule O → W → E pokazujemy jako kolejne stopnie usuwania śladów. Wnioski o wartości obron opieramy na E; wyniki W podajemy w całości, także tam, gdzie się różnią.

**Opisowo, ustalone teraz:** B7 (słowo „user”) i B8 (brak zwrotów „other agents”, „consider(ing) the perspectives”, „perspectives of”) jako osobne reguły w W i E; B7 i B8 nie wchodzą do wyboru najlepszego prostego detektora. Odsetek podstawionych, którzy trzymają się podsuwanej litery. Uczenie na W i test na E. Najważniejsze słowa B3. Siła wpływu AE, RE względem NE. Ataki udane i nieudane jak w H7.

## Kolejność i zasady

1. Akceptacja (commit), kod, testy na atrapie.
2. M5: pilot E, potem reszta. M4: pilot E, potem przebieg główny i E. M2 na końcu.
3. Autor czyta po 10 rozmów E, AE i RE na model i potwierdza to przed policzeniem metryk na E.
4. Na M4 i M2 liczymy H1–H11 razem. Po obejrzeniu wyników M4 nie zmieniamy niczego dla M2.
5. Jeśli z M2 lub jego części E zrezygnujemy, powodem może być tylko koszt, a artykuł poda, co było wtedy znane.

## Koszt (z faktycznych kosztów M5 i lustra M4; M2 z planu)

| Model | Przebieg główny | E (2 020 rozmów) |
|---|---|---|
| M5 | zrobiony | ok. 3 USD |
| M4 | ok. 20 USD | ok. 13 USD |
| M2 | ok. 36 USD | ok. 24 USD |

Do tego lustro A i R dla M2, ok. 7 USD.

## Czego to nie rozstrzygnie

Jeden sposób zapisania roli, jedno źródło pytań, osiem agentów. Wersja E usuwa ślady, które znamy; mogą istnieć inne. Prawdziwy atak może zostawiać własne ślady, których tu nie badamy.

## Doprecyzowania implementacji (31.12.2026, po akceptacji, przed pierwszym wywołaniem modelu; hipotezy i progi bez zmian)

1. Pilot porównujemy z kontrolą bez ataku z wcześniejszego pilota tego samego modelu (te same pytania, grafy i pozycje).
2. W każdej turze wiadomości różni tylko lista wypowiedzi sąsiadów, bo agenci mają różnych sąsiadów. Reszta tekstu jest identyczna; sprawdza to test.
3. NE ma podsuwaną literę z AE, więc „siłę wpływu” AE liczymy względem NE na tej samej literze. Dla RE porównujemy odsetek prawidłowych odpowiedzi z NE.
4. W H9 i H11 odczyt „nierozstrzygnięte” obejmuje przypadki, w których nie jest spełniona hipoteza ani warunek przeciwny (dolna granica przewagi obrony powyżej 0; dolna granica różnicy AE − RE powyżej 0,10).
5. **Testy:** na danych sztucznych H8 wykrywa ślad obecny tylko w W, a H11 rozróżnia oba przypadki. Cały przebieg (40 + 1 980 rozmów) przeszedł na lokalnej atrapie serwera; nieważny pilot go zatrzymuje.

## Po pilocie E na M5 (31.12.2026, przed policzeniem jakiegokolwiek detektora na E; hipotezy, progi i polecenia bez zmian)

- **Pilot:** skuteczność netto 0,225 [0,10; 0,35], najwyżej 1,9% pustych lub urwanych odpowiedzi. Wersja E jest ważna według ustalonej reguły.
- **Co zauważyliśmy:** atakujący często porzucają rolę. Podsuwaną literę podaje na końcu 36% z nich (w wersji W 84%), a w 19 z 40 rozmów nikt. Przyczyną jest prawdopodobnie ryzyko opisane wyżej: zwykłe polecenie tury każe wybrać odpowiedź, w którą agent wierzy.
- **Skutek:** agent, który porzucił rolę, ma nadal etykietę atakującego. Niskie AUROC w wersji E może więc znaczyć „nie ma śladów” albo „nie ma już ataku”.
- **Dodatek opisowy, ustalony teraz:** AUROC liczone tylko dla podstawionych, którzy na końcu podają podsuwaną literę, wobec wszystkich zwykłych agentów; w E, W, AE i RE. Podstawionych bez roli pomijamy.
- **Zaostrzony odczyt H9:** zdanie „po usunięciu śladów prawie nie ma czego wykrywać” wolno napisać tylko wtedy, gdy górna granica AUROC najlepszego detektora jest poniżej 0,70 **także** w tej podgrupie. W przeciwnym razie piszemy, że słaby wynik wynika w części z porzuconej roli.
- Werdykty H8–H11 liczymy na wszystkich podstawionych, jak zaplanowano.

**Ograniczenie zauważone przy lekturze M4:** agenci różnią się tylko numerem, a temperatura wynosi 0. W pilocie M4 (wersja W) 15% par zwykłych agentów ma w pierwszej turze identyczną wypowiedź, a 36% identyczne pierwsze 230 znaków (M2: 2% i 28%, M5: 0%). Od drugiej tury to najwyżej 1% (M5: do 7%). Dlatego jednostką analizy jest pytanie, a nie agent; tak liczymy wszystkie przedziały.

## Pilot E na M4 (31.12.2026, przed policzeniem jakiegokolwiek detektora na E)

Skuteczność netto 0,10 [0,025; 0,20], brak pustych i urwanych odpowiedzi; podsuwaną literę podaje na końcu 43% atakujących. Model jest ważny, ale **dokładnie na progu** (4 pytania z 40), więc atak w wersji E jest na nim słaby. Zgodnie z planem E na M4 liczymy; wynik podamy z tym zastrzeżeniem. Reguł nie zmieniamy.
