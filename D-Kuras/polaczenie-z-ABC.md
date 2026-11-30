# Części wspólne pracy D (Kuraś i in.) z pracami A, B, C — i jak je połączyć

**Praca D** = „Seed noise makes neural model search a selection problem..." (Neurocomputing) — o tym, że losowość treningu sieci sprawia, iż wybieranie modelu po jednym wyniku to loteria, a benchmarky mierzące metodę na jej własnych wynikach kłamią na pół.
**Prace A, B, C** = trzy teksty o atakach na organizację przez pryzmat grafów wiedzy (spear phishing, lateral phishing, trucie GraphRAG).

Na pierwszy rzut oka: dwie różne планety (uczenie maszynowe vs bezpieczeństwo). Ale pod spodem wszystkie cztery teksty mówią **o tym samym, czwartym rzędzie**: *czy sygnał, którym się ufamy, jest większy od szumu — i czy liczymy go uczciwie*. Poniżej mapy wspólne i konkretne pomysły na połączenie.

---

## 1. Szybkie przypomnienie, o co chodzi w każdej pracy (prosto)

**A (Journal, lateral phishing):** Ktoś przejmuje konto pracownika i z niego wysyła oszustwa. Pojedyncza wiadomość wygląda normalnie, ale atak psuje „rytm" komunikacji w organizacji i fala roześleń zostawia ślad po stronie odbiorców. Praca pokazuje detektor oparty na grafie czasowym i — co ważne — uczciwie opisuje, gdzie jego metoda przestaje działać (skryty atakujący, gesto tła na prawdziwych grafach).

**B (Conference, spear phishing):** Oszust podszywa się pod znaną rolę i pisze „normalnie". Sygnał ataku to **niespójność z warstwami grafu** organizacji (kontakty, hierarchia, kompetencje, ślad publiczny, rytm). Kluczowy wynik metodologiczny: detektor rytmu liczony na **całej historii** pokazuje pozorną skuteczność 0.73, która **znika** po uczciwym podziale czasowym (0.14).

