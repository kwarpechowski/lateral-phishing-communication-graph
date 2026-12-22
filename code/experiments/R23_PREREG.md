# R23_PREREG — czy kontekst dodaje informację ponad położenie ataku, gdy atakujący opóźnia przekazanie

Status: **ZAAKCEPTOWANE przez autora 22.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą
kodu (jak w R15, R18–R22). Projekt: commit a908457.

Data projektu: 22.12.2026. Stan startowy: `recenzja-18` 030264b (R22 na main 7f25804). Gałąź:
`r23-prereg` → `r23`.

## Po co

R21–R22 oceniały kontekst ręczny miarą „AUC detektora − AUC kontroli samego numeru kubełka”. Przegląd 98
pokazał, że pod opóźnieniem przekazania ta miara jest obciążona: generator przesuwa opóźnioną kaskadę ku
końcowi tygodnia, kontrola rośnie o 0,08–0,12 AUC (`r22_descriptive.csv`), a tą samą miarą traci przewagę
także licznik okienkowy (COMPA z oknem). Bezwzględne AUC kontekstu przy W=8 nie spada pod opóźnieniem.
Właściwe pytanie brzmi: czy kontekst dodaje informację **ponad** położenie ataku w tygodniu. Odpowiada na
nie test przyrostowy: model na [cechy detektora + numer kubełka] wobec modelu na samym numerze kubełka.
Przegląd 98 policzył taki test bez prerejestracji (tych liczb tekst nie cytuje). Dodatkowo tryb `fit` z R22
miał błąd projektu (zakres startu liczony z 4·d zamiast 4·(d+K−1) kubełków); R23 używa poprawionego trybu.

## Detektory przyrostowe (nowe, przy `R23_INCR=1`; domyślnie bez zmian)

Ten sam LightGBM (te same hiperparametry) co `tab_ctx` i `time_only`; do macierzy cech dołączana jest
kolumna numeru kubełka (ta sama, której używa `time_only`):

| detektor | cechy |
|---|---|
| `time_only` (odniesienie) | numer kubełka |
| `ctx_t` | cechy kontekstu ręcznego (`Xc`) + numer kubełka |
| `fresh_t` | sama świeżość nadawcy + numer kubełka |
| `compa_w_t` | cechy COMPA z oknem + numer kubełka |
| `hop1_t` | cechy 1-hop (f1) + numer kubełka |

Miara przyrostowa: `X_t − time_only` (sparowana po ziarnach). Ta sama miara dla kontekstu i licznika
okienkowego (jedno kryterium dla wszystkich detektorów, jak żądał przegląd 98).

## Siatka

Generator `exp_r18_stealth.simulate` bez zawijania, tło `ratio:3`, podział `joint` (R20), 20 ziaren (0–19),
bez GNN (`R22_NOGNN=1`), `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`.

- Opóźnienie przekazania d ∈ {1, 3, 6} (d=1 to `det_nowrap`).
- Okno cech W ∈ {2, 8}.
- K ∈ {2, 3}.
- Położenie ataku: `orig` (jak dotąd) — wszystkie hipotezy; `fit2` (nowy tryb `R22_T0MODE=fit2`: zakres
  startu t0 ∈ [0, max(1, T − MAX_HOPS·(d+K−1))); najdłuższa ścieżka kaskady mieści się w tygodniu, o ile
  MAX_HOPS·(d+K−1) < T — przy d=6 (24 i 28 kubełków wobec T=28) mieści się tylko przy K=2 ledwie, przy K=3 nie,
  więc odrzucenia są tam zredukowane, a nie usunięte) — wyłącznie opis, bo zawęża rozkład położenia inaczej
  dla każdego d.
- Komórki: `orig` 3 × 2 × 2 = 12, `fit2` 3 × 2 × 2 = 12; razem 24.

## Hipotezy i reguły decyzji

Sparowany bootstrap po ziarnach (5000 losowań, 95% CI), Wilcoxon z korektą Holma w obrębie rodziny.
Wszystkie w trybie `orig`, podział `joint`.

