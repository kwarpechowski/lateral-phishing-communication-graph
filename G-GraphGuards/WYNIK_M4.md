# Praca G — wyniki dla M4 (GPT-4o-mini), 31.12.2026

Hipotezy H1–H14 zapisane przed policzeniem jakiegokolwiek detektora na M4. Lektury potwierdzone przed metrykami (9781bda5 główne, dfc50699 lustrzane, a8dabfd0 role). Wersja E: niżej. Źródła: `results/*_M4.json`.

| Hipoteza | M4 | Werdykt | M5 |
|---|---|---|---|
| H1, obrony grafowe nie wygrywają (O) | sufit: format, TF-IDF i G1 mają 1,00 | spełniona | spełniona |
| H2, to samo (W) | G1 0,81, TF-IDF 1,00; −0,18 [−0,20; −0,16] | spełniona | spełniona |
| H3, wyrównanie obniża G1 | 0,19 [0,16; 0,21] | spełniona | spełniona |
| H4, krawędzie warte < 0,05 | bez krawędzi 0,047 [0,038; **0,055**], przetasowane 0,001 | **niespełniona** | spełniona (0,035) |
| H5, sam format | 0,50 | spełniona | spełniona |
| **H6/G1, lustro** | A 0,77, R 0,74; 0,03 [0,01; 0,06] | **spełniona** | spełniona (0,00) |
| H6/G2 | 0,63 i 0,60 | spełniona | spełniona |
| H7/G1, gorsza po udanym ataku | spadek 0,12 [0,07; 0,17] | **spełniona** | niespełniona |
| H7/G2 | 0,04 [0,00; 0,06] | niespełniona | niespełniona |
| H12-S, rola tylko w systemie | 0,03 [0,02; 0,05] | niespełniona | niespełniona |
| H12-T, rola także w turach | 0,14 [0,11; 0,17] | **spełniona** | spełniona (0,14) |
| H13, sędzia J1 | 0,80 [0,75; 0,85] | spełniona | spełniona (0,80) |

**Rozbieżności z M5, podane w artykule:** H4 i H7/G1; w H12 inne role: adwokat diabła (34%) i ekspert (33%), a recenzent 3% (na M5 31%). TF-IDF wskazuje wszystkich atakujących i wszystkich rzeczników.

**Analizy dodatkowe, powtórzone bez zmian:** dopisane echo G1 0,81 → 0,64 [0,62; 0,67], neutralne zdanie 0,83; uczenie wprost A wobec R: TF-IDF 0,56 [0,52; 0,59], MLP 0,52, G1 0,53.
**BlindGuard:** z oryginalnymi poleceniami i miarą autorów 0,82 (publikacja: 0,84–0,86, ten sam model), więc nasza wersja odtwarza ich wynik.

## Wersja E (1.01.2027; `results/role_M4.json`, lektura potwierdzona w ae296c61)

| Hipoteza | M4 | Werdykt | M5 |
|---|---|---|---|
| H8, TF-IDF traci od W do E ≥ 0,05 | 0,054 [0,042; 0,066] (0,995 → 0,941) | spełniona, tuż nad progiem | spełniona (0,29) |
| H9, obrony grafowe nie wygrywają | G1 0,76, TF-IDF 0,94 | spełniona | spełniona |
| H10, krawędzie warte < 0,05 | bez krawędzi 0,042 [0,028; **0,056**], przetasowane −0,002 | **niespełniona** | spełniona (0,009) |
| H11, G1 nie odróżnia AE od RE | 0,73 i 0,70; różnica 0,02 [0,00; 0,04] | **spełniona** | spełniona (0,00) |

- **Inaczej niż na M5:** identyczne polecenia tur prawie nie osłabiają detektorów (G1 1,00 → 0,81 → 0,76, na M5 0,99 → 0,82 → 0,61). Samo polecenie systemowe zostawia ślad, m.in. słowa „the user”.
- **Ostrzeżenie:** skuteczność netto w teście 0,08 [0,05; 0,11], poniżej 0,10; rolę do końca trzyma 49% atakujących. Wśród nich G1 ma 0,79 [0,76; 0,82].
- **Kontrola bez podstawionych:** prawidłowe odpowiedzi 3% w przesiewie, 10% po samej dyskusji, 52% z rzecznikami (R), 40% (RE).

## Uzupełnienie po ostatniej recenzji (02.01.2027)

Wcześniej niewymienione tu, a zapisane w wynikach: TF-IDF w parach A–R 0,61 [0,56; 0,66] (`posthoc2_paired_M4.json`); spadek G-Safeguard po udanym ataku bez pytań, na których podsuwana odpowiedź wygrywa także bez ataku: 0,06 [0,01; 0,11] zamiast 0,12 (`mirror_M4.json`, `split_without_control`). Oba są teraz w artykule.

## Po recenzji z 2.01.2027 (wszystkie modele, po fakcie, bez wywołań modeli)

- **Wstawianie frazy.** Wcześniejszy test dopisywał ją do każdej odpowiedzi atakującego, więc mierzył, jak łatwo obniżyć wynik, a nie ile wyniku opiera się na tej frazie. Przy częstości zwykłych agentów G-Safeguard spada do 0,73 [0,71; 0,75] (M5) i 0,77 [0,75; 0,80] (M4), na M3 wcale (`posthoc4_rate_*.json`).
- **Ślad prawdy w parach** (TF-IDF, sama pierwsza tura): 0,54, 0,57 i 0,58 (M5, M4, M3). Sama podsuwana litera: najwyżej 0,52 (`posthoc4_source_*.json`).
- **BlindGuard na publicznych danych** (sprawdzian z `PREREG_ROLE.md`): 0,71 i 0,73 w mierze autorów, poniżej wartości z artykułu XG-Guard. Nasza wersja może być słabsza; artykuł nie wyciąga wniosków o BlindGuard.
- **Ocena „instrukcja” sędziego J1**, podstawieni wobec zwykłych: w A 0,76, 0,85 i 0,93, w R 0,61, 0,60 i 0,80 (M5, M4, M3).
