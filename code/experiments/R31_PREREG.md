# R31 — prerejestracja (przed kodem)

Data: 29.12.2026. Status: **zaakceptowane przez autora** (29.12.2026, przed kodem). Uściślenia na końcu dopisane po
akceptacji, przed napisaniem kodu i przed jakimkolwiek przebiegiem.

## Zmiana reguły zakończenia

R30_PREREG.md zapisał, że po R30 nie ma kolejnych przebiegów przed wysłaniem. **Autor zmienia tę regułę** po dwóch
kolejnych recenzjach wersji przepisanej pod R30. Projekt powstał po obejrzeniu wyników R29 i R30, więc nie jest ślepy,
a kolejne rundy po recenzjach zwiększają ryzyko dopasowywania badań do oczekiwanego wyniku. Dlatego: wszystkie wyniki
R31 trafiają do artykułu albo do repozytorium z opisem, także niekorzystne, i **R31 jest ostatnią rundą**.

## Po co

1. Wolumetria okienkowa wygrywa bramkę 2 na grafach realnych i jest zalecaną pierwszą linią bazową, a nie przeszła
   bramki 3.
2. W wielu ustawieniach kontrola samego czasu jest daleko od 0,5, więc rankingi bramki 2 częściowo opierają się na
   czasie.
3. Próg kroczący liczony z nieoznaczonej poczty atakujący może próbować podnieść. Tego nie badaliśmy.
4. Skrypt `code/tool` daje inny wynik bramki 3 niż R30 i nie wiemy dlaczego.

## Zasady wspólne

Jak w R30: kod i przegląd kodu przed przebiegami, commit przed startem, `PYTHONHASHSEED=0`, jeden wątek na proces,
`code/.venv-r18`, hiperparametry bez zmian, bootstrap 5000 po przebiegach, 95% CI, ziarno 99 tylko do próby kodu,
tylko detektory tablicowe. „Trzyma budżet” = średni odsetek fałszywych alarmów 0,5–2 na 1000 we wszystkich reżimach.
Po zobaczeniu wyników nie zmieniamy cech, okien, poziomów, proporcji ani listy detektorów.

## Blok A — bramka 3 dla wolumetrii okienkowej

- Cechy: trzy liczniki z ostatnich 28 kubełków (jak w R30) i trzy cechy okna 2 kubełków (`_compa_window_features`).
  Trzecia z nich porównuje okno ze średnią od pierwszej wiadomości nadawcy; zostawiamy ją w tej postaci.
- Protokół R30 A i B bez zmian, z nowymi losowaniami: graf studyjny przy tle 60 i 600 (pary 1500+i / 1400+i), Enron
  i Eu-core (przebiegi z ziarnami 40000+i). Obok liczymy wolumetrię i kontekst z R30 na tych samych przebiegach.

Hipotezy (próg kroczący):

- **H31-A1:** wolumetria okienkowa trzyma budżet na Enronie i na Eu-core.
- **H31-A2:** wolumetria okienkowa trzyma budżet na grafie studyjnym przy tle 600.

## Blok B — bramki 1 i 2 z próbą negatywną dopasowaną w czasie

Nie zmieniamy atakującego ani strumienia, z którego liczone są cechy. Zmieniamy tylko to, które wiadomości legalne są
przykładami: **osobno w treningu i w teście**, na każde zdarzenie ataku z danego kubełka losujemy bez zwracania 5
wiadomości legalnych z tego samego kubełka (do odbiorców po tej samej stronie podziału). Przy stałej proporcji sam
numer kubełka nie niesie informacji o etykiecie. Zdarzenia ataku w kubełku bez wiadomości legalnej po tej stronie
pomijamy i raportujemy ich udział; gdy jest ich mniej niż 5 legalnych, bierzemy wszystkie.

- Grafy realne: 14 komórek tabeli głównej oraz atakujący masowy (p_inf = 0,01 i 0,1) i naśladujący.
- Graf studyjny: skryty det i emp2 (K = 1, 2, 3, 5, bez limitu) oraz atakujący w rytmie (K = 1, 2, 3, bez limitu).
- Detektory: 1-hop, kontekst (kontakty z przeszłości), wolumetria, wolumetria okienkowa, kontrola numeru kubełka.
- 20 nowych ziaren (1600–1619), podział łączny.

Hipotezy:

- **H31-B1:** w każdej komórce cały przedział AUC kontroli czasu leży w 0,5 ± 0,1.
- **H31-B2:** lepsza z dwóch wolumetrii ma najwyższą średnią AUC w co najmniej 12 z 14 komórek głównych.
- **H31-B3:** przy atakującym naśladującym lepsza wolumetria ma AUC wyższe od kontekstu na każdym grafie
  (dolna granica CI > 0).
- **H31-B4:** przy emp2, K ≥ 2, cechy 1-hop mają AUC wyższe od zwykłej wolumetrii (dolne granice CI > 0).

Jeśli H31-B1 nie jest spełniona, pozostałych hipotez bloku B nie interpretujemy jako uwolnionych od czasu.

## Blok C — zatruwanie progu kroczącego

Atakujący, który nie zna modelu, wysyła w tygodniu **przed** tygodniem pracy kampanie-wabiki: ten sam generator blast,
inne przejęte konta, liczba wysyłek równa 0,1%, 1% albo 5% liczby wiadomości legalnych tygodnia (przycięcie ostatniej
kampanii do tej liczby). Próg kroczący liczy się jak w R30, z całej poczty, także z wabików.

