# R32 — wyniki (powtórzenie głównego zalecenia)

Prerejestracja `experiments/R32_PREREG.md` (2b59c76d), kod b2c9a7fa, 30.12.2026. 40 zadań, 1600 plików częściowych, bez
błędów. Pliki: `r32_{summary,holds,pooled,verdicts}.csv`, `r32_parts/`.

| Hipoteza | Spełniona | Liczby |
|---|---|---|
| H32-1 (wolumetria okienkowa trzyma budżet w 10 z 10) | **NIE** | 7/10: Eu-core 5/5, Enron 2/5 |
| H32-2 (wykrywa o ≥ 0,10 więcej kampanii skrytych det) | tak | Enron 0,44–0,54 wobec ≤ 0,14; Eu-core 0,26–0,31 wobec ≤ 0,04 |

Losowania trzymające budżet (próg kroczący, z 10): wolumetria 9, cechy 1-hop 8, wolumetria okienkowa 7, kontekst 7.
**Żaden detektor nie trzyma go we wszystkich.**

## Skutek ustalony w prerejestracji

7 z 10 lub mniej: **zalecenie wolumetrii okienkowej jako detektora trzymającego budżet zostaje wycofane** ze
streszczenia, tabeli zaleceń i wniosków. Nie zastępujemy go innym detektorem wybranym po wyniku.

## Gdzie wypadły (opisowo)

- Wolumetria okienkowa: tylko Enron, losowania 1, 4 i 5, **po niskiej stronie** (0,46–0,50 przy granicy 0,5), czyli
  alarmuje za rzadko; wynika to z reżimu skrytego det (średnio z 200 przebiegów 0,50). Nigdy nie przekroczyła 2.
  Odczyt jednostronny („najwyżej dwukrotność budżetu”) jest post hoc i nie zmienia werdyktu.
- Wolumetria: Enron, losowanie 5 (2,04). Kontekst: Enron, 1, 4, 5 (do 3,09). Cechy 1-hop: Enron, 3 i 4 (do 2,48).
- Na Eu-core wszystkie cztery detektory trzymają budżet we wszystkich pięciu losowaniach.
- Pojedyncze przebiegi wolumetrii okienkowej w paśmie: od 30% do 97%.
- Wykrywanie przy nieregularnym tempie: 1–4%.

## Ograniczenie

Okna tygodni pochodzą z tej samej puli co w R30 i R31, więc losowania nie są niezależne co do ruchu w korpusie.
