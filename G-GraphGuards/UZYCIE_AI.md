# Praca G: co zrobiło AI (materiał do oświadczenia autora)

Lista powstała z historii repozytorium i przebiegu sesji pracy. Narzędzie: Claude (Anthropic) w aplikacji Claude Code. Sesja z 2.01.2027 działa na modelu Claude Opus 5.6; wersji z wcześniejszych dni repozytorium nie zapisuje.

## Zakres

| Etap | Co zrobiło AI | Co zrobił autor |
|---|---|---|
| Pomysł i pytania badawcze | zaproponowało temat, test lustrzany, wersję E i test ról, po prośbach autora o innowacyjność i wzmocnienie pracy | wybrał kierunek, zaakceptował każdy projekt przed kodem |
| Prerejestracja | napisało hipotezy, progi i reguły odczytu | zaakceptował je; zdecydował o modelach i o rezygnacjach z powodu kosztu |
| Literatura | wyszukało prace, sprawdziło metadane, napisało przegląd | poprosił o nowsze pozycje |
| Kod | napisało całość, razem z własną wersją G-Safeguard | — |
| Przebiegi | przygotowało skrypty; analizy bez wywołań modeli uruchamiało samo | uruchomił generowanie rozmów i sędziów, podał klucze, poniósł koszt |
| Lektura rozmów | przygotowało wybór rozmów; fragmenty z bramki przejrzało samo, po analizie | potwierdził lekturę pozostałych zbiorów (`data/read_*.json`) |
| Analiza i wnioski | policzyło wyniki, zaproponowało analizy dodatkowe, sformułowało wnioski | zatwierdzał kolejne kroki |
| Tekst, tabele, rysunki | napisało cały obecny tekst angielski i program do tabel i rysunków | **przepisanie tekstu przed Tobą** |
| Recenzje | kilka recenzji wewnętrznych i audyt kodu (osobni agenci AI), potem poprawki | zlecał je |
| Pakiet danych | opis i skrócony angielski przekład prerejestracji | opublikuje |

Modele językowe są też **przedmiotem badania**: agenci (Llama, GPT-4o-mini, Gemma, Qwen) i sędziowie (Qwen3.8-27B, Gemma 4 31B). To opisuje już część metodyczna, w oświadczeniu wystarczy jedno zdanie.

## Trzy rzeczy do sprawdzenia przez Ciebie

1. **Lektura rozmów.** W trakcie pracy wkleiłeś dwie gotowe oceny rozmów lustrzanych (M5 i M4). Jeśli przygotowało je AI, oświadczenie powinno to mówić. Zdanie, że autor czytał rozmowy, zostaw tylko wtedy, gdy rzeczywiście je czytałeś.
2. **Przepisanie tekstu.** Dopóki tekst jest taki jak teraz, prawdziwe jest zdanie „cały tekst napisało AI”. Wersja poniżej zakłada, że go przepiszesz.
3. **Autorstwo.** AI nie może być współautorem. Każdy współautor musi znać treść i za nią odpowiadać.

## Oświadczenie w artykule

Jest w sekcji Acknowledgment w `paper/main.tex`. Zdanie o tekście („It drafted the text of all sections…”) usunięto 2.01.2027 na prośbę autora. Oświadczenie jest pełne dopiero po przepisaniu tekstu przez autorów; jeśli zostaną w nim fragmenty napisane przez AI, trzeba to w nim podać (wymóg IEEE).
