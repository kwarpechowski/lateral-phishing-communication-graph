# Q1: ile zmieniają kopie wiadomości w Enronie (2027-01-01, reguła zapisana przed pomiarem)
Jeden parser (`exp_r27_parse.one`), dwa strumienie: surowy (każdy plik) i bez kopii (klucz nadawca, sekunda, temat, treść).
Daty 1999–2002; konta nadawców z ≥ 20 wiadomościami w strumieniu bez kopii, te same w obu. Podział chronologiczny 80/20 po czasie.
Zadania: (a) ranking odbiorców dla nadawcy (MRR) trzema regułami: częstość pary, świeżość pary, popularność odbiorcy;
(b) wykrywanie wstrzykniętych krawędzi (losowy odbiorca, 1% testu, 10 ziaren) po liczbie wcześniejszych wiadomości w parze (AUC).
Historia = zdarzenia o czasie ściśle wcześniejszym (główne) albo wcześniejsze w strumieniu (dodatkowe).
**Reguła odrzucenia:** odpuszczamy, jeśli w głównym wariancie wszystkie zmiany są poniżej 0,02 i ranking reguł się nie odwraca.

## Wynik (2027-01-01): nie odrzucamy
Zdarzenia: surowe 2 737 426, bez kopii 957 478. Surowe → bez kopii, historia ściśle wcześniejsza: MRR częstość 0,111 → 0,169,
świeżość 0,100 → 0,156, popularność 0,010 → 0,019; AUC wstrzykniętych 0,894 → 0,933. Wariant w kolejności strumienia: AUC
0,965 → 0,933 (znak się odwraca). Kolejność trzech reguł się nie zmienia. Uwaga: zbiór testowy też się zmienia (kopie ważą
w nim wielokrotnie). Brakuje drugiej bramki: 3–5 opublikowanych prac, które naprawdę trzymają kopie.

## Przesiew pozostałych pomysłów (agenci, częściowo same streszczenia)
Obrony RAG przed zatruciem a prawda z jednym źródłem (czyste pytania, 1/2/3+ źródeł): częściowo zajęte, luka najwyraźniejsza.
Ekspozycja w czasie zamiast stanu końcowego: wolne tylko, jeśli rankingi obron się odwracają. Proweniencja zapisu: wymaga
prawdziwych historii edycji. Sędzia z innej rodziny: odpada. Próg po rekalibracji i wyciek przez kampanie: zajęte.