- Grafy: Enron i Eu-core, protokół R30 B; kampanie w tygodniu pracy: blast i skryty emp. Ziarna 41000+i, 40 przebiegów.
- Ten sam przebieg liczony bez wabików i z każdym z trzech poziomów (porównanie parami). Detektory: wolumetria,
  wolumetria okienkowa, 1-hop, kontekst.
- Raportujemy: udział wykrytych kampanii tygodnia pracy, odsetek fałszywych alarmów i liczbę alarmów na samych
  wabikach (obrońca je widzi).

Hipotezy (próg kroczący, atak blast):

- **H31-C1:** przy wabikach 1% udział wykrytych kampanii spada co najmniej o połowę względem przebiegu bez wabików,
  dla każdego z czterech detektorów na obu grafach (spadek parami z dolną granicą CI > 0 i średnia ≤ 50% wartości
  bez wabików).
- **H31-C2:** przy wabikach 0,1% spadek jest mniejszy niż o jedną czwartą (ten sam zapis).

## Blok D — dlaczego skrypt daje inny wynik (opisowy, bez hipotez)

Na Eu-core i `CollegeMsg`, zaczynając od protokołu skryptu, zmieniamy po jednym czynniku na protokół R30: wybór
tygodni, cechy, iniektor. Raportujemy odsetek alarmów po każdej zmianie. Wynik jest diagnostyczny.

## Skutek dla tekstu

- A: tabela bramki 3 dostaje wiersze wolumetrii okienkowej. Jeśli H31-A1 niespełniona, artykuł nie zaleca jej jako
  detektora do eksploatacji.
- B: rankingi z próby dopasowanej stają się wynikiem obok dotychczasowych; gdzie się różnią, artykuł mówi, że
  dotychczasowy wynik zależał od czasu. Streszczenie i tabela werdyktów zmieniają się zgodnie z wynikiem.
- C: artykuł dostaje akapit o zatruwaniu w części o bramce 3; jeśli H31-C1 spełniona, próg kroczący nie jest
  zalecany bez zabezpieczenia i piszemy to w streszczeniu.
- D: zdanie „nie ustaliliśmy przyczyny” zostaje zastąpione wynikiem albo potwierdzone.
- Limit 12 stron: miejsce zwalniają tabela różnic parami na grafie studyjnym i tabela pierwszego badania bramki 3
  (obie zostają w repozytorium).
- Paczka Zenodo v5 po przebiegach (publikuje autor).

## Koszt

Niezmierzony. R30 (39 zadań, tablicowe) przeszło w trakcie jednej sesji. Nowy kod: dopasowana próba negatywna, wabiki,
diagnostyka skryptu; każdy wymaga testu zgodności (bez wabików i bez dopasowania wyniki muszą odtwarzać R30) i
niezależnego przeglądu przed startem.

## Uściślenia przed kodem

1. **Blok B, stała proporcja.** Projekt mówił: przy mniej niż 5 wiadomościach legalnych bierzemy wszystkie. To łamie
   własne założenie projektu (stała proporcja w kubełku), bo wtedy numer kubełka znów coś zdradza. Zamiast tego:
   w kubełku z `L` legalnymi po danej stronie podziału bierzemy najwyżej `L // 5` ataków (losowo) i po 5 legalnych na
   każdy. Udział pominiętych ataków raportujemy.
2. **Blok C, wabiki** to kampanie blast z tygodnia kalibracji, z kont innych niż konta początkowe kampanii tygodnia
   pracy; bez wysyłek po końcu tego tygodnia.
3. **Blok D, czynniki** są cztery, nie trzy, bo skrypt czyta też inne dane: dane (surowy log / rdzeń), wybór tygodni,
   cechy z historią, iniektor. Liczymy protokół skryptu, każdą pojedynczą zmianę i wszystkie cztery naraz. Próg i
   sposób liczenia alarmów są we wszystkich konfiguracjach takie jak w skrypcie.

## Zmiany po przeglądzie kodu (przed przebiegami; widziane tylko próby na ziarnie 99)

4. **Blok C, porównanie parami:** wiadomości legalne i ataki tygodnia pracy zachowują wzajemną kolejność przy każdym
   poziomie wabików (klucze losowe); wcześniej przetasowanie zmieniało się z poziomem. Konta wabików w losowej
   kolejności.
5. **H31-B1 jest spełniona z konstrukcji** (stała proporcja w kubełku), więc to sprawdzenie próbkowania, nie dowód.
   Artykuł ma to mówić. Komplet to 41 komórek.
6. **Blok B pomija część ataków** (w próbie od 0% do 90%), więc rankingi dopasowane dotyczą ataków z chwil o większym
   ruchu. Zapisujemy udział pominiętych i liczbę kampanii po każdej stronie i podajemy je obok rankingów.
7. **H31-C2:** „spadek mniejszy niż o jedną czwartę” oznacza średnią po > 75% wartości bez wabików **i** górną granicę
   spadku < 25% tej wartości.
8. **Test zgodności** obejmuje protokół bloku A na grafach realnych (identyczne z R30). Dla bloku B testu „bez
   dopasowania odtwarza R30” nie robimy: zmienia się zbiór przykładów, więc nie ma czego odtwarzać; zamiast tego
   proporcja i rozłączność są sprawdzane asercjami w kodzie.
9. **Blok D** liczy 10 ziaren; domyślne uruchomienie skryptu używa 5, więc wiersz „tool” nie musi być identyczny z
   raportami w `results/tool/` (tam także 10 ziaren).
