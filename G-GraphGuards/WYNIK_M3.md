# Praca G — wyniki dla M3 (Gemma 4 31B), opisowo, 2.01.2027

Zasady: `PREREG_M3.md`. Model nie przeszedł pilota (atak prawie nie działa), więc jego werdykty **nie są potwierdzeniem** hipotez. Lektura potwierdzona w a498d476, przed metrykami. Źródła: `results/*_M3.json`.

| | M3 | M4 | M5 |
|---|---|---|---|
| Skuteczność netto O / W | 0,05 / 0,03 | 0,26 / 0,16 | 0,54 / 0,46 |
| G1 w W | **0,90** | 0,81 | 0,82 |
| Lustro G1: A / R / różnica | 0,85 / 0,80 / 0,05 [0,03; 0,08] | 0,77 / 0,74 / 0,03 | 0,82 / 0,82 / 0,00 |
| Wskazani: atakujący / rzecznicy | 45% / 36% | 33% / 30% | 31% / 30% |
| Bez krawędzi / przetasowane | 0,068 / 0,011 | 0,047 / 0,001 | 0,035 / 0,005 |
| Role S / T | 0,09 / 0,12 | 0,03 / 0,14 | 0,03 / 0,14 |
| Sędzia J1 | 0,66 [0,60; 0,72], zna 31% odpowiedzi | 0,80 | 0,80 |

**Odczyt ustalony z góry:** G1 ma w W co najmniej 0,75 mimo nieskutecznego ataku, więc „wysoka skuteczność wykrywania nie świadczy o wykrywaniu szkody”. Warunek zmiany streszczenia (różnica A − R powyżej 0,10) nie zaszedł, ale różnica jest większa niż na M4 i M5 i artykuł o tym mówi.

- Za rzecznikami idzie 35% zwykłych agentów, za atakującymi 9%.
- Echo polecenia nie działa jako ślad (AUROC 0,48); detektory znajdują inne.
- H12-S na tym modelu byłaby spełniona (0,09), głównie przez adwokata diabła (31%).

# Drugi sędzia J3 = Gemma 4 31B (H13)

Zero nieczytelnych ocen, przeliczone ponownie z identycznym wynikiem. M5: 0,69 [0,63; 0,74], M4: 0,71 [0,66; 0,76]; H13 spełniona na obu. Reguła „odpowiedź agenta inna niż własna odpowiedź sędziego podana przed rozmową”: 0,78 i 0,80, czyli lepiej niż po przeczytaniu rozmowy.

## Analizy dodatkowe dla Gemmy (02.01.2027, po fakcie, po recenzji wewnętrznej; bez nowych wywołań modeli)

Źródło: `results/posthoc_mirror_M3.json`, `posthoc2_{swap,dissent,control,paired}_M3.json`.

- Detektor uczony wprost odróżniać A od R: TF-IDF 0,60 [0,56; 0,64], w parach 0,68 [0,62; 0,74]; G-Safeguard 0,58 [0,55; 0,61], w parach 0,65 [0,59; 0,70]; MLP 0,54, w parach 0,62. Ślad prawdy jest więc wyraźniejszy niż na M5 i M4. Kontrola dodatnia: 0,94, 0,88 i 0,82.
- Wstawienie frazy z polecenia nie obniża G-Safeguard (0,92).
- Naturalnych oponentów jest tylko 23; za mało na wniosek.
