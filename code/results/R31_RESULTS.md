# R31 — wyniki

Prerejestracja `experiments/R31_PREREG.md` (24d8cb9, zmiany p. 4–9 w 1713ed9), kod 1713ed9, 29.12.2026.
65 zadań; pliki: `r31_{a_syn,a_real,b,c,d}*summary.csv`, `r31_c_drops.csv`, `r31_verdicts.csv`, `r31_parts/`.

**Odstępstwo po starcie.** Dwa zadania bloku B przerwały się na ziarnie, w którym po dopasowaniu strona testowa była
pusta. Poprawka w `_auc_rows` zapisuje wtedy puste AUC; dokończono pozostałe ziarna. Ukończonych wyników nie zmienia.
Dwie komórki mają 19 z 20 ziaren.

| Hipoteza | Spełniona | Liczby |
|---|---|---|
| H31-A1 (wolumetria okienkowa trzyma budżet, grafy realne) | tak | Enron 0,67–1,01; Eu-core 0,80–1,07 |
| H31-A2 (to samo, graf studyjny, tło 600) | tak | 0,98–1,62 |
| H31-B1 (kontrola czasu w 0,5 ± 0,1) | nierozstrzygnięta | 39/39 pełnych komórek ma dokładnie 0,5; z konstrukcji |
| H31-B2 (wolumetria pierwsza w ≥ 12 z 14) | nierozstrzygnięta | 13/13 pełnych komórek |
| H31-B3 (naśladowanie: wolumetria > kontekst) | tak | +0,11; +0,13; +0,08 |
| H31-B4 (emp2: 1-hop > wolumetria, K ≥ 2) | tak | +0,15 do +0,19 |
| H31-C1 (wabiki 1% obniżają wykrywanie o połowę) | NIE | spadki rzędu 0,00–0,02 |
| H31-C2 (wabiki 0,1%: spadek < 1/4) | tak | bez zmian |

## Co z tego wynika

- **Wolumetria okienkowa przechodzi bramkę 3** na obu grafach realnych i na grafie studyjnym (tło 60 i 600, próg
  kroczący).
- **Wykrywa dużo więcej kampanii skrytych niż pozostałe, ale tylko o regularnym tempie:** przy det 0,49 (Enron) i
  0,29 (Eu-core) wobec najwyżej 0,11 innych; przy emp 0,03–0,04. Wniosek „kampanie skryte pozostają w większości
  niewykryte, najwyżej 9%” w tej ogólności nie obowiązuje.
- **Kontekst nie trzyma budżetu na Enronie w nowym losowaniu:** 1,15–3,36 (w R30 0,97–1,52). Rozkład ma długi ogon
  (pojedyncze przebiegi do 15 na 1000). **H30-B2 nie powtórzyła się.** Zwykła wolumetria trzyma budżet w obu
  losowaniach.
- **Rankingi nie wynikają z czasu.** Przy próbie dopasowanej wolumetria jest pierwsza we wszystkich pełnych
  komórkach grafów realnych, przewaga nad kontekstem przy naśladowaniu zostaje (+0,08 do +0,13), a na grafie studyjnym
  przewaga 1-hop zostaje. Atak w rytmie konta: wszystkie detektory 0,49–0,63.
- **Proste wabiki nie zatruwają progu:** wykrywanie prawie się nie zmienia; przy 5% odsetek alarmów nieco spada. To
  atakujący bez znajomości modelu i z wysyłkami typu blast; nie wyklucza atakującego, który celowo tworzy wiadomości o
  wysokim wyniku.
- **Rozbieżność ze skryptem** (diagnostyka, 10 ziaren): na Eu-core kontekst przechodzi po zmianie samych cech i
  historii albo po zmianie wszystkich czterech czynników; żadna inna pojedyncza zmiana tego nie daje. Cechy 1-hop
  przechodzą dopiero przy wszystkich czterech.

## Ograniczenia

- Blok B pomija od 0% do 88% ataków (najwięcej przy masowej wysyłce i blast), więc rankingi dopasowane dotyczą chwil
  o większym ruchu; w części komórek test ma kilka ataków.
- Blok A przy progu stałym: wolumetria okienkowa nie trzyma budżetu na Eu-core (do 2,87) ani na grafie studyjnym.
- College w bloku A nie liczony.
