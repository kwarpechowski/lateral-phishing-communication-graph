# R20_PREREG — podział rozłączny jednocześnie po ofiarach i po kaskadach

Status: **ZAAKCEPTOWANE przez autora 22.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą
kodu (jak w R15, R18, R19). Projekt: commit a27cde3.

Data projektu: 22.12.2026. Stan startowy: `r19-code` 6b4fa16 (tekst rozprawy: `recenzja-13` a9a5256).
Gałąź: `r20`.

## Po co

R19-C pokazał, że podział po ofiarach zawyża kontrolę samego numeru kubełka (0,67 → 0,51) i wyniki
GNN temporalnego, bo zdarzenia tej samej kaskady są w treningu i w teście. Podział „po kaskadach” z R19-C
nie był jednak rozłączny po ofiarach: 19–86% testowych zdarzeń ataku trafiało w ofiary atakowane także
w treningu (`r19_C_split_overlap.csv`), a udział ruchu legalnego w teście rósł do 42–75%. Przegląd 89
słusznie uznał, że kontrasty przy tym podziale mogą zawierać samo-wyciek przez ofiarę (stw. 4.11).
R20 liczy te same kontrasty przy podziale rozłącznym po obu naraz.

## Podział `joint` (nowy tryb `split="joint"` w `eval_split.py`)

1. Ofiary testowe V_te: 1/3 ofiar (ten sam rng i ta sama procedura co `split="victim"`).
2. Kaskady testowe C_te: 1/3 kaskad (drugi strumień rng tego samego ziarna).
3. Test: zdarzenia legalne z ofiarą w V_te oraz zdarzenia ataku z kaskadą w C_te **i** ofiarą w V_te.
4. Trening: zdarzenia legalne z ofiarą spoza V_te oraz zdarzenia ataku z kaskadą spoza C_te **i** ofiarą
   spoza V_te.
5. Pozostałe zdarzenia ataku (kaskada testowa → ofiara treningowa, kaskada treningowa → ofiara testowa)
   nie są ani treningiem, ani testem; zostają w strumieniu jako historia dla cech przyczynowych, jak
   tygodnie historii (bez zmian w cechach).
6. Jak dotąd: przykłady wyłącznie z tygodnia ataku (WEEKS=3).

Zapisywane dla każdego ziarna: liczba zdarzeń ataku w treningu i teście, liczba wyłączonych, prewalencja
w teście, oraz kontrola rozłączności (0 testowych zdarzeń ataku z ofiarą atakowaną w treningu i 0 z kaskadą
treningową — asercja w kodzie).

## Siatka

- Uprząż skryta grafu studyjnego (`exp_cascade_stealth.py` przez runner R19): K ∈ {1, 2, 3, 5, blast};
  harmonogramy det, emp (dotychczasowe) i emp2 (R18, tło 3 × atak det); detektory compa, compa_w (R19-B),
  tab_ctx, gnn_temporal, time_only; 20 ziaren (0–19).
- Hierarchia detektorów (`exp_cascade.py joint`, 20 ziaren), wszystkie detektory.
- Czułość@1% w obu konwencjach (deterministyczna i oczekiwanego budżetu).
- `PYTHONHASHSEED=0`, jeden wątek na proces, `code/.venv-r18`, ta sama maszyna co R18/R19.

## Hipotezy i reguły decyzji

Sparowany bootstrap po ziarnach (5000, 95% CI), Wilcoxon z korektą Holma w obrębie rodziny hipotezy.

- **H20-1 (kontrola przy pełnej rozłączności):** średnie AUC time_only ≤ 0,55 w hierarchii detektorów
  i w uprzęży skrytej (det, emp, K ∈ {1, 2, 3}). Opisuje, czy brzeg czasu iniekcji zostaje, gdy wyciek
  przez kaskadę i ofiarę jest usunięty.
- **H20-2 (kontekst ponad kontrolą):** tab_ctx − time_only > 0 (dolna granica CI) przy K=1 i K=2, osobno
  dla det i emp. *Tak* → T1(a) może mówić „ponad kontrolą od K=1” (albo od K=2 — według wyniku).
  *Nie* → T1(a) wraca do zastrzeżenia według tego, przy których K/harmonogramach się nie udało.
- **H20-3 (kontrast główny):** tab_ctx − compa > 0 przy K=2 i 3 (det) oraz K=2 (emp), dolna granica CI.
  Rozstrzyga, czy główny kontrast T1(a) przeżywa pełną rozłączność.
- **H20-4 (GNN):** gnn_temporal − compa > 0 przy K=2 (det i emp), dolna granica CI. *Nie* → wszystkie
  twierdzenia o przewadze GNN w reżimie skrytym ograniczyć do podziału po ofiarach i opisać jako zawyżone.
- **H20-5 (licznik okienkowy):** tab_ctx − compa_w > 0 przy K=2 i 3 (det), dolna granica CI.
- **Opis (bez reguły):** emp2 — te same kontrasty; hierarchia detektorów — wszystkie AUC i czułości.

## Skutek dla tekstu

T1(a), oba streszczenia, 5.7–5.8, 5.15, 8.1, 9.1: zastrzeżenia o kontroli, o GNN i o liczniku okienkowym
przepisane według H20-1…H20-5; tab. 5.2 i 5.3 dostają wiersze albo kolumny przy podziale `joint`
(albo nowa tabela w dodatku C z odsyłaczami — decyzja po wynikach, jawnie opisana jako odstępstwo, jeśli
tabele rozdziału 5 zostaną bez zmian). Warunek (ii) w T2: „rozłączność po ofiarach i po kaskadach”.

## Koszt

Jak R19-B+C: ok. 1–1,5 h na 8 procesach (K=5 i blast najdłuższe).

## Erratum (dopisane po wynikach, 22.12.2026)

Daty w nagłówku („ZAAKCEPTOWANE … 22.12.2026”, „Data projektu: 22.12.2026”) są błędne: projekt (a27cde3)
i akceptację (cb72dd5) zapisano 21.12.2026 o 22:52, przed kodem (a4a6e27) i wynikami (1cd4384). Treść
prerejestracji bez zmian.
