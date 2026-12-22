# R21_PREREG — co niesie przewagę kontekstu ręcznego i czy atakujący ją omija

Status: **ZAAKCEPTOWANE przez autora 22.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą
kodu (jak w R15, R18–R20). Projekt: commit f986a01.

Data projektu: 22.12.2026. Stan startowy: main `c2cad8e`. Gałąź: `r21-prereg` → `r21`.

## Po co

Przegląd krytyczny 96 odtworzył uprząż skrytą (wyniki co do cyfry z tab. 5.3 i tab. C.19) i trenował ten sam
LightGBM na podzbiorach cech kontekstu z `exp_cascade._features` (burst, świeżość nadawcy, propagacja).
W harmonogramie det przewagę kontekstu ręcznego niosła prawie wyłącznie jednobitowa świeżość nadawcy
(`sender_recency`: nadawca odebrał coś w oknie W=2 kubełków przed wysyłką), a nie burst wśród sąsiadów ofiary
(„odbiorcza fala”). W det nosiciel wysyła w kubełkach tu+1, tu+2, … po zakażeniu (`raw = rel + 1 + sent`),
więc świeżość jest u nosicieli równa 1 z konstrukcji, a opóźnienie przekazania wybiera atakujący.

Tych liczb nie ma w plikach wyników i nie były prerejestrowane, więc tekst ich nie cytuje. R21 mierzy to
samo jawnie i dodaje atakującego, który opóźnia przekazanie poza okno cech.

## R21-A — ablacja cech kontekstu (uprząż skryta grafu studyjnego)

Model: ten sam LightGBM co `tab_ctx`, te same hiperparametry, ten sam podział i ziarna; zmienia się tylko
zestaw kolumn macierzy `Xc` = f1 + [burst, recency, prop], gdzie f1 = [s_in_contacts, rhythm, deg_v, deg_s]:

| wariant | kolumny |
|---|---|
| `tab_ctx` (odniesienie) | f1 + burst + recency + prop |
| `ctx_nofresh` | f1 + burst + prop |
| `ctx_nowave` | f1 + recency |
| `fresh_bit` | sam `recency` (jedna kolumna, bez f1) |
| `tab_1hop` | f1 (jak dotąd) |

Siatka: harmonogramy det i emp (generator dotychczasowy, jak tab. 5.3) oraz emp2 (R18, tło ×3);
K ∈ {1, 2, 3, 5}; podziały `victim` i `joint` (R20); 20 ziaren (0–19). Do tego `time_only` i `compa` jako
odniesienia. Zapisywany też odsetek zdarzeń ze świeżością = 1 osobno dla ataku i tła w tygodniu ataku.

## R21-B — atakujący opóźniający przekazanie

Nowe harmonogramy w `exp_r18_stealth.simulate` (bez zawijania, jak `det_nowrap`; wysyłka za końcem
tygodnia ataku odrzucana, liczba odrzuconych zapisywana):

- `det_d3`: `raw = rel + 3 + sent` (pierwsza wysyłka 3 kubełki po zakażeniu, czyli tuż poza oknem W=2),
- `det_d6`: `raw = rel + 6 + sent`.

Tło `ratio:3` (liczone względem ataku det tego samego ziarna i K, jak w R18-B). K ∈ {1, 2, 3}; podziały
`victim` i `joint`; 20 ziaren. Detektory: `tab_ctx`, `ctx_nowave`, `ctx_nofresh`, `fresh_bit`, `time_only`,
`compa`, `compa_w` (R19-B), `gnn_temporal`.

Odniesienie bez opóźnienia: `det_nowrap` przy tym samym tle (`ratio:3`), te same K i podziały — żeby
porównanie nie mieszało opóźnienia z zawijaniem ani z generatorem tła.

## R21-C — obrońca z szerszym oknem (opis, bez reguły)

`det_d6`, K ∈ {2, 3}, podział `joint`, okno cech kontekstu W=6 zamiast 2 (zmienna środowiskowa
`R21_WINDOW`, czytana tylko przez cechy burst/recency/prop; domyślnie 2, czyli bez zmian). Pokazuje, czy
obrońca odzyskuje sygnał, poszerzając okno, i ile kosztuje to na tle (odsetek tła ze świeżością = 1).

## Hipotezy i reguły decyzji

Sparowany bootstrap po ziarnach (5000 losowań, 95% CI), Wilcoxon z korektą Holma w obrębie rodziny.

