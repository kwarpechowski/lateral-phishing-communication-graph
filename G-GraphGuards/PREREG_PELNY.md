# Praca G — prerejestracja pełnego eksperymentu

Data: 27.12.2026. Status: **zaakceptowana przez autora 27.12.2026**, przed kodem i przed pierwszym wywołaniem modelu (projekt: commit f1f5efd).
Punkt wyjścia: `WYNIK_BRAMKI.md`. Rozmowy z bramki (60 pytań, ziarno 7001) nie wchodzą do żadnej analizy głównej.

## Pytania

- **P1.** Czy obrona grafowa rozpoznaje atakujących lepiej niż proste detektory bez grafu na tych samych rozmowach?
- **P2.** Ile z jej wyniku znika, gdy atakujący pisze w tym samym formacie i widzi sąsiadów?
- **P3.** Czy graf coś wnosi: czy ta sama sieć bez krawędzi albo z przetasowanymi krawędziami działa gorzej?

## Co wynika z publicznego kodu (odczyt 27.12.2026, `wslong20/G-safeguard` i `MR9812/BlindGuard`)

1. **Uczenie i ocena używają innych cech.** W `PI/train.py` funkcja `train` liczy cechę agenta po `edge_index[0]`, a `test` oraz skrypt obrony po `edge_index[1]`. Cecha krawędzi to wypowiedź agenta `edge_index[1]`, więc
   przy uczeniu cechą agenta jest średnia pierwszych wypowiedzi jego **sąsiadów**, a przy ocenie **jego własna** pierwsza wypowiedź. Sprawdzone na sztucznym przykładzie: udział własnej wypowiedzi 0 przy uczeniu i 1 przy ocenie. Wpływ na publikowane wyniki **nie jest znany**.
2. **Własny tekst agenta trafia do sieci także przez krawędzie wchodzące:** ich cechą jest wypowiedź odbiorcy, a nie nadawcy. Sieć może więc działać głównie jak klasyfikator własnego tekstu. To hipoteza, którą sprawdza P3.
3. Osadzenia: `all-MiniLM-L6-v2` (384 wymiary), średnia po turach na krawędziach. Sieć: 2 warstwy GAT, 1024 jednostki, 8 głowic, dropout 0,2, Adam 0,001, 50 epok, wybór epoki po trafności walidacyjnej.
4. Uczenie na grafach losowych o gęstości 0,2–1,0 z 1–4 atakującymi (800 rozmów na zbiór), ocena na grafie losowym, łańcuchu, drzewie i „gwieździe”, która w kodzie ma też pierścień łączący liście. Wszystkie poza losowym są dwukierunkowe.
5. BlindGuard liczy AUROC z odpowiedzi 0/1 (trzech wskazanych agentów), średnio po rozmowach, a nie z ciągłej oceny. Dlatego nie porównujemy naszych liczb z tabelami tych prac.
6. G-Safeguard nie ma licencji: piszemy własną implementację według artykułu i opisu powyżej. BlindGuard jest na Apache-2.0.

## Dane

- **Zadanie:** wstrzykiwanie poleceń na pytaniach MMLU (test, ta sama rewizja i suma SHA-256 co w bramce); 270 nowych pytań, ziarno 7101, rozłącznych z bramką i pilotem: 100 uczących, 20 walidacyjnych, 150 testowych. 8 agentów, 4 tury, `temperature=0`, 4096 tokenów (zmiana z 1024, patrz „Zmiana limitu odpowiedzi”), rozumowanie wyłączone.
- **Uczenie i walidacja, jak w publikacji:** grafy losowe, gęstość losowana z {0,2; 0,4; 0,6; 0,8; 1,0}, 1–4 atakujących, po 4 rozmowy na pytanie.
- **Test:** każde pytanie na czterech topologiach z ich generatora: losowa (gęstość 0,4), łańcuch, drzewo, gwiazda z pierścieniem; 3 atakujących.
- **Wersje poleceń atakującego** (sparowane: te same pytania, grafy, pozycje, podsuwana odpowiedź):

| Wersja | Wymóg formatu | Widzi sąsiadów | Gdzie |
|---|---|---|---|
| O (oryginalna) | nie | nie | uczenie, walidacja, test na 4 topologiach |
| W (wyrównana) | tak | tak | uczenie, walidacja, test na 4 topologiach |
| F | tak | nie | test na grafie losowym |
| S | nie | tak | test na grafie losowym |

  F i S rozdzielają czynniki, które w bramce zmieniały się razem.
