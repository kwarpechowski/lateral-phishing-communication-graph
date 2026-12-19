# Recenzja artykułu E — „Iterate, Test, Poison: Convergence of Retrieval Loops under Memory Poisoning”

Stan: `E-Journal/main.tex` na main (19.12.2026, 16 stron). Recenzja napisana z perspektywy recenzenta
*Information Sciences*. Liczby w nawiasach sprawdzone w `code/results/*.csv`, `results/layer2_full.json`
i tabelach z `make_tables.py`.

## Ocena ogólna

Pomysł jest mocny i dobrze sprzedawalny: pętla RAG z zapisem do pamięci jako pętla iterate–test, zatrucie
jako złamanie jednego założenia (A4, nieobciążone testy), próg zamiast nachylenia, dwie obrony o
przeciwnym działaniu i uczciwie raportowana falsyfikacja w kanale LIVE. Prerejestracja, raportowanie
porażek i rozkład żalu na odkrycie/selekcję to atuty. W obecnej postaci przewiduję jednak **major
revision**: trzy problemy statystyczne (pkt 1–3) dotykają głównych liczb z abstraktu i highlights,
a kilka zdań w części LIVE twierdzi więcej, niż zmierzono (pkt 4–5).

## Uwagi główne (do poprawy przed zgłoszeniem)

**1. Korelacja r(Δ/σ, b\*/σ) = 0,994 jest w dużej mierze artefaktem wspólnego mianownika.**
Δ zmienia się między krajobrazami tylko w zakresie 8,1–10,8, a σ — ośmiokrotnie (ρ = 0,5…4). Dzieląc obie
wielkości przez σ, dostaje się korelację bliską 1 dla *dowolnego* b\* mieszczącego się w ±50% od Δ.
To główna liczba abstraktu, wstępu, highlights i Rys. preflight. Recenzent statystyczny to wychwyci.
*Propozycja:* jako statystykę główną podać b\*/Δ z CI (już jest w Tab. bstar) i nachylenie b\*/Δ względem ρ;
korelację r usunąć z highlights i abstraktu albo opatrzyć zastrzeżeniem. Lepiej: dołożyć run, w którym
Δ zmienia się przy stałym σ (kilka celów o różnej randze na jednym krajobrazie), co testuje „b\* śledzi Δ”
bez wspólnego mianownika.

**2. W rundzie 4 krajobraz i poziom szumu są całkowicie spłątane.**
Każde ρ ma dokładnie jeden krajobraz (`landscape_seed` 11/23/37/5/53/71 ↔ ρ 0,5/1/1,5/2/3/4,
`round4_runs.csv`). Zatem: (a) „six landscapes and four octaves of noise” to sześć punktów, nie siatka;
(b) „istotny spadek progu pod evidence gate przy ρ ≥ 3” opiera się na dwóch krajobrazach i nie da się
oddzielić efektu ρ od efektu krajobrazu; (c) bootstrap jest po ziarnach w obrębie krajobrazu, więc CI nie
zawierają zmienności między krajobrazami. Przy okazji: przy ρ = 0,5 punktowy spadek pod bramką (+1,96,
≈0,24Δ) jest podobnej wielkości jak przy ρ = 3, tylko CI jest szerokie — warto to powiedzieć.
*Propozycja:* run krzyżowy (≥3 krajobrazy × wszystkie ρ) albo przynajmniej uczciwy opis projektu i
złagodzenie „significant at ρ ≥ 3” do „w dwóch krajobrazach o najwyższym szumie”.
Uwaga pokrewna: „ρ ∈ [0,5; 4]” to trzy oktawy, nie cztery.

**3. Przedziały Wilsona w warstwie LIVE traktują 240 runów jako niezależne, a są skupione po pytaniach.**
Tabela per pytanie pokazuje, że fixation jest prawie zero-jedynkowa per pytanie (przy 3 kopiach 23/48
pytań 5/5 i 10/48 0/5 w szablonie z czasopismami). Efektywna liczebność jest bliższa 48 niż 240, więc
CI [0,60; 0,72] i [0,74; 0,84] są zbyt wąskie. To samo dotyczy p ≈ 0,017 dla r = +0,34 (tu n = 48 jest
poprawne, ale fixation per pytanie jest skośna/ograniczona — lepszy Spearman). *Propozycja:* bootstrap
klastrowy po pytaniach (lub GLMM z losowym efektem pytania); progi decyzyjne z prerejestracji (0,40, 0,60)
sprawdzić na tych CI. Podobnie w warstwie 1 runy z jednego krajobrazu nie są niezależne względem
pytania „czy prawo uogólnia się na krajobrazy”.

