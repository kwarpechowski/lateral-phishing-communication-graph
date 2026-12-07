# BJ4_PREREG — hipotezy i reguły decyzji dla rozbudowy B2–B5 (zadeklarowane przed uruchomieniem)

Data: 2026-12-07 (przed uruchomieniem eksperymentów B2–B5). Stan: `293dbb6` (BJ4-A).
Wszystkie wyniki raportowane bez względu na kierunek.

## Wspólny protokół

- Zdarzenia, seedy (20) i podział po ofiarach IDENTYCZNE jak w Tab. 2 (`exp_multiplex`
  default, realne warstwy, 14 zdarzeń/ofiarę) i Tab. 3 (`exp_extended`/`exp_tc_ablation`,
  ablation mix, 24 zdarzenia/ofiarę). Bez żadnych zmian w generatorze i splitach.
- Rytm: wyłącznie estymowany z historii (safe-guard M1: `oracle=True` tylko dla kontroli).
- Metryki pierwszorzędne: AUC i czułość przy FPR 1%. Drugorzędne (B5): czułość przy
  FPR 0.5% i 5%, częściowe AUC dla FPR ≤ 5%, liczba alarmów na 1000 legalnych wiadomości.
- CI: percentylowy bootstrap po seedach (B2/B3/B5) i SPAROWANY bootstrap różnic
  (10 000 losowań); różnica jest twierdzeniem tylko przy CI bez zera; w przeciwnym
  razie piszemy „no detectable difference”.
- Zakaz strojenia: LightGBM z dotychczasowymi stałymi hiperparametrami (200 drzew,
  random_state=42); regresja logistyczna i stacking — domyślne parametry
  scikit-learn (bez przeszukiwania siatki, bez kalibracji pod test); miary
  bezuczeniowe (Jaccard, Adamic–Adar, wspólni sąsiedzi) bez jakichkolwiek progów
  strojonych po teście. Żaden wariant nie jest wybierany po obejrzeniu wyników.
- NaN w bicie rytmu (nadawca bez historii): LightGBM przyjmuje natywnie; dla
  regresji logistycznej deklarujemy PRZED uruchomieniem imputację stałą 0.5
  (kod „nieznany”, odrębny od 0 i 1 — zachowuje konwencję availability-matched,
  niczego nie dopasowuje; standardowe SimpleImputer(strategy="constant")).

## B2 — metody bazowe bez uczenia

**Pytanie recenzenta:** czy przewaga multipleksu+rhythm nie jest artefaktem wyboru
klasyfikatora (gradient boosting), i jak wypada wobec klasycznych miar
„nieprawdopodobieństwa krawędzi” z predykcji połączeń?

**Hipotezy:**
- H2.1: miary lokalne na grafie kontaktów (wspólni sąsiedzi, Jaccard, Adamic–Adar)
  są słabsze od multipleksu+rhythm w obu mieszankach ( CI różnicy bez zera).
- H2.2: te same miary na sumie wszystkich warstw zbliżają się do statycznego
  multipleksu, ale nie wykrywają kanału rytmicznego (brak cechy czasu).
- H2.3: regresja logistyczna na tych samych cechach co LightGBM nie daje wykrywalnej
  różnicy AUC względem LightGBM (sygnał jest w cechach, nie w klasyfikatorze).

**Reguła decyzji:** twierdzenia o przewadze multipleksu+rhythm tylko przy CI bez 0;
remisy raportowane jako „no detectable difference”.

## B3 — analiza błędów

**Pytanie recenzenta:** których ataków i fałszywych alarmów detektor główny nie łapie
i czy to jest własność struktury (nie-do-wykrycia) czy progu FPR 1%?

**Hipotezy:**
- H3.1: chybione ataki przy FPR 1% koncentrują się w kanale zimnego BEC (strukturalnie
  nie-do-wykrycia: wektor cech identyczny z legalnym zimnym nadawcą).
- H3.2: fałszywe alarmy to głównie legalni zimni nadawcy (brak jakiejkolwiek
  pokrycia), nie zaś legalni nadawcy OSINT.
- H3.3: w kanale przejęć chybione ataki to głównie mimikra rytmu.

## B4 — fuzja późna (stacking)

**Pytanie recenzenta:** czy opóźniona fuzja (stacking rang out-of-fold) naprawia
deficyt wczesnej fuzji cech w reżimie mimikry (BJ3: fusion−mux = −0.028, CI bez 0)?

**Hipoteza:**
- H4.1: stacking regresją logistyczną na rangach percentylowych OOF (GroupKFold po
  ofiarach, jak w pracy A) jest nie gorszy od samego multipleksu w mimikry
  (CI różnicy obejmuje 0 lub jest po stronie dodatniej).

**Reguła decyzji:** wprost raportujemy, który wariant wygrywa (early/late/żaden) z CI.

## B5 — dodatkowe punkty pracy (metryki triage, drugorzędne)

**Pytanie recenzenta:** jak detektor zachowuje się na innych punktach pracy
(FPR 0.5%, 5%) i ile alarmów generuje na 1000 legalnych wiadomości?

**Hipoteza:** czułość rośnie z budżetem FPR dla wszystkich detektorów; liczba alarmów
na 1000 legalnych jest wprost pochodną budżetu (1% → ~10/1000) i jest raportowana
jako opis triage, nie jako nowe twierdzenie główne.

## Zakres

Wyniki do: `code/results/exp_baselines*.csv`, `code/results/exp_errors*.csv`,
`code/results/exp_late_fusion*.csv`, rozszerzenia `exp_multiplex`/`exp_tc_ablation`
o metryki B5 (osobne kolumny, bez zmian istniejących). Tabele generowane skryptem
(`code/analysis/gen_tables.py`), tekst wprowadzany po policzeniu, bez zmiany liczb.