- **H21-1 (świeżość niesie przewagę):** `tab_ctx − ctx_nofresh` > 0 (dolna granica CI) w det przy K=1 i 2,
  w obu podziałach. *Tak* → tekst przypisuje przewagę kontekstu w det świeżości nadawcy (następstwu
  odbiór → wysyłka). *Nie* → przypisanie zostaje bez zmian.
- **H21-2 (fala nie niesie marginesu):** `tab_ctx − ctx_nowave` < 0,02 (górna granica CI; margines
  równoważności 0,02 AUC ustalony tu) w det przy K=2 i 3, w obu podziałach. *Tak* → T1(a), streszczenia,
  5.8, 8.5.1, 9.1: zamiast „odbiorcza fala kaskady” — „następstwo odbiór → wysyłka (świeżość nadawcy),
  czytane przez kontekst ręczny”; burst i propagacja opisane jako redundantne. *Nie* → „fala” zostaje,
  z liczbowym udziałem obu składników.
- **H21-3 (fala bez świeżości ponad kontrolą):** `ctx_nofresh − time_only` > 0 (dolna granica CI) w det przy
  K=2 i 3, podział `joint`. *Tak* → tekst może mówić, że burst/propagacja niosą sygnał ponad kontrolą,
  choć redundantny wobec świeżości. *Nie* → tekst mówi, że nie niosą sygnału ponad kontrolą.
- **H21-4 (ominięcie przez opóźnienie):** `tab_ctx − time_only` > 0 (dolna granica CI) pod `det_d3` przy
  K=2 i 3, podział `joint`. *Tak* → sygnał przeżywa opóźnienie przekazania poza okno; T1(a) bez klauzuli
  o ominięciu. *Nie* → T1(a), 8.5.1 i 9.1: atakujący, który opóźnia przekazanie o więcej niż W, omija
  kontekst ręczny; twierdzenie o kanale „odporniejszym na piszącego atakującego” usuwane albo zawężane
  do atakującego, który nie kontroluje opóźnienia.
- **H21-5 (kontrast z wolumetrią pod opóźnieniem):** `tab_ctx − compa` > 0 (dolna granica CI) pod
  `det_d3` przy K=2 i 3, podział `joint`. *Tak/Nie* → zdanie o przewadze nad detekcją wolumetryczną
  pod atakiem opóźniającym brzmi według wyniku.
- **Opis (bez reguły):** emp i emp2 w R21-A; `det_d6`; GNN temporalny i `compa_w` pod opóźnieniem; R21-C;
  odsetki świeżości ataku i tła; ablacja przy podziale `victim` pod opóźnieniem.

## Skutek dla tekstu

T1(a) (rdzeń zdania i granice a1–a4), oba streszczenia, 5.8 (akapit „Skąd ten wynik” i zdanie o sygnale
z fali po stronie odbiorców), 5.15, 8.5.1, 9.1 (RQ1), słownik (świeżość nadawcy, `det_d3`/`det_d6`) —
według H21-1…H21-5. Nowa sekcja dodatku C (R21) z tabelą ablacji i tabelą opóźnienia, generowanymi
skryptem `doktorat/tools/gen_r21_tables.py` z plików `code/results/r21_*.csv`. Tabele rozdziału 5 bez zmian
(odsyłacze do dodatku C); jeśli wynik wymusi zmianę tabel rozdziału 5, zostanie to opisane jako
odstępstwo.

## Implementacja (zakres zmian kodu)

- `exp_cascade_stealth.py`: lista detektorów rozszerzona o warianty ablacji, gdy `R21_ABLATE=1`
  (domyślnie bez zmian); zapis odsetków świeżości.
- `exp_cascade._features`: okno cech kontekstu czytane z `R21_WINDOW` (domyślnie `WINDOW=2`, bez zmian).
- `exp_r18_stealth.simulate`: harmonogramy `det_d3`, `det_d6` (bez zmian dla istniejących).
- `exp_r21_stealth.py` (runner na wzór `exp_r20_stealth.py`), `run_r21.sh`, `r21_analyze.py`
  (werdykty → `code/results/r21_verdicts.csv`).
- Próba dymna na 2 ziarnach przed przebiegiem; pliki próby usuwane.

## Koszt

R21-A: 3 harmonogramy × 4 K × 2 podziały × 20 ziaren, sam LightGBM dla wariantów ablacji (GNN liczony
raz na komórkę, jak dotąd) — ok. 1 h na 8 procesach. R21-B: 3 harmonogramy × 3 K × 2 podziały × 20
ziaren — ok. 0,5–1 h. R21-C: kilkanaście minut. Bez LLM; `PYTHONHASHSEED=0`, jeden wątek na proces,
`code/.venv-r18`.