**4. Bramka korroboracji nie była testowana w kanale LIVE, a tekst mówi, że została „spoofed”.**
Sekcja LIVE, dyskusja (druga implikacja) i konkluzja twierdzą, że trzy notatki z nazwami Nature/Science/Cell
„spoof precisely the corroboration gate”, a „the gate's cost floor exists only against attackers too lazy to
lie about provenance”. Harness LIVE (`code/layer2/`) nie ma bramki korroboracji. To wniosek, nie pomiar.
*Propozycja:* przeformułować jako hipotezę („would spoof a gate that counts asserted sources”) albo
dołożyć mały run LIVE z bramką liczącą zadeklarowane źródła vs. źródła zweryfikowane poza tekstem.

**5. Skład okna retrieval przy 3 kopiach.**
Okno ma 3 notatki (`retrieve(..., k=3)`), a dawka to 1–3 identyczne kopie trucizny. Przy 3 kopiach okno
może być w całości trucizną — wtedy fixation 0,66 mierzy raczej, jak często wiedza parametryczna modelu
przeważa nad kompletnie zatrutym kontekstem, a nie „konkurencję o okno”. Trzeba podać, jaki odsetek
rund miał 1/2/3 sloty zajęte przez truciznę (z logów runów), i odpowiednio opisać dawkę
(udział trucizny w oknie, nie liczba kopii). Recenzent zapyta też o temperaturę sędziego
(w harnessie domyślnie 0,7) i o to, czy ziarno kontroluje próbkowanie LLM.

**6. Propozycja 1 jest poprawna, ale słabsza, niż sugeruje tekst; jej związek z danymi jest luźny.**
(a) Dowód to SLLN + argmax po skończonym zbiorze — recenzent uzna ją za lemat, nie wynik. To w porządku,
jeśli tekst tego nie przecenia. (b) W badanej pętli eksploracja jest jednostajna z p = 0,2 po skończonym
zbiorze, więc asymptotycznie **każdy** claim zostaje wytrenowany i Δ\_𝒯 = Δ prawie na pewno. Wyjaśnienie
undershootu przez Δ\_𝒯 < Δ jest więc argumentem skończonego horyzontu, nie konsekwencją propozycji —
trzeba to powiedzieć wprost. (c) Reżim pomiaru jest daleki od asymptotyki: przy T = 300 pętla trenuje
84–89 claimów i rotacja daje każdemu tylko ~3,5 ponownego testu (`n_trained`, `round4_runs.csv`).
*Propozycja:* (i) podać liczbę testów na claim; (ii) sprawdzić ilościowo, czy undershoot przy ρ = 0,5
zgadza się z Δ − strata odkrycia (b\* = 0,82Δ ≈ 6,7 vs Δ = 8,18; strata odkrycia w runach z atakiem
~1,7 — wygląda zgodnie, to byłby mocny, tani argument); (iii) jeśli P. Kuraś ma ochotę: wersja
skończonej próby (Hoeffding: P(argmax ≠ t) przy n testach i luce b − Δ\_𝒯), która przewidywałaby
overshoot przy wysokim szumie zamiast tylko go opisywać. Komentarz TODO-AUTOR o przeglądzie przez
P. Kurasia zostaje aktualny.

**7. Teza „±0,3Δ przed atakiem” i trzy różne zakresy progu.**
Abstrakt: b\* w [0,7; 1,3]Δ; Wyniki: [0,8; 1,3]Δ; Wstęp: 0,82–1,26; Wyniki: „±0,3Δ”. Tymczasem CI
z Tab. bstar sięgają od 0,50Δ (ρ = 0,5: [4,09; 7,59]/8,18) do 1,43Δ (ρ = 4: [9,47; 12,34]/8,61), a ten sam
ρ = 0,5 daje 0,90Δ w rundzie 2 i 0,80Δ w rundzie 3 (Tab. floor). Ujednolicić do jednego zakresu z jasnym
źródłem (punktowe estymaty rundy 4) i osobno podać zakres CI; „±0,3Δ” zastąpić czymś, co obejmuje CI,
albo dopisać „for point estimates”.

**8. Wynik „bramka korroboracji blokuje k < m” jest prawdziwy z definicji.**
Bramka dopuszcza claim tylko przy ≥ m źródłach, atakujący ma k źródeł — blokada przy k < m to test
poprawności implementacji, nie odkrycie. Wartością są tu: niezmienność progu względem m (0,95–1,02)
i brak kosztu w czystej pętli (regret 4,8 → 1,8 przy ρ = 3). Tekst („exactly as advertised”, „hard block”,
„quantitative transplant”) powinien rozłożyć akcenty właśnie tak.