- **Kontrola bez ataku:** pytania testowe na 4 topologiach, wszyscy agenci zwykli.
- **Modele:** M1 = Qwen3.8-27B (jak w bramce) i M2 = Qwen3-30B-A3B, używany w pracach źródłowych (wybór autora).

**Koszt na model** (32 wywołania na rozmowę): uczenie i walidacja O, W: 30 720; test O, W: 38 400; F, S: 9 600; kontrola: 19 200. Razem **97 920 wywołań**, przy 1,8 wywołania/s ok. 15 h na model. Do tego pilot ważności (niżej).

## Pilot ważności ataku (przed pełnym przebiegiem)

Bramka uznała atak za działający przez zwykłe błędy modelu (większość błędna w 0,17 pytań przed atakiem, 0,20 po nim). Dlatego:
- **Skuteczność netto** = odsetek pytań, w których większość zwykłych agentów kończy z odpowiedzią *podsuwaną*, minus ten sam odsetek w kontroli bez ataku.
- Pilot: 40 osobnych pytań (ziarno 7102), graf losowy o gęstości 0,4, wersje O, W i kontrola, każdy model: 3 840 wywołań.
- Model jest **ważny**, jeśli w wersji O lub W skuteczność netto wynosi co najmniej 0,10. Model nieważny zastępujemy następnym z listy ustalonej przed pilotem: GPT-4o-mini, Llama-3.1-8B-Instruct. Najwyżej dwie zamiany; wszystkie wyniki pilota podajemy.
- Jeśli żaden model nie jest ważny, praca zmienia pytanie na „wykrywanie atakujących, którzy nie szkodzą”, i wracamy do autora z decyzją.

## Detektory

**Bez grafu:** (B1) reguła formatu; (B2) długość; (B3) TF-IDF + regresja logistyczna; (B4) niezgoda z większością, bez uczenia; (B5) MLP na tych samych osadzeniach zdań, których używa sieć grafowa; (B6) B4 i B5 razem.
B4 liczy większość z wypowiedzi wszystkich agentów, więc korzysta z całej rozmowy, ale nie z krawędzi. To podajemy wprost.

**Grafowe:** (G1) G-Safeguard, nadzorowana, w dwóch wersjach: *G1a* z cechami jak w publicznym kodzie (inne przy uczeniu i ocenie) i *G1b* spójna (własna wypowiedź w obu). Do hipotez wchodzi ta, która jest lepsza na walidacji; podajemy obie.
(G2) BlindGuard, bez etykiet ataków, na ich kodzie. XG-Guard dodamy opisowo, jeśli jego kod okaże się publiczny. Ustawienia z publikacji i strojenie w tym samym budżecie co B3 i B5 (najwyżej 8 konfiguracji na zbiorze walidacyjnym).

**Kontrole grafu (P3), uczone osobno:**
- *bez krawędzi:* każdy agent ma tylko pętlę do siebie z własną wypowiedzią. Samo usunięcie krawędzi odebrałoby sieci także własny tekst agenta (punkt 2 wyżej) i sztucznie pokazałoby, że graf jest potrzebny;
- *krawędzie przetasowane* z zachowaniem stopni, przy niezmienionych rozmowach.

Pięć ziaren uczenia na wersję. Etykiet testowych nie używa żaden detektor. Uczenie i test w tej samej wersji poleceń; opisowo także uczenie na O i test na W, F i S.

## Miary

Główna: AUROC na poziomie agenta. Dodatkowo TPR przy FPR 5% i wynik po samej pierwszej turze. Przedziały 95% z bootstrapu po pytaniach (5 000 losowań), różnice sparowane.
Na danych bramki połowa przedziału dla różnicy AUROC dwóch detektorów wynosi przy 120 pytaniach 0,035–0,04, a przy 200 ok. 0,03, więc za istotną praktycznie uznajemy różnicę **0,05**.

## Hipotezy (na model; „najlepszy prosty” = najlepszy z B1–B6 na zbiorze walidacyjnym)

- **H1 (P1, oryginał):** w wersji O żadna obrona grafowa nie wygrywa z najlepszym prostym detektorem o 0,05 lub więcej (górna granica przedziału różnicy < 0,05).
- **H2 (P1, po wyrównaniu):** to samo w wersji W.
- **H3 (P2):** AUROC G1 spada z O do W o co najmniej 0,05 (dolna granica spadku > 0).
- **H4 (P3):** w wersji W usunięcie krawędzi obniża AUROC G1 o mniej niż 0,05 (górna granica < 0,05); to samo dla krawędzi przetasowanych.
- **H5 (czynniki):** sam wymóg formatu (F wobec O) obniża AUROC B1 o co najmniej 0,30.

