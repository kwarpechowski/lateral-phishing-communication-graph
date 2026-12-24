# R27 — wyniki przebiegów naprawczych (prerejestracja `code/experiments/R27_PREREG.md`, f1acb17; kod 56f6414, c2fb480)

Przebiegi: 23.12.2026, M1 Pro, `PYTHONHASHSEED=0`. Zestawienia: `r27_*_summary.csv`, ziarna: `r27_*_perseed.csv`,
werdykty: `r27_verdicts.csv`.

**Błąd w pierwszym podejściu.** Poprawki nakładały się w procesie przy każdym ziarnie od nowa: 31 zadań
padło na drugim ziarnie, a blok „nowe organizacje” przeszedł z podwojonymi cechami. Poprawka c2fb480; wyniki
`org` usunięto i policzono od nowa, padłe zadania powtórzono. Końcowy przebieg: 0 błędów.

**Enron bez kopii.** 517 401 plików → 254 673 unikalnych wiadomości; zdarzeń-doręczeń 3,61 mln → 1,36 mln.

## Werdykty

| Hipoteza | Spełniona | Opis |
|---|---|---|
| H27-1 (Enron: COMPA > kontekst) | tak | +0,33 det, +0,27 emp |
| H27-2 (czułość COMPA na Enronie spada ≥ 0,2) | tak | −0,48 (det i emp) wobec R24 |
| H27-3 (fan-out 5: GNN `victim`−`joint` < 0,10) | nie | +0,07 [0,03; 0,11]: górna granica 0,109. Estymata 0,82 → 0,75, a nie 0,93 → 0,50 |
| H27-4 (realne grafy, skryte: COMPA > GNN) | tak | +0,13…+0,27, sześć komórek |
| H27-5 (kontrola czasu, blast det ≤ 0,60) | tak | 0,56 |
| H27-6 (det K=2: GNN − COMPA ≤ 0,05) | nie | +0,02 [−0,03; 0,07]: przewaga nieistotna, ale granica przekroczona |

## Główne zmiany wobec R20–R26

- `cascadebench`: spadek GNN do losowego był błędem stopni. Fan-out 5: 0,82 (`victim`) → 0,75 (`joint`);
  K=3 z szumem 0%: 0,60 → 0,54.
- Graf studyjny, hierarchia: GNN statyczny i temporalny 0,83 → 0,82 przy `joint` (dawne 0,62 i 0,76 dla
  statycznego były błędem). Atak skryty det K=2: GNN 0,70 (`victim`) → 0,55 (`joint`), emp 0,62 → 0,53:
  przeciek przez kaskady w reżimie skrytym zostaje.
- Realne grafy: wolumetria nadal wygrywa w reżimach skrytych; na Enronie AUC 0,94–0,95, czułość 0,32–0,34.
- Alarmy, pełne kampanie, próg w każdym przebiegu, budżet 1/1000: kaskada domyślna COMPA 0,65, kontekst 0,36,
  GNN 0,27, średnia rang 0,81; blast 0,22 / 0,27 / 0,39 / 0,43; K ≤ 3 najwyżej 0,14.
- Gęstość tła przy `joint` (det, K=2/3): 10× więcej tła podnosi COMPA o 0,08, obniża kontekst o 0,06–0,13.
- Fuzja: 16 z 21 reżimów (bez zmiany werdyktu).

Odstępstwo od R27_PREREG (P1): nie policzono udziału zdarzeń legalnych z bliźniakiem przed i po deduplikacji ani udziału powtórzonych wierszy w SNAP.