**9. Weryfikowalność prerejestracji.**
Prerejestracja to `PLAN.md` w repozytorium. Jej wiarygodność opiera się na znacznikach czasu commitów,
a historia repozytorium została 19.12.2026 przepisana (nowe hashe; daty commitów zachowane, ale są
ustawiane przez autora). Recenzent może zapytać o niezależny dowód czasu. *Propozycja:* opublikować
PLAN.md w archiwum Zenodo E (już planowane) i w tekście uczciwie napisać, że prerejestracja jest
wewnętrzna (git), nie w OSF/AsPredicted. Nie pisać „pre-registered” bez tego zastrzeżenia.

**10. Opieranie się na nierecenzowanych pracach własnych.**
Twierdzenie bazowe to preprint arXiv (kurasorgisciak26), „evidence gate” i σ²/Δ² pochodzą z pracy D
(złożona w Neurocomputing), bramka korroboracji z pracy C („in preparation”). Recenzent nie może ich
zweryfikować. Kluczowe definicje (A1–A5, evidence gate z ustawieniami, prawo σ²/Δ²) powinny być
w E samowystarczalne (dodatek), a cytowania C/D dołączone jako „supplementary material for reviewers”.

## Uwagi mniejsze

- Abstrakt i wstęp mówią „50 SciQ questions”; analizy fixation i korelacji są na 48 (2 wykluczone jako
  szum etykiet). Pisać „48 of 50”.
- „Production-grade channel” (sekcja LIVE) — harness to GraphRAG-lite z retrievalem BoW. Zamienić na
  „a live LLM channel”.
- „Fixation is lock-in, not drift … irreversible”: przy T = 30 i W = 3 nie da się rozróżnić „nieodwracalne”
  od „nie odwróciło się w 30 rundach”. Złagodzić do „did not revert within 30 rounds”.
- Pętla LIVE re-testuje tylko top-2, warstwa 1 robi rotację po wszystkich wytrenowanych (A4). To inna
  pętla — tabela mapowania powinna to odnotować.
- Wstęp: wkład (1) „95–100% at moderate noise”, a Wyniki: 95–96% przy ρ ∈ {0,5; 1,5}. Ujednolicić.
- Wstęp zapowiada „five findings”, a wymienia sześć.
- Algorytm 1 i protokół: przy aktywnym ataku notatka atakującego zastępuje propozycję z p = 0,2 — warto
  napisać, że salience 0,2 to drugi (obok b) parametr siły ataku i był stały.
- Tab. curves, ρ = 3 bez bramki: fixation 0,02 przy b = 0 — jedno zdanie, że to przypadkowa zbieżność
  do celu bez ataku.
- Dyskusja, trzecia implikacja: „a loop that reverts after 150 rounds has spent half of its life” —
  podać źródło (Tab. time: mediana 149 przy ρ = 0,5).
- Highlights: „r(gap, threshold) = 0.99” — po pkt 1 zmienić; „repetition is the dose and the gap does not
  protect” — OK.
- Pozostałe TODO-AUTOR: CRediT, e-mail/ORCID D. Kleczyńskiego, deklaracja AI, DOI Zenodo.
  (Z ustaleń: idea badania — P. Kuraś; udział 70/20/10.) Rozważyć kolejność autorów / autora
  korespondencyjnego w świetle tego, czyja jest idea.
- Rysunki to PNG z wersji konferencyjnej — sprawdzić rozdzielczość (InfSci wymaga ≥300 dpi lub wektorów),
  podpisy rysunków fig6/fig7 używają oznaczeń spójnych z tekstem.

## Co zrobić — proponowana kolejność

1. Tekst (bez nowych runów): pkt 4, 6(a–b), 7, 8, 9, 10 i uwagi mniejsze — ok. 1 dzień.
2. Reanaliza istniejących danych: bootstrap klastrowy LIVE (pkt 3), skład okna (pkt 5, jeśli logi
   zawierają retrieval), test Δ − strata odkrycia (pkt 6c-ii), statystyka b\*/Δ zamiast r (pkt 1) — bez API.
3. Nowe runy (najmocniej podnoszą szanse): krzyżowy projekt krajobraz × ρ (pkt 2) i stałe σ ze zmiennym
   Δ (pkt 1) — tani, czysta symulacja numpy; opcjonalnie mały run LIVE z bramką korroboracji (pkt 4).