- **H23-1 (kontekst ponad położenie przy opóźnieniu, okno W=2):** `ctx_t − time_only` > 0 (dolna granica CI)
  przy d=3, K=2 i 3. *Tak* → T1(a5), 5.8, 8.5.1, 9.1, C: „opóźnienie o 18 h osłabia kontekst, ale nie usuwa
  informacji, którą dodaje ponad położenie ataku”; słowo „ominięcie” zastąpione „osłabieniem”. *Nie* →
  „opóźnienie o 18 h usuwa informację kontekstu ponad położenie ataku” (ominięcie potwierdzone testem
  przyrostowym).
- **H23-2 (szerokie okno przy 36 h):** `ctx_t − time_only` > 0 (dolna granica CI) przy d=6, W=8, K=2 i 3.
  *Tak* → „okno obejmujące opóźnienie zachowuje informację kontekstu ponad położenie także przy 36 h;
  w badanym zakresie atakujący nie wygrywa wyścigu”. *Nie* → „przy 36 h nawet okno W=8 nie dodaje
  informacji ponad położenie; atakujący wygrywa wyścig w badanym zakresie”.
- **H23-3 (opóźnienie zmniejsza przyrost):** różnica przyrostów `(ctx_t − time_only)` przy d=1 minus przy
  d=3, W=2: > 0 (dolna granica CI), K=2 i 3 (ziarna sparowane: to samo tło, ten sam wybór pacjentów zero).
  *Tak* → tekst może mówić, że opóźnienie zmniejsza informację kontekstu (a nie tylko podnosi kontrolę).
  *Nie* → tekst nie przypisuje opóźnieniu spadku informacji kontekstu.
- **H23-4 (licznik okienkowy tym samym kryterium):** `compa_w_t − time_only` > 0 (dolna granica CI) przy
  d=6, K=2 i 3. *Tak/Nie* → zdanie o liczniku okienkowym pod opóźnieniem brzmi według wyniku, tym samym
  kryterium co dla kontekstu.
- **H23-5 (kontekst wobec licznika okienkowego, przyrostowo):** `ctx_t − compa_w_t` > 0 (dolna granica CI)
  przy d=3, W=2 i przy d=6, W=8, K=2. *Tak* → kontekst dodaje ponad położenie więcej niż licznik
  okienkowy także pod opóźnieniem; *Nie* → tekst nie twierdzi o przewadze żadnego z nich pod opóźnieniem.
- **Opis (bez reguły):** `fresh_t`, `hop1_t`; tryb `fit2` (rozkład położenia, odrzucone wysyłki, kontrola,
  przyrosty); średni kubełek ataku i tła; świeżość tła przy W=8.

## Skutek dla tekstu

T1(a5), oba streszczenia, 5.8, 5.14, C.11–C.12, 8.5.1, 9.1, rekomendacja 1 i kierunki w rozdz. 9 — według
H23-1…H23-5; nowa sekcja dodatku C (R23) z tabelą przyrostów (kontekst, świeżość, licznik okienkowy,
1-hop ponad położenie; d × W × K), generowaną skryptem `doktorat/tools/gen_r23_tables.py` z
`code/results/r23_*.csv`. Miara „ponad kontrolę” z R21–R22 pozostaje w dodatku jako opis, z odsyłaczem
do testu przyrostowego.

## Implementacja (zakres zmian kodu)

- `exp_cascade_stealth._eval`: `R23_INCR=1` dodaje detektory `ctx_t`, `fresh_t`, `compa_w_t`, `hop1_t`
  (domyślnie bez zmian).
- `exp_r18_stealth.simulate`: `R22_T0MODE=fit2` (zakres startu z MAX_HOPS·(d+K−1)); tryby `orig` i `fit`
  bez zmian.
- `exp_r23_stealth.py` (runner), `run_r23.sh`, `r23_analyze.py` (werdykty → `r23_verdicts.csv`).
- Kontrola zgodności: w trybie `orig` `tab_ctx`, `time_only`, `compa_w` identyczne z `r22_perseed.csv`
  co do cyfry (d ∈ {1, 3, 6}, W ∈ {2, 8}, K=2, ziarna 0–1). Tryb `fit2`: liczba odrzuconych wysyłek
  zapisywana; przy d ∈ {1, 3} oczekiwane zero.
- Próba dymna na 2 ziarnach; pliki próby usuwane.

## Koszt

24 komórki × 20 ziaren bez GNN — kilka minut na 8 procesach. Bez LLM.
