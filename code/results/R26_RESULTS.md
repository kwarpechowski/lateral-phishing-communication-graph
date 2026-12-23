# R26 — wyniki (prerejestracja `code/experiments/R26_PREREG.md`, zaakceptowana 6729f8b)

Przebiegi: 23.12.2026, 280 plików, 0 błędów. Pliki: `r26_perseed.csv`, `r26_summary.csv`, `r26_verdicts.csv`.

## Werdykt: PORAŻKA (reguła stopu)

| Hipoteza | Spełniona | Opis (P − B0, budżet 1/1000 legalnych) |
|---|---|---|
| H26-1 (kaskada domyślna ≥ +0,10) | nie | **−0,26** [−0,33; −0,19] |
| H26-2 (skryty blast ≥ +0,10) | nie | **−0,17** [−0,23; −0,11] |
| H26-3 (K = 3 > 0) | nie | −0,02 [−0,08; 0,03] |
| H26-4 | nie liczona | P − B0 nigdzie dodatnie na grafie studyjnym |
| H26-5 (SNAP) | 1 z 4 | tylko `Eu-core` skryty (+0,08); `CollegeMsg` blast 0 (sufit 0,98) |
| H26-6 (kontrola ≤ 0,02) | nie | losowy wynik +0,02…+0,04: grupowanie samo daje drobny zysk |

Przy równym nakładzie analityka ocena pojedynczych wiadomości jest lepsza niż łączenie ich w przypadki.
Metody nie włączamy do artykułu; parametrów nie zmieniamy.

## Obserwacja uboczna (opisowa, poza hipotezami) — dotyczy R25 i tabeli alarmów

B0 w tym protokole (trening na osobnej symulacji, test na pełnych kampaniach) wykrywa dużo więcej niż w R25
(`joint`, kampanie obcięte do ofiar testowych): kaskada domyślna 0,76 (baza: sama wolumetria 0,68) wobec 0,35;
skryty blast 0,45 (0,24) wobec 0,04; K = 3 0,17 (0,10) wobec ≤ 0,03. Kontrola numeru kubełka daje 0,005–0,02,
więc to nie przeciek czasu. Protokoły różnią się też bazą detektora, więc liczby nie są wprost porównywalne.
Wniosek: niskie udziały z R25 w dużej części wynikają z obcięcia kampanii testowych, a nie tylko z usunięcia
przecieku. Zdania „przy K ≤ 3 nikt nie przekracza 3% kampanii” (artykuł A i teza T1 rozprawy) są przez to
zbyt pesymistyczne.