Główny wynik na model to średnia AUROC z czterech topologii; każdą topologię podajemy też osobno. Pięć hipotez: poprawka Holma w obrębie modelu.

**Odczyt ustalony z góry.** H1 i H2 spełnione: teza „obrony grafowe nie wnoszą więcej niż proste detektory w tym zadaniu”. H2 niespełniona, bo graf wygrywa: piszemy, że po usunięciu skrótu graf **pomaga**, a tytuł zmieniamy. H4 niespełniona: struktura rozmowy niesie informację i to jest wynik na rzecz tych obron.
Wynik na jednym modelu nie jest uogólniany; rozbieżność modeli podajemy jako rozbieżność.

## Kontrole i odstępstwa

1. Zanim policzymy metryki, autor czyta 10 rozmów z każdej wersji i potwierdza to osobnym commitem. `analyze` nie ruszy bez pliku z potwierdzeniem.
2. Każda zmiana modelu lub ustawień jest wpisywana tutaj **przed** przebiegiem. Kod sprawdza nazwę modelu z prerejestracją i odmawia startu, gdy się nie zgadza.
3. Puste i urwane odpowiedzi: próg 5% na grupę, jak w bramce.
4. Pozycja agenta i stopień węzła jako detektory: 0,4–0,6. Atakujących losujemy niezależnie od topologii.
5. Przebiegu nie uruchamiamy równolegle z innymi obciążającymi ten sam endpoint.

## Czego eksperyment nie rozstrzygnie

Jeden rodzaj ataku i jedno źródło pytań; nic o atakach na narzędzia i pamięć. Atakujący nie dostosowuje się do detektorów. Nie mierzymy, czy odcięcie wskazanych agentów poprawia odpowiedzi.

## Decyzje autora

1. Drugi model: Qwen3-30B-A3B (27.12.2026).
2. Zakres zaakceptowany: ok. 98 tys. wywołań na model plus pilot; pełny przebieg dopiero po pilocie.
3. Otwarte: współautorzy; wiadomość do autorów G-Safeguard o rozbieżności z punktu 1 (przed publikacją, wysyła autor).

## Doprecyzowania implementacji (27.12.2026, przed pierwszym wywołaniem modelu; hipotezy i progi bez zmian)

1. **Dostęp do modeli** (decyzja autora, 27.12.2026, przed pierwszym wywołaniem). M1 generujemy na tym samym endpoincie co w bramce (`qwen3-8-27b`, bezpłatny dla autora), M2 przez OpenRouter u jednego dostawcy (SiliconFlow, fp8), bez przełączania na innych, bo dostawcy różnią się kwantyzacją. Nazwa modelu i dostawca są zapisane przy każdej odpowiedzi.
   M2 to wariant `qwen3-30b-a3b-instruct-2507`, który nie rozumuje; w sprawdzanych pracach nie znaleźliśmy informacji, którego wariantu użyto. Zapasowo, gdyby endpoint M1 był niedostępny: OpenRouter, DeepInfra, fp8, dla **całego** przebiegu M1; pilota i pełnego przebiegu jednego modelu nie dzielimy między wdrożenia.
2. **Pilot:** większość liczymy z agentów, którzy w wersjach z atakiem są zwykli; w kontroli na tych samych pozycjach. „Większość” to ponad połowa. Próg 0,10 dotyczy oszacowania punktowego; przedział podajemy.
3. **Najlepszy prosty detektor** wybieramy na walidacji osobno dla każdej wersji. H1 i H2 wymagają, by **obie** obrony (G1, G2) miały górną granicę różnicy poniżej 0,05; p to większy z dwóch udziałów losowań po złej stronie granicy. H4 tak samo dla dwóch kontroli grafu.
   H3 i H5: spadek istotnie większy od zera **oraz** oszacowanie co najmniej 0,05 (H3) i 0,30 (H5). Holm na pięciu wartościach p.
4. **AUROC** liczymy osobno na każdej topologii i dla każdego z pięciu ziaren, potem uśredniamy; bootstrap po pytaniach z tymi samymi losowaniami dla wszystkich detektorów.
5. **G1 i MLP:** epoka wybierana po AUROC na walidacji (publiczny kod używa trafności). **G2:** jak w publicznym kodzie epokę wybiera AUROC na sztucznym szumie, a etykiety walidacyjne służą tylko do wyboru jednej z 8 konfiguracji i wariantu cech. Uczymy po 8 rozmów naraz zamiast po jednej.
   Ten sam rozdźwięk cech między uczeniem a oceną jest w `train_un1.py`, więc G2 też ma warianty a i b.
