# R30 — wyniki

Prerejestracja `experiments/R30_PREREG.md` (831dd0a, zmiany p. 8–13 w 58ff356), kod 58ff356, 29.12.2026.
39 zadań, 1220 plików częściowych, bez błędów. Pliki: `r30_{a,b}_summary.csv`, `r30_{c,c3}_summary.csv`,
`r30_verdicts.csv`, `r30_parts/`.

| Hipoteza | Spełniona | Liczby |
|---|---|---|
| H30-A1 (1-hop trzyma budżet, tło 60) | NIE | 0,44–0,76 na 1000; poniżej pasma tylko kaskada domyślna |
| H30-A2 (kontekst, tło 600) | tak | 0,51–0,70 |
| H30-A3 (wolumetria, tło 600) | tak | 1,01–1,35 |
| H30-B1 (wolumetria, grafy realne) | tak | Enron 1,02–1,60; Eu-core 0,91–1,29 |
| H30-B2 (kontekst, grafy realne) | tak | Enron 0,97–1,52; Eu-core 1,05–1,33 |
| H30-B3 (nikt nie wykrywa > 50% kampanii skrytych) | tak | najwyższa górna granica 0,119 |
| H30-C1 (masowa wysyłka: wolumetria > kontekst) | tak | +0,22 (Enron), +0,41 (Eu-core), +0,18 (College) |
| H30-C2 (naśladowanie odbiorców i tempa: przewaga < 0,05) | NIE | +0,08; +0,20; +0,06 |
| H30-C3 (w rytmie: przewaga 1-hop nad wolumetrią < 0,05) | NIE | średnie od −0,03 do +0,02; górne granice 0,045–0,071 |

Próg kroczący we wszystkich hipotezach A i B. Lepsza wolumetria w C1 i C2 to zawsze okienkowa (`compa_w`).

## Co z tego wynika

- **Wniosek „tylko kontekst trzyma budżet” pada.** Na grafie studyjnym przy tle 600 (ok. 17 oczekiwanych alarmów
  zamiast 1,7) przy progu kroczącym trzymają go wszystkie trzy detektory: wolumetria 1,01–1,35 (93–100% pojedynczych
  przebiegów w paśmie), 1-hop 0,52–0,65, kontekst 0,51–0,70. Przy stałym progu trzyma tylko wolumetria (0,98–1,61).
  Werdykt przy tle 60 był w granicach błędu.
- **Na grafach realnych próg kroczący działa dla wszystkich trzech detektorów** (Enron i Eu-core). Stary werdykt
  skryptu `code/tool` („tylko wolumetria”) nie powtórzył się w kodzie artykułu; to inna implementacja (okno sześciu
  najbardziej ruchliwych tygodni, inny iniektor).
- **Budżet da się utrzymać, wykrywanie jest słabe:** kampanie skryte najwyżej ok. 12% (górna granica).
- **Masowa wysyłka przy rzadkim przekazywaniu:** wolumetria okienkowa 0,83–0,94 AUC przy p = 0,01, kontekst 0,53–0,73.
- **Naśladowanie odbiorców i tempa** zmniejsza przewagę wolumetrii nad kontekstem, ale jej nie usuwa. Kontrola samego
  czasu ma tu 0,79–0,84, więc bramka 1 nie przechodzi i te liczby zawierają czas.
- **Atak w rytmie konta:** przewaga cech 1-hop nad wolumetrią znika (było 0,14–0,18 przy det, 0,10–0,12 przy emp);
  wszystkie detektory mają 0,50–0,60, a kontrola czasu 0,59–0,71, czyli więcej niż którykolwiek. Formalnie H30-C3
  niespełniona, bo górne granice przekraczają 0,05 w części komórek.

## Ograniczenia i odstępstwa

- Blok B: przebiegi bez ataku w treningu pominięte (Enron adaptacyjny 34/40, College 38–39/40). Różnych okien:
  Enron 27–31, Eu-core 27, College 5 (College opisowo).
- Wariant adaptacyjny na Enronie ma średnio ok. 6 wysyłek ataku w tygodniu pracy.
- C3: atakujący zawsze w rytmie (0,89–0,91 wobec 0,78 ruchu legalnego), więc bit rytmu zmienia kierunek, a nie znika.
  Dużo wysyłek wypada poza tydzień (przy K bez limitu ok. połowy); przy K = 1 zostaje ok. 5–6 ataków w teście.
- Blok A przy tle 600 zmienia też pulę odstępów emp, a więc i harmonogram ataku.
- Tylko detektory tablicowe. Hipotezy powstały po obejrzeniu R29 i wyników skryptu na dwóch grafach.
