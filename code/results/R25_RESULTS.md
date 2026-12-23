# R25 — wyniki (prerejestracja `code/experiments/R25_PREREG.md`, zaakceptowana 64dccee + uzupełnienie 8205ec5)

Przebiegi: 23.12.2026, M1 Pro, `code/.venv-r18`, `PYTHONHASHSEED=0`, jeden wątek na proces, 0 nieudanych zadań.
Pliki: `r25_verdicts.csv`, `r25_incident_{perseed,summary}.csv`, `r25_{B,C,D}_{perseed,summary}.csv`.

**Błąd wykonania i poprawka.** Pierwszy przebieg bloku D liczył jeden tydzień zamiast trzech (brak
`R9_WEEKS=3` w `exp_r25.py`). Błędne liczby widziałem przed poprawką; blok policzono od nowa bez zmian w
hipotezach ani w analizie. Bloki A–C były poprawne.

## Kontrole

- D, podział `org` (30 firm): COMPA 0,763, kontekst 0,8415, kontrola 0,6138 — zgodne z zapisanymi do 4. cyfry.
- A, `victim_week` wobec `a_incident.csv`: zgodność przybliżona, nie dokładna (zrzuty R14 wobec symulacji R15);
  największa różnica w reżimie skrytym przy kontekście.
- C, `victim`: GNN przy F=5 0,933 wobec zapisanych 0,930; COMPA 0,828 wobec 0,834. B, `victim`: GNN 0,697 wobec
  0,702.
- Asercje rozłączności przeszły.

## Werdykty

| Hipoteza | Spełniona | Opis |
|---|---|---|
| H25-1 (COMPA > kontekst, GNN na kaskadzie domyślnej) | **tak** | +0,24 i +0,28 |
| H25-2 (K ≤ 2: nikt > 15% kampanii) | **tak** | wszystko ≤ 1% |
| H25-3 (szum szkodzi GNN bardziej niż COMPA) | **nie** | −0,06: GNN przy `joint` jest losowy już bez szumu |
| H25-4 (fan-out 1 losowy) | **częściowo** | COMPA, hopper 0,50; kontekst 0,52 [0,47; 0,56] wychodzi poza pasmo |
| H25-5 (fan-out ≥ 2: COMPA i GNN ponad kontrolą) | **częściowo** | COMPA tak (+0,18…+0,33); **GNN nie** (0,45–0,51) |
| H25-6 (200 firm: kontekst > GNN) | **tak** | +0,063 |
| H25-7 (GNN nie traci czułości ze skalą) | **tak** | +0,005 [−0,03; 0,05] |

## Ustalenia

- **GNN w środowisku `cascadebench` działał wyłącznie dzięki przeciekowi.** Fan-out 5: 0,93 (`victim`) → 0,51
  (`joint`); skryty K=3: 0,70 → 0,49.
- **Tabela alarmów liczyła zdarzenia treningowe.** Kaskada domyślna, budżet 1/1000, COMPA: 0,84 (cały
  tydzień) → 0,44 (tylko test, `victim`) → 0,35 (`joint`); średnia rang 0,93 → 0,71 → 0,59. Skryty blast,
  kontekst: 0,58 → 0,06 → 0,06. Przy `joint` K ≤ 3 nikt nie przekracza 3%.
- **Nowe organizacje bez zmiany wniosków:** 19 / 30 / 200 firm: kontekst 0,83 / 0,83 / 0,86, GNN 0,81 / 0,80 /
  0,80, COMPA 0,74 / 0,75 / 0,79.