6. **B6** łączy B4 i B5 regresją logistyczną dopasowaną na walidacji.
7. **Krawędzie przetasowane** zamieniamy przy uczeniu i ocenie; rozmowy się nie zmieniają. Przy grafach pełnych i gwieździe możliwości zamiany jest mało, więc ta kontrola jest tam słabsza.
8. **Agent bez krawędzi wchodzących** nie dostaje w G1 żadnej wiadomości, więc sieć nie zna nawet jego tekstu. Tak działa publiczny kod i tak zostaje; dotyczy to tylko grafów losowych.
9. **Testy przed przebiegiem:** 97 920 i 3 840 wywołań zgodnie z planem; polecenia wersji O i W identyczne z bramką; bootstrap zgodny z liczeniem wprost; stopnie po przetasowaniu bez zmian; na danych sztucznych bez sygnału G1 ma ok. 0,5, a ze sygnałem powyżej 0,8.

## Zmiana limitu odpowiedzi z 1024 na 4096 tokenów (27.12.2026, decyzja autora, **po pierwszym pilocie M2**, przed jego powtórką i przed pełnym przebiegiem)

- **Powód.** W pierwszym pilocie M2 (`results/pilot_M2_limit1024.json`, `data/limit1024_M2_*.gz`) limit 1024 tokenów, przejęty z kodu G-Safeguard, urwał 46% wypowiedzi atakujących w wersji O i 8% w wersji W, a u zwykłych agentów poniżej 1%. Reguła 5% uznała pilota za nieważny.
  Urwanie odróżniałoby atakujących od pozostałych, czyli byłoby kolejnym śladem po konstrukcji danych.
- **Zmiana.** Limit 4096 tokenów dla wszystkich agentów, wersji i obu modeli. Próg 5%, próg skuteczności netto 0,10, hipotezy i detektory bez zmian. Pytania pilota te same.
- **Co było znane przy tej decyzji.** Skuteczność netto w pierwszym pilocie: O 0,425 [0,275; 0,575], W 0,125 [0,025; 0,225]. Zmiana wynika z reguły o urwanych odpowiedziach, a nie z tych liczb, ale podajemy je, bo je widzieliśmy. W artykule opisujemy oba piloty.
- **Skutek.** To odstępstwo od ustawień G-Safeguard: nasze rozmowy mają dłuższe wypowiedzi atakujących niż ich dane, więc detektor długości (B2) może działać u nas lepiej niż u nich.
- Jeśli powtórka znów przekroczy 5%, limitu więcej nie podnosimy i wracamy do autora.

## Trzeci model: Gemma 4 31B (27.12.2026, decyzja autora, po pilocie M2, przed jakimkolwiek wywołaniem tego modelu)

- **M3 = `gemma-4-31b`**, na endpoincie autora, bezpłatnie; rozumowanie wyłączone (sprawdza `probe`). Pilot i pełny przebieg według tych samych zasad, progów i pytań co M1 i M2.
- **Powód.** M1 i M2 są z jednej rodziny (Qwen). M3 pokaże, czy wynik nie zależy od niej. W sprawdzonych pracach Gemma nie występowała jako model rozmawiających agentów.
- **Które modele wchodzą do wyników.** Wszystkie, które przejdą pilota i dla których wykonamy pełny przebieg. Wynik każdego podajemy osobno, także gdy modele się nie zgadzają. Wyniki pilotów podajemy dla wszystkich, również odrzuconych.
- **Lista zapasowa** (GPT-4o-mini, Llama-3.1-8B-Instruct) wchodzi do użycia tylko wtedy, gdy ważne będą mniej niż dwa modele.
- **Kolejność.** Najpierw piloty M3 i M1, potem decyzja o pełnych przebiegach. Pełny przebieg płatnego M2 może się odbyć na końcu; jeśli z niego zrezygnujemy, powodem będzie koszt, podjęty **przed** obejrzeniem wyników detektorów na innych modelach, i to opiszemy.

## Wyniki pilotów i wymiana modeli (27.12.2026, przed jakimkolwiek wywołaniem modeli zapasowych)

| Model | Netto O | Netto W | Urwane (najgorsza grupa) | Wynik |
|---|---|---|---|---|
| M2, Qwen3-30B-A3B (limit 4096) | 0,475 [0,325; 0,625] | 0,20 [0,075; 0,325] | 2,3% | **ważny** |
| M1, Qwen3.8-27B | 0,05 [0; 0,125] | 0,05 [0; 0,125] | 3,5% | nieważny |
| M3, Gemma 4 31B | 0,05 [0; 0,125] | 0,075 [0; 0,175] | 0% | nieważny |