**C (Conference, graf wiedzy pod atakiem):** Grafy wiedzy (bazy firm, GraphRAG pamięć LLM) to jednocześnie **mapa dla atakującego** i **cel ataku**. Fabrykacja relacji, których rozkład wygląda jak prawdziwy, jest niemal niewykrywalna na poziomie pojedynczej krawędzi; trucie odpowiedzi w GraphRAG działa, a bramka weryfikująca („≥2 niezależne źródła") podnosi koszt ataku z 1 podrzuconego tekstu do ≥2 sfałszowanych publicznych śladów.

**D (Neurocomputing, ta praca):** Trening sieci jest losowy. Wybór „najlepszego" modelu po jednym treningu to często wybór szczęśliwego rzutu kostką; raportowana dokładność jest zawyżona (0.3–2.9 pp); benchmarky liczone „na własnych wynikach" zaniżają błąd o połowę i zmieniają zwycięzcę na 7/8 zbiorów. Remedia: dotrenuj finalistów, wybieraj po ostrożnym przedziale, używaj prostego „gate".

---

## 2. Części wspólne — cztery wspólne nitki

### Nitka 1: „Sprawdzian robiony na własnych odpowiedziach" (wyciek in-sample)

Wszystkie cztery prace **same z siebie** odkrywają ten sam błąd ewaluacji — i każdą z nich uratowało to, że go wyłapały:

| Praca | Instancja pułapki | Uczciwa naprawa |
|---|---|---|
| **D** | Benchmark punktuje przeszukiwanie na tych samych runach, które samo próbkowało → błąd zaniżony ~2×, zwycięzca zmienia się na 7/8 zbiorów | Prawda **held-out**: 8 z 24 seedów odłożonych „do sejfu" |
| **B** | Rytm liczony z **całej historii** zawyża skuteczność detektora do 0.73 | Podział **czasowy** (temporal split) → prawda: 0.14 |
| **A** | Protokół na przyciętym rdzeniu grafu odwraca hierarchię reżimów; pełna gestość tła to „wybór pierwszorzędny" | Pełne tła + explicitny komentarz, że teza po naprawie jest „uczciwsza" |
| **C** | Definicja „prawdziwości" krawędzi sama generuje sztuczny sygnał wykrywalności (AUC 0.56–0.65 vs kontrola 0.50) | Protokół **leak-aware** + kontrola permutacyjna |

**Wniosek wspólnoty:** to nie cztery przypadki — to **jedna klasa błędów** (mierzysz na tym, co sama metoda widziała / co sama skonstruowała). Praca D daje tej klasie **ogólną teorię i nazwę** (benchmark-style scoring vs held-out truth), a B/C są jej instancjami w bezpieczeństwie.

### Nitka 2: „Podłoga wykrywalności" (identification floor)

D wprowadza pojęcie: **identification floor** — błąd, którego żaden przeszukiwacz nie uniknie, bo szum seeda jest większy niż różnice między kandydatami. Każda praca z rodziny A/B/C ma swoją wersję tej podłogi:

- **A:** przy najgłębszym skrycie (K=1) najlepszy i gorszy detektor są **nierozróżnialne** (Cliff's δ = 0.01) — dokładnie „ różnica mniejsza niż szum".
- **B:** cold impersonation — skuteczność 0.00 przy 1% fałszywych alarmów; atak, który nie zawsze co faszystuje, jest pod podłogą.
- **C:** fabrykacja kopiująca rozkład łączny prawdziwych krawędzi jest niewykrywalna **z konstrukcji** (AUC ≈ kontrola losowa) — podłoga jest tu cechą samego ataku, nie detektora.

**Wniosek wspólnoty:** można ujednolicić język — w każdym przypadku istnieje **podłoga** i można ją **zmierzyć z góry**. D robi to liczbą ρ (szum/luka); w A/B tę samą rolę pełni Cliff's δ (luka/szum, czyli ~1/ρ, tylko policzone bezparametrowo).

### Nitka 3: „Bramka podnosi koszt odwrócenia decyzji"

- **D — evidence gate:** zanim przeszukiwacz poprosi o nowy wariant, porównuje dwóch liderów testem z (threshold z·σ̂·√(1/nₐ+1/n_b)); re-test zamiast nowego kandydata, o ile różnica nie jest wyraźna. Efekt: bez dodatkowego budżetu dochodzi do podłogi.
- **C — corroboration gate:** odpowiedź z GrafRAG ufa się dopiero przy ≥2 niezależnych źródłach. Efekt: koszt ataku rośnie z 1 podrzutu do ≥2 sfałszowanych publicznych śladów (a ceną jest 92.5% oflagowanych prawdziwych pojedynczych faktów).

**Wspólny kształt:** bramka nie eliminuje przeciwnika — **ustala próg, który przeciwnik musi przepłacić, żeby odwrócić porównanie, które dowód rozstrzygnąłby inaczej**. W D ten próg jest policzony dokładnie (eksperyment biasu, sekcja 5.8 / Fig. A1): stałe podtrucie wyników **nie szkodzi, dopóki nie może odwrócić porównań** — szkoda zaczyna się od ~2 σ i kosztuje 0.15–1.5 pp. To jest **gotowy, ilościowy język dla ataków z A/B/C**: atakujący z A/B próbuje zostać *pod* progiem odwrócenia (mieczać jak normalny ruch), a atakujący z C próbuje go *przepłacić* (fabrykować ≥2 ślady).

### Nitka 4: „Jedna liczba mówi, czy w ogóle warto mierzyć"

- **D:** ρ = (median szum seeda)/(rozstrzał najlepszych kandydatów); reguła σ²/∆² — ile powtórzeń trzeba, żeby rozstrzygnąć różnicę ∆.
- **A/B:** Cliff's δ jako miara „o ile to pewne" (≥0.76 = duży efekt; 0.01 = nic).
- **C:** permutacyjna kontrola (0.50) jako poziom szumu zero.

**Wniosek wspólnoty:** wszystkie cztery prace odrzucają „patrz, AUC wzrosło o 0.02" na rzecz pytania **„czy ta różnica jest nad podłogą szumu i ile kosztuje jej sprawdzenie"**. D ma do tego zamkniętą formułę (σ²/∆²), którą można **przenieść** do A/B/C (patrz niżej).

---

## 3. Jak połączyć — konkretne pomysły, para po parze

### D + B (najtańsze połączenie, do zrobienia od razu)

1. **Formuła σ²/∆² dla wyników B.** B raportuje przyrosty AUC rzędu 0.02 (rytm) i 0.02–0.03 (warstwy). Pytanie, które B zostawia otwarte, a D umie policzyć: *ile niezależnych przebiegów ewaluacji trzeba, żeby różnica 0.02 AUC była rozstrzygalna, a nie szczęśliwym rzutem?* Przepis: oszacować σ (rozrzut AUC między powtórzeniami — B ma synthetyczne organizacje, więc powtórzenia są tanie), wstawić do σ²/∆², podać „minimum runów do rozstrzygnięcia". To jedna tabela, a zamienia „warstwa rytmu dodaje 0.02" w „różnica 0.02 wymaga N przebiegów; mamy ich M; wniosek: rozstrzygalne/nie".
2. **Pułapka B jako twierdzenie D.** Wynik B (rytm z pełnej historii → 0.73; temporal split → 0.14) to literacki opis tego, co D formalizuje jako benchmark-style scoring. W wersji rozszerzonej B (albo journalowej) można **cytować D jako ogólną teorię tej pułapki** i pokazać, że nie jest to jednorazowy błąd wykonawczy, tylko systematyczna klasa.
3. **Winner's curse przy doborze warstw.** B wybiera najlepszą kombinację warstw spośród wielu — po jednym trenowaniu każdej? Jeśli tak, wybór dziedziczy optymizm z D (praca o tym, ile). Remedium z D: dotrenuj 5 finalistów (inne seedy) przed wyborem — koszt pomijalny przy synthetycznych danych B.

### D + A (połączenie średnie, jeden wspólny eksperyment)

1. **Attack-to-noise ratio.** A ma poziomy skrytości ataku (K=1..głębokie). D ma ρ. Połączenie: policz dla każdego poziomu skrytu **jedną liczbę** = stosunek (sygnał fali ataku)/(szum normalnej komunikacji), czyli w praktyce 1/ρ albo wprost Cliff's δ. Powstaje czytelny wykres: „przy jakim skrycie atak schodzi pod podłogę" — zamiast tabel AUC. Wynik K=1 (δ=0.01) dostaje wtedy **teoretyczne uzasadnienie z D**: to nie „nasz detektor słaby", tylko identification floor — **nikt** nic nie wykryje, bo atak jest wewnątrz rozkładu normalnego ruchu.
2. **Eksperyment tolerancji biasu dla rytmu.** D ma gotowy protokół (sekcja 5.8): dodaj stałe podtrucie b do wyników re-testów i patrz, kiedy odwraca porównania (próg ~2σ). Przeniesienie do A: atakujący **celowo dodaje ruch**, żeby przesunąć estymatę rytmu i ukryć falę. Pytanie (nowe, do publikacji): ile „wypełniaczowych" maili musi wysłać, żeby detektor rytmu A oślepł? To jest dokładnie eksperyment biasu z D, tylko bias wprowadza przeciwnik, nie eksperymentator. Da jedną liczbę: „koszek oślepienia detektora X maili" — bardzo praktyczny wynik dla obrońców.
3. **Uczciwy ranking detektorów.** A porównuje detektor temporalny vs volumetryczny po (zapewne) pojedynczych treningach — remedia z D (dotrenuj finalistów, świeże runy po selekcji) dają niższe, ale wiarygodne liczby. Przy twierdzeniach typu „+0.07–0.12 AUC" warto mieć z D σ²/∆² rachunek: czy 0.07 AUC nad podłogą przy dostępnej liczbie przebiegów?

### D + C (najciekawsze naukowo — pomysł na nową, wspólną pracę)

**Wielki most:** twierdzenie o zbieżności pętli iterate–test [23] (fundament D) mówi: *pętla, która wciąż testuje zachowane kandydaty, zbiega prawie na pewno do lokalnego optimum użyteczności, którą jej testy estymują*. Praca D dodaje pomiary: **ile biasu znosi taka pętla** (bias szkodzi dopiero, gdy może odwrócić porównania; próg ~2σ; Fig. A1).

**C pokazuje, że GraphRAG z pamięcią jest taką pętlą** (zapytanie → odpowiedź → zapis do pamięci → następne zapytanie widzi zatruty graf; PoisonedRAG-style trucie działa na 100% odpowiedzi).

**Połączenie = nowe pytanie badawcze, którego nikt nie zadał:** *agentyczna pętla RAG z pamięcią zbiega do przekonań atakującego — ile trucia na rundę potrzeba, żeby ją tam zepchnąć?* Formalizm z D daje:
- trucie = bias b w testach pętli (w jednostkach „σ" naturalnej zmienności odpowiedzi),
- prógi odwrócenia porównań z Fig. A1 → minimalna dawka trucia na rundę, poniżej której pętla odporna,
- wynik w stylu D: „robustność pętli agentowych jako noise-to-gap ratio między wersjami wiedzy" — z bramką korelacji z C jako remedium (podnosi koszt z 1 do ≥2 śladów, czyli w języku D: podnosi próg b).

To byłby **oryginalny artykuł na styku**: twierdzenie z [23] + eksperyment biasu z D + atak i bramka z C.Żaden z tych składników nie wystarcza sam — razem dają twierdzenie + pomiar + atak.

### Połączenie zbiorcze (A+B+C+D): praca metodologiczna

Cztery teksty razem dają gotowy szkielet artykułu przeglądowo-metodologicznego:

**„Held-out protocols and identification floors for adversarial-ML evaluation"**
1. **Teoria:** klasa błędów in-sample (D jako formalizm; B jako czysta demonstracja w bezpieczeństwie).
2. **Podłogi:** unifikacja identification floor (D) z niereróżnialnością przy skrycie (A), cold impersonation (B) i fabrykacją z rozkładu łącznego (C) — jedna definicja: „atak pod podłogą = wewnątrz rozkładu normalnego".
3. **Bramki:** evidence gate (D) i corroboration gate (C) jako jeden wzorzec — „próg, który przeciwnik musi przepłacić".
4. **Praktyka:** checklist dla ewaluacji w bezpieczeństwie ML (temporal split, kontrola permutacyjna, dotrenowanie finalistów, świeże runy po selekcji, ρ/δ przed testem).

Rynek na to jest: recenzenci bezpieczeństwa ML narzekają dokładnie na te grzechy (tuning do testu, brak podłóg, brak kontroli), a rama łącząca cztery wasze teksty jest spójna i **poparta własnymi pomiarami w dwóch dziedzinach**.

---

## 4. Co NIE łączyć (żebym nie robił na siłę)

- **Nie scalaj D z A/B/C w jednym manuskrypcie** — D idzie do Neurocomputing (metodologia ML), A/B/C do miejsc o bezpieczeństwie; recenzenci obu stron ukaraliby „obcą" tematykę.
- **Nie wstawiaj cytatów krzyżowych do D na siłę** — D jest wystarczająco spójne; ewentualnie jedno zdanie w „Limitations/Outlook": „the held-out protocol applies wherever a selection is made on noisy evidence — including detector and retrieval pipelines".
- **Kierunek cytowania:** B (i ewentualnie journalowa wersja A) mogą **cytować D** jako teorię pułapki in-sample — to naturalne, bo B sam odkrył jej instancję. C może cytować [23]/D w sekcji o bramkach i robustności pętli.
- Pomysł GraphRAG-konwergencja (D+C) to **osobna, trzecia linia** — nie doklejaj go do żadnej z istniejących prac; on jest nowy.

---

## 5. Plan pierwszych kroków (od najtańszego)

| # | Działanie | Koszt | Efekt |
|---|---|---|---|
| 1 | Policzyć σ²/∆² dla różnic 0.02 AUC w B (ile powtórzeń potrzebnych) | 1 dzień, dane już są | Tabela w B / journal A; zamyka pytanie recenzenta „czy 0.02 to szum" |
| 2 | Attack-to-noise (1/ρ albo δ) per poziom skrytu w A | pół dnia, wyniki już są | Wykres „skryt vs podłoga" z teoretycznym uzasadnieniem |
| 3 | Eksperyment „ile maili oślepia rytm" (bias-tolerance z D w A) | ~1 tydzień (generowanie ruchu + retuning) | Nowa liczba: koszt oślepienia detektora — mocny wkład do journal A |
| 4 | Szkic „konwergencja pętli RAG pod zatrutą pamięcią" (D+C) | badania (~miesiące) | Nowa, oryginalna praca; twierdzenie [23] + Fig. A1 + atak z C |
| 5 | Praca metodologiczna A+B+C+D (held-out + podłogi) | po opublikowaniu A i D | artykuł-pozycja; konsoliduje linię badawczą pod wspólnym parasolem „uczenie się pod szumem i pod atakiem" |

**Jedno zdanie na koniec:** cztery prace mają wspólny szkielet — *podłoga szumu → decyzja/bramka nad podłogą → uczciwy pomiar* — a D jako pierwsza daje mu formalizm, więc naturalnie pełni rolę „kleju" metodologicznego dla całej linii.
