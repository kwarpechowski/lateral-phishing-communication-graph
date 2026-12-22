# R23 — wyniki (prerejestracja `code/experiments/R23_PREREG.md`, zaakceptowana db729c8; kod 0a624db)

Przebiegi: 22.12.2026, 24 komórki, 20 ziaren, `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`,
bez GNN. Pliki: `r23_perseed.csv`, `r23_diag.csv`, `r23_verdicts.csv`, `r23_summary.csv`, `r23_increments.csv`
(skrypt `experiments/r23_analyze.py`). Miara: przyrost AUC ponad samo położenie ataku, `X_t − time_only`
(X_t = cechy detektora + numer kubełka), podział joint, tryb `orig`.

## Werdykty (`r23_verdicts.csv`)

| hipoteza | wynik |
|---|---|
| H23-1 kontekst ponad położenie przy opóźnieniu 18 h, W=2 | spełniona: +0,04 [0,01; 0,06] (K=2), +0,05 [0,03; 0,07] (K=3) |
| H23-2 kontekst ponad położenie przy 36 h, W=8 | częściowo: +0,06 [0,03; 0,08] (K=2) spełniona; +0,02 [−0,00; 0,04] (K=3) niespełniona |
| H23-3 opóźnienie zmniejsza przyrost kontekstu (d=1 − d=3, W=2) | spełniona: +0,21 [0,18; 0,24] (K=2), +0,09 [0,05; 0,13] (K=3) |
| H23-4 licznik okienkowy ponad położenie przy 36 h | spełniona: +0,06 [0,03; 0,08] (K=2), +0,07 [0,05; 0,08] (K=3) |
| H23-5 kontekst ponad licznik okienkowy, przyrostowo | niespełniona: d=3, W=2: −0,03 [−0,06; −0,00] (licznik lepszy); d=6, W=8: −0,00 [−0,03; 0,03] |

## Najważniejsze liczby (`r23_increments.csv`, `r23_summary.csv`)

- Bez opóźnienia (d=1, W=2): kontekst dodaje ponad położenie +0,24, sama świeżość +0,24, licznik okienkowy
  +0,09; kontekst wyprzedza licznik o +0,15 [0,12; 0,18] (K=2).
- Opóźnienie 18 h (W=2): kontekst +0,04, świeżość ±0,00, licznik okienkowy +0,07.
- Szerokie okno (W=8): kontekst +0,08 (d=3) i +0,06 (d=6) przy K=2, na poziomie licznika okienkowego
  (+0,07 i +0,06); przy K=3 licznik okienkowy jest lepszy (d=6: −0,05 [−0,07; −0,02]).
- Tryb `fit2`: zero odrzuconych wysyłek przy d ∈ {1, 3}; przy d=6 odrzucenia zredukowane (3,9 przy K=2), przy
  K=3 nie (82,3), zgodnie z prerejestracją. Kontrola numeru kubełka jest w `fit2` wysoka także przy d=1
  (0,64 i 0,71), bo tryb zawęża rozkład startu.

## Skutek dla tekstu (według reguł prerejestracji)

- H23-1 *Tak* → „ominięcie” zastąpione „osłabieniem”: opóźnienie o 18 h osłabia kontekst, ale nie usuwa
  informacji, którą dodaje ponad położenie ataku.
- H23-2 częściowo → przy 36 h okno W=8 zachowuje informację kontekstu ponad położenie przy K=2, przy K=3 nie.
- H23-3 *Tak* → opóźnienie zmniejsza informację kontekstu (z +0,24 do +0,04 przy K=2), a nie tylko podnosi
  kontrolę.
- H23-4 *Tak* → licznik okienkowy dodaje informację ponad położenie także przy 36 h (+0,06–0,07).
- H23-5 *Nie* → tekst nie twierdzi o przewadze kontekstu nad licznikiem okienkowym pod opóźnieniem (przy 18 h
  i W=2 licznik jest lepszy); przewaga kontekstu (+0,15) zachodzi tylko bez opóźnienia.