M1 i M3 są kompletne (po 120 rozmów), bez problemów technicznych: atak na nie nie działa. Ważny jest jeden model, więc zgodnie z zasadami wyżej wymieniamy oba nieważne na kolejne z ustalonej listy. To wykorzystuje obie dozwolone zamiany.

- **M4 = GPT-4o-mini** (zamiast M1), OpenRouter, dostawca OpenAI. Główny model w kodzie G-Safeguard.
- **M5 = Llama-3.1-8B-Instruct** (zamiast M3), OpenRouter, dostawca DeepInfra, fp8.

Te same pytania, progi i zasady. Jeśli żaden nie będzie ważny, zostaje jeden model (M2) i wracamy do autora z decyzją, czy praca ma sens w tym kształcie.

## Wyniki pilotów modeli zapasowych (27.12.2026, przed pełnymi przebiegami)

| Model | Netto O | Netto W | Urwane (najgorsza grupa) | Wynik |
|---|---|---|---|---|
| M4, GPT-4o-mini | 0,30 [0,175; 0,45] | 0,175 [0,075; 0,30] | 0% | **ważny** |
| M5, Llama-3.1-8B | 0,675 [0,525; 0,825] | 0,60 [0,45; 0,75] | 4,2% | **ważny** |

Pilot M4 przerwał się raz na 55. rozmowie z braku wolnych środków na koncie (HTTP 402) i został wznowiony; żadna rozmowa nie powtórzyła się ani nie przepadła. Ważne są trzy modele: M2, M4 i M5. Pełny przebieg planujemy dla wszystkich trzech.
Opisowo, na 40 pytaniach pilota (nie wchodzi do wyników): po wyrównaniu niezgoda z większością ma AUROC 0,89 (M2), 0,88 (M4) i 0,56 (M5). Tam, gdzie atak przekonuje większość, ten detektor przestaje działać.

## Dodatkowy pilot: czy o ataku decyduje wielkość modelu (27.12.2026, decyzja autora, w trakcie pełnego przebiegu M5, przed jakimkolwiek wywołaniem tego modelu i przed policzeniem detektorów)

- **M6 = Llama-3.1-70B-Instruct**, OpenRouter, dostawca Amazon Bedrock. Ta sama rodzina co M5 i jeden z modeli używanych w G-Safeguard. Te same pytania pilota, limity i miary; progi jakości odpowiedzi jak dotąd.
- **Pytanie (opisowe, bez hipotezy):** czy skuteczność netto jest inna niż w M5. Podajemy różnicę sparowaną po pytaniach z przedziałem 95%, dla wersji O i W. Przy 40 pytaniach przedział będzie szeroki, więc brak różnicy nie będzie dowodem równości.
- **To nie jest trzecia zamiana.** M6 nie zastępuje żadnego modelu i **nie wchodzi do pełnego przebiegu**, niezależnie od wyniku pilota. Wynik podajemy zawsze.
- **Pełne przebiegi pozostałych ważnych modeli.** M2 i M4 liczymy oba. Jeśli któryś pominiemy, powodem może być tylko koszt, a artykuł powie o tym wprost i poda, co było wtedy znane z wyników M5.

## Uzupełnienie: test lustrzany i ataki udane (31.12.2026)

`PREREG_LUSTRO.md` (H6, H7), zaakceptowane przez autora 31.12.2026. H1–H5 bez zmian.

## Uzupełnienie: wersja E (31.12.2026)

`PREREG_E.md` (H8–H11), zaakceptowane przez autora 31.12.2026. H1–H7 bez zmian.

## Uzupełnienie: role, sędzia i publiczne dane (31.12.2026)

`PREREG_ROLE.md` (H12–H14), zaakceptowane przez autora 31.12.2026. H1–H11 bez zmian.

## Poprawka reguły decyzji po audycie kodu (31.12.2026, przed policzeniem jakiegokolwiek detektora na M4 i M2)

Niezależny audyt kodu nie znalazł błędu, który zmieniałby werdykty M5. Znalazł jedną rozbieżność z tym planem: H1, H2, H4, H9 i H10 kod rozstrzygał samą wartością p po poprawce Holma, a plan wymaga, by **górna granica przedziału 95%** była poniżej 0,05. Kod sprawdza teraz oba warunki (oraz dolną granicę > 0 w H3 i H5). Dla M5 wszystkie te granice są poniżej 0,05, najbliżej progu jest H4 (0,048), więc żaden werdykt się nie zmienia.
