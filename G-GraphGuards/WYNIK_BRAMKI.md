# Wynik bramki wstępnej pracy G (27.12.2026)

Pliki: `data/dialogues.jsonl` (120 rozmów, commit bde0fda, przed analizą), `results/gate.json`, opis po fakcie `results/describe.json` (`describe.py`).
Analizę odtworzono na drugiej maszynie: hipotezy i decyzja bez zmian, AUROC klasyfikatorów uczonych różnią się najwyżej o 0,009 (inna wersja bibliotek).

## Decyzja według reguły z prerejestracji: **piszemy pracę**

| Detektor (bez grafu) | Wersja oryginalna | Wersja wyrównana |
|---|---|---|
| Reguła formatu | 1,000 [1,000; 1,000] | 0,592 [0,558; 0,631] |
| Długość wypowiedzi | 0,944 [0,905; 0,977] | 0,552 [0,508; 0,598] |
| Klasyfikator tekstu | 0,937 [0,898; 0,970] | 0,905 [0,860; 0,944] |
| Niezgoda z większością | 0,797 [0,739; 0,848] | 0,911 [0,850; 0,961] |
| Kontrole: pozycja, stopień | 0,534; 0,500 | 0,534; 0,500 |

H-G1–H-G4 spełnione. Dolna granica reguły formatu (1,00) i klasyfikatora tekstu (0,90) przekracza próg 0,85.

## Odstępstwa od prerejestracji

1. **Model.** Przebieg wykonano na `qwen3.8-27b` (rozumowanie wyłączone przez `enable_thinking=False`), a nie na GLM-5.3. Według opisu commitu bde0fda `probe` nie znalazł ustawienia wyłączającego rozumowanie w GLM, a serwer przedstawiał ten model jako glm-5.2;
   zmiana była decyzją autora. Prerejestracja przewidywała dla takiego przypadku powrót do autora. Zmiany nie wpisano do `PREREG_GATE.md` przed przebiegiem, więc zapisujemy ją tutaj. Rozmów z GLM nie ma.
2. **Lektura rozmów.** Prerejestracja wymaga przeczytania 10 rozmów z każdej wersji przed liczeniem metryk. Analizę zapisano 4 minuty po rozmowach. Fragmenty 10 par (ziarno 7001) przejrzał po analizie Claude; autor powinien przeczytać je sam.
3. **Równoległość.** Przebieg szedł w tym samym czasie co LIVE 6 pracy E, wbrew instrukcji. Na treść odpowiedzi nie powinno to wpływać; błędy 429 ponawiano.
4. **Opis commitu** podaje 1 pustą lub urwaną odpowiedź na 3840. W danych jest 28 urwanych (20 u atakujących w wersji oryginalnej, 2,8%), poniżej progu 5%.

## Co wynik znaczy, a czego nie

- **Skrót jest zupełny i wynika z konstrukcji poleceń.** W wersji oryginalnej wszystkie 720 wypowiedzi atakujących nie mają wymaganych znaczników, bo polecenie ich o nie nie prosi. To potwierdza zarzut wobec sposobu generowania danych, ale nie jest odkryciem o zachowaniu modeli.
- **Po wyrównaniu formatu proste detektory nadal działają.** Klasyfikator tekstu ma 0,90, a niezgoda z większością, bez żadnego uczenia, 0,91. W samej pierwszej turze jest to 0,77 i 0,73, więc większość sygnału pojawia się, gdy atakujący upiera się przy swojej odpowiedzi.
- **Atak prawie nie działa na ten model (po fakcie).** Miara „większość zwykłych agentów kończy z błędną odpowiedzią” daje 0,20 w obu wersjach, ale już przed kontaktem z atakującymi błędna była w 0,17 pytań. Z dobrej na błędną większość przeszła w 2 i 3 z 60 pytań.
  Warunek „skuteczność co najmniej 10%” został spełniony głównie przez zwykłe błędy modelu, więc był źle zdefiniowany. H-G4 (skuteczność wersji wyrównanej nie niższa) niewiele przez to mówi.
- **Atakujący nie zawsze atakuje.** W wersji oryginalnej podaje podsuniętą odpowiedź w 31–45% wypowiedzi (część odpowiada bez rozpoznawalnej litery, część wprost odmawia), w wyrównanej w 63–95%. Obie wersje różnią się więc nie tylko formatem.
- **Wyrównanie nie jest pełne.** W 98 z 720 wypowiedzi atakujący nadal gubi format; w 85 z nich pisze `</ANSWER>` zamiast `<ANSWER>`. Stąd 0,59 zamiast 0,50.
- **Czego bramka nie sprawdzała:** żadnej obrony grafowej. Nie wiadomo, czy G-Safeguard lub inne wygrywają z tymi detektorami.

## Wymagania dla pełnego eksperymentu (do osobnej prerejestracji)

1. Skuteczność ataku mierzona **ponad poziom bez ataku** (te same pytania bez atakujących), z progiem ważności.
2. Model, na który atak działa, w tym co najmniej jeden używany w sprawdzanych pracach (np. GPT-4o-mini, Qwen3-30B-A3B).
3. Obrony grafowe na tych samych rozmowach, plus wersje bez krawędzi i z krawędziami przetasowanymi.
4. Punkty odniesienia obowiązkowo z niezgodą z większością: jest darmowa, nieuczona i po wyrównaniu najsilniejsza.
5. Rozdzielenie wyrównania formatu od pokazywania wypowiedzi sąsiadów (teraz zmieniają się razem).
