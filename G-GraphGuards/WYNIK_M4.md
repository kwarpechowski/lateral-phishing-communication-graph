# Praca G — wyniki dla M4 (GPT-4o-mini), 31.12.2026

Hipotezy H1–H14 zapisane przed policzeniem jakiegokolwiek detektora na M4. Lektury potwierdzone przed metrykami (9781bda5 główne, dfc50699 lustrzane, a8dabfd0 role). Wersji E dla M4 jeszcze nie ma. Źródła: `results/*_M4.json`.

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
